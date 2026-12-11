import type { Patient, Trial, Workspace } from '../../api/client';
import { Badge, BrandMark, EligibilityRibbon, documentName, fieldName, unitName } from './core';

export function Printable({ patient, workspace, trials }: { patient: Patient; workspace: Workspace; trials: Trial[] }) {
  return <article className="print-report">
    <header><div className="print-brand row"><BrandMark size={20} />TrialBridge</div>
      <div className="eyebrow mono">Snapshot {workspace.captured_at.slice(0,10)} UTC</div></header>
    <h1>Patient pre-screen report</h1>
    <p>Patient {patient.id} · {fieldName(patient.condition)} · Synthetic chart</p>
    <dl className="print-facts">{patient.facts.filter(item=>['age','sex','ecog','anc','hba1c'].includes(item.field)).map(item=>
      <div key={item.field}><dt>{fieldName(item.field)}</dt><dd>{String(item.value)} {unitName(item.unit)}</dd></div>)}</dl>
    <div className="row spread"><h2>Trial shortlist</h2><span className="small">{Math.min(3,trials.length)} of {trials.length} trials</span></div>
    {trials.slice(0,3).map(trial=>{
      const evidenced = trial.criteria.find(rule=>rule.verified&&rule.evidence.length) ?? trial.criteria.find(rule=>rule.verified);
      return <section className="print-trial" key={trial.id}>
        <div className="row spread"><code>{trial.id}</code><Badge value={trial.verdict} /></div>
        <h3>{trial.title}</h3>
        <p>{trial.summary.text}</p><EligibilityRibbon rows={trial.criteria} />
        {evidenced && <blockquote>{evidenced.quote}</blockquote>}
        {evidenced?.evidence[0] && <p>{documentName(evidenced.evidence[0].doc_id)} · {evidenced.evidence[0].quote}</p>}
      </section>;
    })}
    <footer>Decision support only. A coordinator reviews every result.</footer>
  </article>;
}
