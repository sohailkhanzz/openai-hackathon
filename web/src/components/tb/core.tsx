import {
  ArrowRight, Check, CircleHelp, ClipboardCheck, ExternalLink, FileSearch, FlaskConical,
  Info, ScanSearch, ShieldCheck, X,
} from 'lucide-react';
import { motion, useReducedMotion } from 'motion/react';
import type { Criterion, Job, Patient, Trial, Workspace } from '../../api/client';
import { duration, easeOut } from '../../design/motion';
import { Button } from '../ui/primitives';

const status = {
  MET: { label: 'Met', type: 'met', icon: Check },
  NOT_MET: { label: 'Not met', type: 'fail', icon: X },
  UNKNOWN: { label: 'Unknown', type: 'unknown', icon: CircleHelp },
  CRITERIA_MET_FOR_REVIEW: { label: 'Ready for review', type: 'met', icon: Check },
  CRITERION_NOT_MET: { label: 'Screened out', type: 'fail', icon: ClipboardCheck },
  NEEDS_INFO: { label: 'Needs information', type: 'unknown', icon: CircleHelp },
  Verified: { label: 'Verified in source', type: 'clinical', icon: ShieldCheck },
  Removed: { label: 'Removed: not found in source', type: 'neutral', icon: X },
};

export function BrandMark({ size = 20 }: { size?: number }) {
  return <svg aria-hidden="true" viewBox="0 0 28 28" width={size} height={size}>
    <circle cx="4" cy="19" r="3" fill="currentColor" /><circle cx="24" cy="19" r="3" fill="currentColor" />
    <path d="M4 19C6 7 22 7 24 19" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" />
  </svg>;
}

export function Badge({ value }: { value: string }) {
  const item = status[value as keyof typeof status] ?? status.UNKNOWN;
  const Icon = item.icon;
  return <span className={`badge badge-${item.type}`}><Icon size={14} strokeWidth={1.5} aria-hidden="true" />{item.label}</span>;
}

export function EligibilityRibbon({ rows, active, select }: {
  rows: Criterion[]; active?: string; select?: (id: string) => void;
}) {
  const ordered = [...rows].sort((a,b) => Number(a.type === 'exclusion') - Number(b.type === 'exclusion'));
  return <div className="ribbon" aria-hidden="true">
    {ordered.map((row, i) => <span key={row.id} data-status={row.status} data-active={row.id === active}
      data-separate={i > 0 && row.type === 'exclusion' && ordered[i-1]?.type !== 'exclusion'}
      onMouseEnter={select ? () => select(row.id) : undefined} title={status[row.status].label} />)}
  </div>;
}

export function MatchRing({ rows, large = false }: { rows: Criterion[]; large?: boolean }) {
  const reduced = useReducedMotion();
  const met = rows.filter(row => row.status === 'MET').length;
  const assessed = rows.some(row => row.status !== "UNKNOWN");
  const score = rows.length ? Math.round(met / rows.length * 100) : 0;
  return <div className={`match-ring ${large ? 'match-ring-large' : ''}`} role="img"
    aria-label={assessed ? `${met} of ${rows.length} recorded criteria met` : "No assessed criteria"}>
    <svg aria-hidden="true" viewBox="0 0 48 48">
      <circle className="ring-track" cx="24" cy="24" r="21" fill="none" strokeWidth="3" />
      <motion.circle className="ring-value" cx="24" cy="24" r="21" transform="rotate(-90 24 24)"
        fill="none" strokeWidth="3" strokeLinecap="round" pathLength={1} opacity={score > 0 ? 1 : 0}
        initial={{ strokeDasharray: reduced ? `${score / 100} 1` : '0 1' }}
        animate={{ strokeDasharray: `${score / 100} 1` }}
        transition={{ duration: reduced ? 0 : duration.emphasis, ease: easeOut }} />
    </svg>
    <span>{assessed ? `${score}%` : "—"}</span>
  </div>;
}

