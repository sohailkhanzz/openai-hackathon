import { Fragment, useMemo, useState } from 'react';
import { ArrowDownUp, ArrowLeft, Check, Flag, ListFilter, X } from 'lucide-react';
import { motion, useReducedMotion } from 'motion/react';
import {
  type ColumnDef, type SortingState,
  flexRender, getCoreRowModel, getSortedRowModel, useReactTable,
} from '@tanstack/react-table';
import type { Criterion, Patient, ReviewRequest, Trial } from '../../api/client';
import { duration, easeOut } from '../../design/motion';
import { Button } from '../ui/primitives';
import { Badge, EvidenceQuote, EligibilityRibbon, fieldName, criterionName, documentName, RegistryLink } from './core';

function Highlight({text,quote}:{text:string;quote:string}) {
  const at=text.indexOf(quote);
  return <div className="source-text" tabIndex={0} role="region" aria-label="Highlighted source text">{at<0?text:<>{text.slice(0,at)}<mark>{quote}</mark>{text.slice(at+quote.length)}</>}</div>;
}
export function CriterionTable({ rows, active, choose, trial, patient }: {
  rows: Criterion[]; trial:Trial; patient:Patient; active?: string; choose: (i: string) => void;
}) {
  const [sort, setSort] = useState<SortingState>([]);
  const [filter, setFilter] = useState('all');
  const chartRows = useMemo(()=>rows.filter(r=>r.category==='chart'),[rows]);
  const data = useMemo(() => filter === 'all' ? chartRows : chartRows.filter(row => row.status === filter), [chartRows, filter]);
  const columns = useMemo<ColumnDef<Criterion>[]>(() => [
    { accessorKey: 'type', header: 'Type', cell: ({ row }) => <span className={`tag ${row.original.type === 'inclusion' ? 'tag-clinical' : ''}`}>{fieldName(row.original.type)}</span> },
    { accessorKey: 'quote', header: 'Criterion', cell: ({ row }) => <button type="button" className="table-rule" onClick={() => choose(row.original.id)}>
      <span title={row.original.id}>{criterionName(row.original.id)}</span><br/>{row.original.quote}</button> },
    { id: 'patient', header: 'Patient evidence', cell: ({ row }) => row.original.evidence[0]
      ? <span className="mono table-value">{row.original.evidence[0].quote}</span>
      : <span aria-label="No cited evidence">—</span> },
    { accessorKey: 'status', header: 'Status', cell: ({ row }) => <Badge value={row.original.status} /> },
    { accessorKey: 'method', header: 'Decided by', cell: ({ row }) => <span className={`tag ${row.original.method === 'structured_model' ? 'tag-accent' : ''}`}>
      {row.original.method === 'deterministic' ? 'Rule' : row.original.method === 'structured_model' ? 'AI' : 'Review'}
      </span> },
  ], [choose]);
  const table = useReactTable({ data, columns, getCoreRowModel: getCoreRowModel(), getSortedRowModel: getSortedRowModel(),
    state: { sorting: sort }, onSortingChange: setSort });
  return <section className="card table-panel" aria-label="Criterion table">
    <div className="row spread table-title wrap"><h2>Eligibility criteria</h2>
      <label className="row small"><ListFilter size={16} strokeWidth={1.5} aria-hidden="true" />
        Status <select value={filter} onChange={event=>setFilter(event.target.value)}>
          <option value="all">All criteria</option><option value="MET">Met</option><option value="NOT_MET">Not met</option><option value="UNKNOWN">Unknown</option>
        </select>
      </label>
    </div>
    <div className="table-scroll" tabIndex={0} role="region" aria-label="Scrollable criteria">
      <table>
        <thead>{table.getHeaderGroups().map(group => <tr key={group.id}>{group.headers.map(header => {
          const direction = header.column.getIsSorted();
          return <th key={header.id} scope="col" aria-sort={direction ? direction === 'asc' ? 'ascending' : 'descending' : 'none'}>
            {header.column.getCanSort()
              ? <button onClick={header.column.getToggleSortingHandler()} type="button" className="sort-btn">
                {flexRender(header.column.columnDef.header, header.getContext())}<ArrowDownUp size={14} strokeWidth={1.5} aria-hidden="true" />
              </button>
              : flexRender(header.column.columnDef.header, header.getContext())}
          </th>;
        })}</tr>)}</thead>
        <tbody>{table.getRowModel().rows.map(row => <Fragment key={row.id}><tr data-active={row.original.id === active}>
          {row.getVisibleCells().map(cell => <td key={cell.id}>{flexRender(cell.column.columnDef.cell, cell.getContext())}</td>)}
        </tr>{row.original.id===active&&<tr><td colSpan={5}><div className="stack-tight"><strong>{row.original.reason}</strong>
          <details><summary>Read the registry text in context</summary><Highlight text={row.original.id.endsWith('_age')?criterionName(row.original.id)+' '+row.original.quote:trial.registry_text} quote={row.original.quote}/></details>
          {row.original.evidence.map(e=>{const d=patient.documents.find(d=>d.id===e.doc_id);return d&&<details key={d.id+e.quote}><summary title={d.id}>{d.title} · {d.date}</summary><Highlight text={d.text} quote={e.quote}/></details>})}
          </div></td></tr>}</Fragment>)}</tbody>
      </table>
      {!data.length && <p className="empty muted">No criteria match this filter.</p>}
    </div>
    <details className="card"><summary>Confirmed later at the screening visit · {rows.filter(r=>r.category!=='chart').length} items</summary><p className="small muted">Visit confirmations and registry context are retained for coordinator review.</p>{rows.filter(r=>r.category!=='chart').map(r=><p key={r.id}><span title={r.id}>{criterionName(r.id)}</span> · {r.quote}</p>)}</details>
  </section>;
}

