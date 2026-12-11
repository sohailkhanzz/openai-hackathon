import { Clock3, GitCompareArrows, MessageSquareText, ShieldCheck } from 'lucide-react';
import { useEffect, useState } from 'react';
import { api, type Job, type Review, type Recheck, type Trial, unwrap } from '../../api/client';
import { Button } from '../ui/primitives';
import { EmptyState } from './core';

export function ReviewTimeline({ patient, pulse, job }: { patient: string; pulse: number; job?: Job }) {
  const [rows,setRows] = useState<Review[]>();
  const [error,setError] = useState('');
  useEffect(() => {
    let alive=true;
    void api.GET('/api/reviews',{params:{query:{patient_id:patient}}})
      .then(({data,error})=>{if(alive){setRows(unwrap(data,error,'Audit history could not load'));setError('');}})
      .catch((reason:Error)=>{if(alive)setError(reason.message);});
    return () => { alive=false; };
  }, [patient,pulse]);
  return <section className="stack">
    <div className="hero"><div className="hero-copy"><span className="eyebrow">Patient {patient}</span><h1>Review log</h1>
      <p>Decisions and notes recorded by the study coordinator.</p></div></div>
    {job?.state === 'complete' && job.provider && job.provider.name !== 'fixture' &&
      <section className="machine-event stack-tight" aria-label="AI screening event">
        <h2>AI pre-screen assessment</h2>
        <p className="small">{job.provider.model} · {job.trials?.length ?? 0} trial assessments</p>
        <span className="mono">Run {job.run_id}</span>
      </section>}
    {error && <div role="alert" className="error-panel">{error}</div>}
    {!rows && !error && <div className="skeleton skeleton-panel" />}
    {rows?.length === 0 && <EmptyState title="No review actions yet" body="Open evidence on a trial to record a decision or comment." />}
    {rows && rows.length > 0 && <section className="card">
      <ol className="timeline">{rows.map(row => <li key={row.id} className="timeline-item">
        <span className="timeline-dot" aria-hidden="true" />
        <div className="row wrap"><ShieldCheck size={16} strokeWidth={1.5} aria-hidden="true" /><strong>Coordinator decision</strong>
          <span className="tag">{row.action}</span><code>{row.trial_id}</code></div>
        <div className="row small muted"><Clock3 size={14} strokeWidth={1.5} aria-hidden="true" /><time dateTime={row.created_at}>{row.created_at.slice(0,19).replace('T',' ')} UTC</time></div>
        {row.comment&&<p className="row"><MessageSquareText size={16} strokeWidth={1.5} aria-hidden="true" />{row.comment}</p>}
      </li>)}</ol>
    </section>}
  </section>;
}

export function RegistryRecheck({ trials,runId }: { trials: Trial[];runId?:string|null }) {
  const [chosen,setChosen] = useState(trials[0]?.id ?? '');
  const [result,setResult] = useState<Recheck>();
  const [error,setError] = useState('');
  const [busy,setBusy] = useState(false);
  async function compare() {
    setBusy(true); setError(''); setResult(undefined);
    try {
      const response = await api.GET('/api/registry/{trial_id}', { params: { path: { trial_id: chosen },query:{run_id:runId??undefined} } });
      setResult(unwrap(response.data,response.error,'The registry comparison failed'));
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'The registry comparison failed');
    } finally { setBusy(false); }
  }
  return <section className="stack">
    <div className="hero"><div className="hero-copy"><span className="eyebrow">Public study record</span><h1>Registry recheck</h1>
      <p>Check whether the registry changed since the study version used in your run.</p></div></div>
    <div className="card stack-tight"><label htmlFor="registry-trial">Trial to compare</label>
      <div className="row wrap"><select id="registry-trial" value={chosen} onChange={event=>setChosen(event.target.value)}>
        {trials.map(trial=><option value={trial.id} key={trial.id}>{trial.id}</option>)}
      </select><Button tone="primary" disabled={busy||!chosen} onClick={()=>void compare()}><GitCompareArrows size={16} strokeWidth={1.5} aria-hidden="true" />{busy?'Checking registry':'Compare with current record'}</Button></div>
      {error && <div className="error-panel" role="alert">{error}</div>}
      {result && <div className="stack-tight" aria-live="polite"><p>{result.eligibility_changed||result.status_changed ? `Change found · ${result.affected_reviews} saved reviews to recheck` : 'Eligibility text and recruiting status match the study version used for comparison.'}</p>
        {!!result.diff.length&&<pre className="code-block">{result.diff.join('\n')}</pre>}</div>}
    </div>
  </section>;
}