export function criterionName(id:string) {
  if (/^H\d+$/.test(id)) return 'Registry heading '+Number(id.slice(1));
  return /^C\d+$/.test(id) ? 'Criterion '+Number(id.slice(1)) : fieldName(id);
}
export function documentName(id:string) {
  const names:Record<string,string>={'ONC-A':'Oncology note A','ONC-B':'Oncology note B','BASE':'Clinic intake','RX-1':'Abemaciclib + letrozole course','RX-LOG':'Medication administration record','CBC':'Complete blood count','PATH':'Pathology addendum','PERFORMANCE':'Performance assessment'};
  return names[id] || fieldName(id.replaceAll('-',' '));
}
export function unitName(unit:string) { return unit === '10^9/L' ? '×10⁹/L' : unit; }
export function EvidenceQuote({ id, quote, check }: { id: string; quote: string; check?: Criterion }) {
  const found = check ? check.verified : Boolean(quote.trim());
  const patient = check?.evidence[0];
  return <article className={`quote ${found ? '' : 'quote-removed'}`}>
    <div className="row spread wrap">
      <span className="eyebrow mono">Source · {id} · Eligibility criteria</span>
      <Badge value={found ? 'Verified' : 'Removed'} />
    </div>
    <blockquote>{found ? <mark>{quote}</mark> : <s>{quote || 'No verified excerpt available'}</s>}</blockquote>
    <div className="row spread wrap quote-foot">
      <span className="mono">{patient ? `${fieldName(patient.field || 'Chart excerpt')} · ${documentName(patient.doc_id)}` : 'Trial registry excerpt'}</span>
      <span className="small">{check?.rejected ? 'Chart quote failed verification' : patient ? 'Check the cited chart evidence' : 'Source verification only'}</span>
    </div>
  </article>;
}

export function TrialCard({ trial, index, active, open }: {
  trial: Trial; index: number; active: boolean; open: () => void;
}) {
  const rows = trial.criteria.filter(c=>c.category==='chart');
  const counts = (kind: Criterion['status']) => rows.filter(row => row.status === kind).length;
  const reduced = useReducedMotion();
  return <motion.article className={`card trial-card ${active ? 'card-selected' : ''}`}
    initial={reduced ? false : { opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }}
    transition={{ duration: reduced ? 0 : duration.base, delay: reduced ? 0 : Math.min(index,9)*.035, ease: easeOut }}>
    <div className="trial-top">
      <div className="stack-tight">
        <div className="row wrap small"><span className="mono muted">{trial.id}</span>
          {trial.phase[0] && trial.phase[0] !== "NA" && <span className="tag">{fieldName(trial.phase[0])}</span>}
          <span className="tag tag-clinical">{fieldName(trial.status)}</span>
        </div>
        <h3>{trial.summary.text}</h3><p className="small muted">{trial.title}</p>
      </div>
      <div className="trial-status"><Badge value={trial.verdict} /></div>
    </div>
    <div className="stack-tight">
      <span className="small" tabIndex={0} title={`Rank tier ${trial.score.tier+1} · ${trial.score.key_fit_met} key fit checks met · ${trial.score.blocking_facts.length} blocking categories · ${trial.score.resolved}/${trial.score.total} resolved`}>{'Checked from chart: '}{trial.score.resolved} of {trial.score.total} · {trial.criteria.filter(c=>c.category==='visit').length} confirmed later at visit</span>
      <EligibilityRibbon rows={rows} />
      <div className="row spread small muted">
        <span className="row wrap"><i className="swatch-dot met"/> {counts('MET')} met <i className="swatch-dot fail"/> {counts('NOT_MET')} not met <i className="swatch-dot unknown"/> {counts('UNKNOWN')} open</span>
        <span>{rows.length} criteria</span>
      </div>
    </div>
    {trial.verdict==='NEEDS_INFO'&&<div className="row wrap">{trial.score.blocking_facts.slice(0,3).map(f=><span className="tag" key={f}>{fieldName(f)}</span>)}</div>}
    <div className="trial-footer row spread wrap">
      <span className="row small verified-count"><ShieldCheck size={16} strokeWidth={1.5} aria-hidden="true" />{rows.filter(row => row.verified).length} registry excerpts</span>
      <Button tone="ghost" onClick={open}>Open evidence <ArrowRight size={16} strokeWidth={1.5} aria-hidden="true" /></Button>
    </div>
  </motion.article>;
}

export function fieldName(value: string) {
  const normalized = value.replaceAll('_', ' ').toLowerCase().replace(/^phase([0-9])$/, 'phase $1');
  if (normalized === 'hba1c') return 'HbA1c';
  if (normalized === 'ecog') return 'ECOG';
  if (normalized === 'anc') return 'ANC';
  if (normalized === 'fev1 percent') return 'FEV1';
  const first = normalized[0];
  return first ? first.toUpperCase() + normalized.slice(1) : '';
}