export function TrialDetail({ trial, patient, aiAvailable, back, submit }: {
  trial: Trial; patient:Patient; aiAvailable:boolean; back: () => void; submit: (action: ReviewRequest['action'], note: string) => Promise<void>;
}) {
  const [selected, setSelected] = useState(trial.summary.source_ids[0] ?? trial.criteria.find(row => row.evidence.length > 0)?.id ?? trial.criteria[0]?.id);
  const [comparison, setComparison] = useState<{rules:Trial;assisted:Trial;provider:string}>();
  const [compareMessage,setCompareMessage]=useState('');
  const [comparing,setComparing]=useState(false);
  async function compare() {
    if(comparison){setComparison(undefined);return;}
    setComparing(true);
    try {
      const r=await fetch('/api/comparison/'+patient.id+'/'+trial.id);
      if(!r.ok)throw Error('Comparison unavailable for this study or provider.');
      setComparison(await r.json());setCompareMessage('');
    } catch(e){setCompareMessage(String(e));}finally{setComparing(false);}
  }
  const [note, setNote] = useState('');
  const [saving, setSaving] = useState<ReviewRequest['action'] | null>(null);
  const check = trial.criteria.find(row => row.id === selected);
  const reduced = useReducedMotion();
  async function save(action: ReviewRequest['action']) {
    setSaving(action);
    try { await submit(action, note); setNote(''); }
    finally { setSaving(null); }
  }
  return <div className="stack">
    <div className="row spread wrap"><Button tone="ghost" onClick={back}><ArrowLeft size={16} strokeWidth={1.5} aria-hidden="true" />Back to shortlist</Button>
      <RegistryLink url={trial.url} label={trial.id} /></div>
    <section className="card stack">
      <div className="detail-head"><div className="stack-tight">
        <div className="row wrap"><span className="mono muted">{trial.id}</span><Badge value={trial.verdict} /></div>
        <h1 className="detail-title">{trial.title}</h1>
        <p className="small muted">Checked from chart: {trial.score.resolved} of {trial.score.total} · {trial.criteria.filter(c=>c.category==='visit').length} confirmed later at visit</p>
      </div></div>
      <EligibilityRibbon rows={trial.criteria.filter(c=>c.category==='chart')} active={selected} select={setSelected} />
    </section>
    <section className="card stack-tight" id="decision-path"><h2>Decision path</h2><strong>{trial.summary.text}</strong>
      <p>One verified global failure screens the study out. When all checks are met, it is ready for review. Every other case needs information.</p>
      <div className="row wrap">{trial.summary.source_ids.map(id=><Button key={id} title={id} onClick={()=>setSelected(id)}>{criterionName(id)}</Button>)}</div>
      <span className="small">{trial.criteria.filter(c=>c.method==='deterministic'&&c.status!=='UNKNOWN').length} by Rule · {trial.criteria.filter(c=>c.method==='structured_model'&&c.status!=='UNKNOWN').length} by AI · {trial.score.total-trial.score.resolved} unresolved chart checks</span>
      <details><summary>Key fit and ranking</summary><p>{trial.ranking_reason}</p>{trial.key_fit.map((s,i)=><p key={i}><strong>{fieldName(s.field)}</strong> · {s.result} · Registry “{s.registry_quote}” · Chart “{s.evidence[0]?.quote}”</p>)}</details>
      <span title={!aiAvailable?'Add a configured provider key to compare checks.':'Compare this frozen study with a model-assisted run.'} tabIndex={0}><Button disabled={!aiAvailable||comparing} aria-pressed={Boolean(comparison)} onClick={()=>void compare()}>AI contribution</Button></span>
      {compareMessage&&<p role="alert">{compareMessage}</p>}{comparison&&<div>{comparison.assisted.criteria.map(c=><p key={c.id}>{criterionName(c.id)} · Rules {comparison.rules.criteria.find(r=>r.id===c.id)?.status} · {comparison.provider} {c.status}</p>)}</div>}
    </section>
    {trial.criteria.some(c=>c.rejected)&&<section className="card stack-tight" id="suppression"><h2>Suppressed evidence</h2>{trial.criteria.filter(c=>c.rejected).map(c=><div key={c.id}><p>{c.reason}</p><Button onClick={()=>setSelected(c.id)}>Inspect {criterionName(c.id)}</Button></div>)}</section>}
    {check && <section id="source-pair" className="stack-tight evidence-focus" aria-label="Selected criterion evidence">
      <div className="row spread wrap"><h2>Evidence for <span title={check.id}>{criterionName(check.id)}</span></h2><Badge value={check.status} /></div>
      <div className="evidence-grid">
        <section className="card chart-evidence stack-tight">
          <span className="eyebrow">Synthetic patient evidence</span>
          {check.evidence.length ? check.evidence.map(row => <div className="stack-tight" key={row.doc_id + row.quote}>
            <div className="row wrap"><span title={row.doc_id}>{patient.documents.find(d=>d.id===row.doc_id)?.title||documentName(row.doc_id)}</span><span className="small muted">{row.date || 'Date unavailable'}</span></div><p>{row.quote}</p>
          </div>) : <p className="muted">{check.rejected ? 'A proposed chart excerpt failed source verification.' : 'No definitive excerpt is recorded for this check.'}</p>}
        </section>
        {check.evidence.length ? <svg className="evidence-connector" viewBox="0 0 48 40" aria-hidden="true">
          <motion.path key={check.id} d="M2 25C14 25 28 8 46 8" fill="none" stroke="currentColor" strokeWidth="1.5"
            initial={{ pathLength: reduced ? 1 : 0 }} animate={{ pathLength: 1 }} transition={{ duration: reduced ? 0 : 0.3, ease: easeOut }} />
        </svg> : <span className="evidence-connector" aria-hidden="true" />}
        <EvidenceQuote id={trial.id} check={check} quote={check.quote} />
      </div>
      <p className="small muted">{check.reason}</p>
    </section>}
    <CriterionTable rows={trial.criteria} active={selected} trial={trial} patient={patient} choose={id=>setSelected(selected===id?undefined:id)} />
    <section id="review-action" className="card stack-tight">
      <h2>Coordinator review</h2>
      <label htmlFor="review-note" className="small muted">Review note</label>
      <textarea id="review-note" maxLength={2000} value={note} onChange={event => setNote(event.target.value)} rows={3} />
      <div className="row wrap">
        <Button tone="accept" disabled={Boolean(saving)} onClick={() => void save('accept for review')}><Check size={16} strokeWidth={1.5} aria-hidden="true" />Accept for review</Button>
        <Button tone="reject" disabled={Boolean(saving)} onClick={() => void save('reject')}><X size={16} strokeWidth={1.5} aria-hidden="true" />Reject</Button>
        <Button tone="flag" disabled={Boolean(saving)} onClick={() => void save('flag for clinician')}><Flag size={16} strokeWidth={1.5} aria-hidden="true" />Flag for clinician</Button>
        <Button disabled={Boolean(saving) || !note.trim()} onClick={() => void save('comment')}>Save comment</Button>
      </div>
    </section>
  </div>;
}
