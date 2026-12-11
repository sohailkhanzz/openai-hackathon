import { useEffect, useState } from 'react';
import { Bar, BarChart, CartesianGrid, LabelList, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { animate, useReducedMotion } from 'motion/react';
import { api, type Metrics, unwrap } from '../../api/client';
import { chartTheme } from '../../design/chartTheme';
import { EmptyState } from './core';

const targets = [
  '≤30% of manual time', '≥70%', '≥90%', '≥85%', '≥90%', '100%',
];
const descriptions = [
  'Paired review of the same charts and trials',
  'Change against the paired manual baseline',
  'Eligible reference pairs surfaced for review',
  'Agreement with blinded pair labels',
  'Completeness and meaning of parsed criteria',
  'Human validation of supporting excerpts',
];

function Count({ value, unit }: { value: number; unit: string }) {
  const reduced = useReducedMotion();
  const [shown,setShown] = useState(value);
  useEffect(() => {
    if (reduced) return;
    const control = animate(0,value,{ duration: .7, onUpdate: setShown });
    return () => control.stop();
  }, [reduced,value]);
  return <>{Number((reduced ? value : shown).toFixed(1))}{unit === '%' ? '%' : ` ${unit}`}</>;
}

function ClinicalChart({ label, caption, values, max, suffix, color }: {
  label: string; caption: string; values: { name: string; value: number }[];
  max?: number; suffix?: string; color?: string;
}) {
  return <article className="card chart stack-tight">
    <h3>{label}</h3><p className="small muted">{caption}</p>
    {values.length > 0 ? <figure className="chart-frame" aria-label={label}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={values} margin={{ top: 20, right: 12, left: 0, bottom: 0 }} accessibilityLayer={false}>
          <CartesianGrid vertical={false} stroke={chartTheme.grid} strokeDasharray="3 4" />
          <XAxis dataKey="name" tick={chartTheme.axis} axisLine tickLine={false} />
          <YAxis domain={max ? [0,max] : [0,'auto']} tick={chartTheme.axis} tickLine={false} axisLine={false} width={36} />
          <Tooltip contentStyle={chartTheme.tooltip} />
          <Bar dataKey="value" fill={color ?? chartTheme.palette[0]} radius={[4,4,0,0]} maxBarSize={62} isAnimationActive={false}>
            <LabelList position="top" fill="var(--text)" formatter={(v: unknown) => `${v}${suffix ?? ''}`} />
          </Bar>
        </BarChart>
      </ResponsiveContainer>
      <figcaption className="sr">{values.map(row => `${row.name}: ${row.value}${suffix ?? ''}`).join(', ')}</figcaption>
    </figure> : <div className="chart-empty" role="img" aria-label="No measured data available">
      <span>Awaiting measured data</span>
    </div>}
  </article>;
}

export function Performance() {
  const [state,setState] = useState<Metrics>();
  const [error,setError] = useState('');
  useEffect(() => {
    let active=true;
    void api.GET('/api/metrics').then(({data,error})=>{
      if (active) setState(unwrap(data,error,'Metrics could not load'));
    }).catch((reason: Error)=>{ if (active) setError(reason.message); });
    return () => { active=false; };
  }, []);
  const classes=['Criteria met','Needs information','Criterion unmet','Missing'] as const;
  const before = state?.manual_seconds ?? null;
  const after = state?.assisted_seconds ?? null;
  return <div className="stack">
    <div className="hero"><div className="hero-copy"><span className="eyebrow">Evaluation workspace</span><h1>Screening performance</h1>
      <p>Observed results from frozen runs and independent review.</p></div></div>
    {error && <EmptyState title="Metrics unavailable" body={error} />}
    {!state && !error && <div className="grid-kpis">{Array.from({length:6},(_,i)=><div key={i} className="skeleton skeleton-card" />)}</div>}
    {state && <>
      <section className="grid-kpis" aria-label="Screening KPIs">
        {state.scores.map((score,i)=><article className="card kpi stack-tight" key={score.name}>
          <span className="eyebrow">{score.name}</span>
          <strong className="kpi-value">{score.value === null ? '—' : <Count value={score.value} unit={score.unit} />}</strong>
          <div className="row spread wrap"><span className="small">Target {targets[i]}</span><span className={`tag ${score.n === 0 ? '' : 'tag-clinical'}`}>{score.n ? `n = ${score.n}` : 'Unmeasured · n = 0'}</span></div>
          <p className="small muted">{descriptions[i]}{i===2&&score.n>0&&' · '+state.recall_numerator+'/'+score.n+' eligible reference pairs'}</p>
        </article>)}
      </section>
      <section className="grid-halves" aria-label="Evaluation charts">
        <ClinicalChart label="Time per patient" caption={state.reduction == null ? 'Paired manual and assisted times are pending.' : `${state.reduction}% reduction · n = ${state.scores[0]?.n} paired sessions.`} values={before!==null&&after!==null ? [{name:'Manual',value:before},{name:'TrialBridge',value:after}] : []} suffix=" s" />
        <ClinicalChart label="Evidence retrieval ablation" caption={state.retrieval.length ? `Recall at 3 on ${state.retrieval[0]?.n} authored synthetic queries · ${state.provider} development` : 'No measured evidence retrieval run is available.'}
          values={state.retrieval.flatMap(row=>row.recall===null||row.fallback ? [] : [{name: row.name==='local'?'MiniLM':row.name==='keyword'?'Keywords':row.name==='local + keyword'?'Hybrid':row.name,value:Number(row.recall.toFixed(1))}])} max={115} suffix="%" />
        <article className="card chart stack-tight"><h3>Trial matching confusion matrix</h3><p className="small muted">Expected status by predicted status · n = {state.scores[3]?.n} labelled pairs.</p>
          <table className="confusion"><caption className="sr">Expected by predicted trial status</caption><thead><tr><th scope="col">Expected</th>{classes.map(x=><th scope="col" key={x}>{x}</th>)}</tr></thead>
            <tbody>{classes.slice(0,3).map(x=><tr key={x}><th scope="row">{x}</th>{classes.map(y=><td key={y}>{state.confusion?.[x]?.[y]??(state.scores[3]?.n?0:'—')}</td>)}</tr>)}</tbody>
          </table>
        </article>
        <ClinicalChart label="Resolved checks within two lookups" caption="Two cited rules across eight authored scenarios. Same answer budget in both methods."
          values={state.planner.map(row=>({name:row.name,value:row.resolved}))} max={18} color={chartTheme.palette[1]} />
      </section>
      <section className="card stack-tight"><h2>Where it went wrong</h2>{state.errors.length?state.errors.map(e=><p key={e.patient_id+e.nct_id}>{e.patient_id} · {e.nct_id} · Expected {e.expected}, observed {e.actual} · {e.category}</p>):<p>Record independent pair labels in Reviewer mode to compare disagreements.</p>}</section>
    </>}
  </div>;
}