export function PatientPanel({ patient, showPlanner }: { patient: Patient; showPlanner: () => void }) {
  const visible = patient.facts.filter(fact => ['age','sex','diagnosis','ecog','anc','hba1c','fev1_percent'].includes(fact.field));
  const rows = visible.filter(fact => fact.field !== 'diagnosis');
  return <aside className="stack" aria-label="Patient summary">
    <section className="card stack">
      <div className="row spread"><h2>Patient record</h2><FlaskConical size={20} strokeWidth={1.5} className="muted" aria-hidden="true" /></div>
      <div className="patient-banner row"><Info size={16} strokeWidth={1.5} aria-hidden="true" />Synthetic patient · not real data</div>
      <div className="row patient-id"><span className="avatar" aria-hidden="true">{patient.id.slice(-2)}</span>
        <div><strong className="mono">{patient.id}</strong><div className="muted small">{fieldName(patient.condition)}</div></div>
      </div>
      <dl className="facts">
        <div className="fact"><dt>Diagnosis</dt><dd>{visible.find(f => f.field === 'diagnosis')?.value || 'Not recorded'}</dd></div>
        {rows.map(fact => <div key={fact.field} className="fact"><dt>{fieldName(fact.field)}</dt>
          <dd className={typeof fact.value === 'number' ? 'mono' : ''}>{typeof fact.value === 'string' ? fieldName(fact.value) : String(fact.value)}
            {fact.unit && <span className="muted">{'\u2009'}{unitName(fact.unit)}</span>}
          </dd>
        </div>)}
      </dl>
    </section>
    {patient.id === 'P-001' && <section className="card next-card stack-tight">
      <div className="row"><FileSearch size={20} strokeWidth={1.5} aria-hidden="true" /><h3>Verify treatment history</h3></div>
      <p className="muted small">Two chart sources disagree about the same treatment course.</p>
      <Button tone="ghost" onClick={showPlanner}>Open lookup planner <ArrowRight size={16} strokeWidth={1.5} aria-hidden="true" /></Button>
    </section>}
  </aside>;
}

export function displayTime(value:string) {
  const date=new Date(value);
  return Number.isNaN(date.getTime())?'Time unavailable':date.toLocaleString('en-IN',{dateStyle:'medium',timeStyle:'medium'});
}
export function TrustStrip({workspace,job,selectedSource='live',replayLabel}:{workspace:Workspace;job?:Job;selectedSource?:'live'|'frozen';replayLabel?:string}){
  const registry=job?.registry_source;
  const mode=registry?.mode??selectedSource;
  const status=replayLabel?'RECORDED REPLAY':job?.state==='running'?'SCREENING NOW':job?.state==='complete'?'NEW RUN COMPLETE':job?.state==='error'?'RUN STOPPED':'READY FOR A NEW RUN';
  const date=registry?.retrieved_at??(mode==='frozen'?workspace.captured_at:undefined);
  return <section className="trust stack-tight" aria-label="Screening provenance">
    <div className="row wrap"><strong className={replayLabel?'badge badge-unknown':'badge badge-clinical'}>{status}</strong>
      <span>{replayLabel?'Recorded source · ':''}{mode==='live'?'Live ClinicalTrials.gov':'Saved registry capture'}</span>
      <span>Synthetic patient records</span><span>Exact quote verification on</span>
      {job?.provider&&<span>{job.provider.name==='fixture'?'Rules-only checks':job.provider.name+'-assisted checks'}</span>}
      {date&&<time dateTime={date}>{mode==='live'?'Retrieved':'Captured'} {displayTime(date)}</time>}
    </div>
    {replayLabel?<p className="small">{replayLabel}</p>:job?.created_at?<p className="small muted">Run {job.run_id} · Started {displayTime(job.created_at)}</p>:<p className="small muted">{mode==='live'?'The app will fetch current recruiting studies and create a new run when you start screening.':'This source is a saved registry capture for offline demonstrations.'}</p>}
  </section>;
}

const steps = ['Retrieve', 'Rank', 'Read criteria', 'Verify evidence', 'Shortlist'];
export function PipelineStepper({ job }: { job?: Job }) {
  const index = Math.max(steps.indexOf(job?.step ?? 'Retrieve'), 0);
  return <section className="card screen-progress" aria-live="polite" aria-label="Screening progress">
    <div className="stepper">{steps.map((step,i)=><span key={step} data-active={i===index} className="row">
      {i<index ? <Check size={14} strokeWidth={1.5} aria-hidden="true" /> : <span className="dot" />}
      {step}
    </span>)}</div>
    <p className="small muted">{job?.step || 'Preparing screening'}{job?.total ? ` · ${job.current} of ${job.total} trials` : ''}</p>
  </section>;
}

export function RegistryLink({ url, label }: { url: string; label: string }) {
  return <a href={url} target="_blank" rel="noreferrer" className="button button-ghost">{label}<ExternalLink size={14} strokeWidth={1.5} aria-hidden="true" /></a>;
}

export function EmptyState({ title, body, action }: { title: string; body: string; action?: React.ReactNode }) {
  return <div className="card empty stack-tight"><ScanSearch size={20} strokeWidth={1.5} aria-hidden="true" /><h3>{title}</h3><p className="muted">{body}</p>{action}</div>;
}
