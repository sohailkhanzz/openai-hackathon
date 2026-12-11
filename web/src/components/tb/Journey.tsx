import { useEffect,useState } from 'react';
import type {components} from '../../api/generated';
import {api,unwrap,type Workspace,type Job,type Trial} from '../../api/client';
import {Button} from '../ui/primitives';
import {Badge,displayTime,fieldName,TrialCard} from './core';

type Summary=components['schemas']['PatientSummary'];
type Event=components['schemas']['ScreeningEvent'];
type Replay=components['schemas']['SavedReplay'];
export const journeySteps=['Choose a patient','Read the chart','Run screening','Shortlist','What to collect next','Record decision'];
export function JourneySteps({step}:{step:number}){
  return <ol className="journey-steps" aria-label="Screening journey">{journeySteps.map((name,i)=><li key={name} aria-current={step===i+1?'step':undefined}><span>{i+1}</span>{name}</li>)}</ol>;
}
function describe(event:Event){
  const p=event.payload;
  switch(event.type){
    case 'run_started':return 'Started screening '+p.patient_id+' against '+p.trial_count+' studies.';
    case 'trial_loaded':return 'Reading '+p.chart_criteria_count+' chart requirements for '+p.nct_id+'.';
    case 'criterion_classified':return p.category==='chart'?'This requirement can be checked from the chart.':'This line is retained for later coordinator review.';
    case 'evidence_ranked':return 'Found relevant records to inspect for this requirement.';
    case 'quote_verified':return p.passed?'Both quotes were found exactly in their sources.':'A proposed quote failed verification. The claim stays suppressed.';
    case 'check_result':return (p.category==='chart'?'Chart check '+p.result: 'Deferred confirmation')+' · '+p.reason;
    case 'trial_verdict':return 'Study assessment recorded. The coordinator reviews the supporting evidence.';
    case 'worklist_updated':return 'Updated the list of information to collect.';
    case 'run_finished':return 'Screening finished. The explained shortlist is ready.';
    default:return 'Recorded screening event.';
  }
}
export function Journey({workspace,job,working,step,setStep,choose,start,open,planner,filter,clearFilter,source,setSource,onReplay,fixture,setFixture,error}:{
  workspace:Workspace;job?:Job;working:boolean;step:number;setStep:(s:number)=>void;choose:(id:string)=>void;
  start:()=>Promise<void>;open:(trial:Trial)=>void;planner:()=>void;filter:string;clearFilter:()=>void;
  source:'frozen'|'live';setSource:(s:'frozen'|'live')=>void;fixture:boolean;setFixture:(b:boolean)=>void;error:string;onReplay:(label?:string)=>void;
}){
  const [summary,setSummary]=useState<Summary>(),[problem,setProblem]=useState('');
  const [paused,setPaused]=useState(false),[cursor,setCursor]=useState(0),[replay,setReplay]=useState<Replay>();
  useEffect(()=>{const controller=new AbortController();setSummary(undefined);
    void api.GET('/api/patients/{patient_id}/summary',{params:{path:{patient_id:workspace.patient.id}},signal:controller.signal})
      .then(r=>{setSummary(unwrap(r.data,r.error,'The patient chart could not load'));setProblem('')})
      .catch(e=>{if(!controller.signal.aborted)setProblem(e.message)});
    return ()=>controller.abort();
  },[workspace.patient.id]);
  useEffect(()=>{if(working){setReplay(undefined);setCursor(0)}},[working]);
  useEffect(()=>{onReplay(replay?.label);return ()=>onReplay(undefined)},[replay?.label,onReplay]);
  const [condition,setCondition]=useState(''),[search,setSearch]=useState(''),[scenario,setScenario]=useState(''),[allPatients,setAllPatients]=useState(false);
  const conditions=[...new Set(workspace.patients.map(p=>p.condition))].sort();
  const scenarios=[...new Set(workspace.patients.flatMap(p=>p.tags))].sort();
  const matches=workspace.patients.filter(p=>(!condition||p.condition===condition)&&(!scenario||p.tags.includes(scenario))&&
    [p.id,p.condition,p.story,String(p.age),p.sex,...p.tags].join(' ').toLowerCase().includes(search.toLowerCase()));
  const preferred=['P-001','P-005','P-010'];
  const priority=new Map(preferred.map((id,index)=>[id,index]));
  const ordered=[...matches].sort((a,b)=>(priority.get(a.id)??preferred.length)-(priority.get(b.id)??preferred.length)||a.id.localeCompare(b.id));
  const representatives=ordered.filter((p,i)=>ordered.findIndex(other=>other.condition===p.condition)===i);
  const cards=allPatients||condition||search||scenario?ordered:representatives;
  const events=replay?.events??job?.events??[];
  const visible=paused?events.slice(0,cursor):events;
  const current=visible.at(-1);
  const loaded=visible.filter(e=>e.type==='trial_loaded');
  const trials=(job?.trials??[]).filter(t=>!filter||t.verdict==='NEEDS_INFO'&&t.score.blocking_facts.includes(filter));
  const documents=current?.type==='evidence_ranked'?(current.payload.documents as {id:string;title:string;date:string}[]):[];
  async function loadReplay(){
    if(!job?.run_id)return;
    try {
      const response=await api.GET('/api/runs/{run_id}/replay',{params:{path:{run_id:job.run_id}}});
      setReplay(unwrap(response.data,response.error,'Recorded events are unavailable'));setPaused(true);setCursor(0);setStep(3);
    }catch(e){setProblem(String(e))}
  }
  function choosePatient(id:string){setReplay(undefined);setPaused(false);setCursor(0);choose(id);setStep(2)}
  return <div className="stack">
    {problem&&<p role="alert">{problem}</p>}{error&&<section className="error-panel stack-tight" role="alert"><p>{error}</p><div className="row wrap">
      <Button disabled={working} onClick={()=>{setPaused(false);setStep(3);void start()}}>Retry screening</Button>
      {step===3&&<Button disabled={working} onClick={()=>setStep(2)}>Back to chart</Button>}
    </div></section>}
    {step===1&&<section className="stack"><h2>Choose a patient</h2>
      <p>{workspace.patients.length} synthetic patients across {conditions.length} conditions. Browse different ages, medical histories and information gaps.</p>
      <div className="controls row wrap">
        <label>Search patients <input type="search" value={search} onChange={e=>setSearch(e.target.value)} placeholder="Condition, patient ID or story"/></label>
        <label>Condition <select value={condition} onChange={e=>setCondition(e.target.value)}><option value="">All conditions</option>{conditions.map(c=><option key={c} value={c}>{fieldName(c)} ({workspace.patients.filter(p=>p.condition===c).length})</option>)}</select></label>
        <label>Situation <select value={scenario} onChange={e=>setScenario(e.target.value)}><option value="">All situations</option>{scenarios.map(s=><option key={s}>{s}</option>)}</select></label>
      </div>
      {!condition&&!search&&!scenario&&!allPatients&&<p className="small muted">Showing one starting case for each condition.</p>}
      <div className="featured-patients">{cards.map(p=><article className="card stack patient-choice-card" key={p.id}><span className="eyebrow">{fieldName(p.condition)} · {p.id}</span>
        <h3>{p.age===null?'Age not recorded':p.age+' years'} · {fieldName(p.sex)}</h3><p>{p.story}</p>
        <div className="row wrap">{p.tags.map(tag=><span className="tag" key={tag}>{tag}</span>)}</div>
        <Button tone="primary" onClick={()=>choosePatient(p.id)}>Read chart for {p.id}</Button></article>)}</div>
      {!condition&&!search&&!scenario&&<Button onClick={()=>setAllPatients(value=>!value)}>{allPatients?'Show one case per condition':'Browse all '+workspace.patients.length+' patients'}</Button>}
      {!cards.length&&<p>No patients match these filters. Clear a filter or try a different search.</p>}
    </section>}
    {step===2&&<section id="patient-timeline" className="stack"><div className="row spread wrap"><div><h2>Read the chart</h2><p>{workspace.patient.id} · {summary?.story}</p></div><Button onClick={()=>setStep(1)}>Choose another patient</Button></div>
      <p>A patient chart contains the doctor's notes, scan findings, test results and treatment history. Highlighted text supports the recorded facts.</p>
      {!summary&&<div className="skeleton skeleton-card"/>}
      {summary&&<><div className="row wrap controls"><label>Trial source <select value={source} onChange={e=>setSource(e.target.value as 'frozen'|'live')}><option value="live">Live ClinicalTrials.gov</option><option value="frozen">Saved registry capture (offline demo)</option></select></label><label className="row"><input type="checkbox" checked={fixture} onChange={e=>setFixture(e.target.checked)}/>Rules only</label></div>
        <p className="source-explanation">{source==='live'?'This will fetch current recruiting trials and run a new screening.':'This uses a saved registry capture and runs a new screening against those older records.'} Rules only controls the checks and works without an AI key.</p>
        <Button tone="primary" disabled={working} onClick={()=>{setStep(3);void start()}}>{source==='live'?'Fetch live trials and start new screening':'Screen the saved registry capture'}</Button>
        {summary.issues.length>0&&<section className="card chart-warning stack-tight" aria-label="Chart information to verify"><h3>Information to verify</h3>{summary.issues.map((issue,i)=><p key={i}><span className="tag tag-unknown">{fieldName(issue.kind)}</span> {fieldName(issue.field)} · {issue.reason}</p>)}</section>}
        <ol className="document-timeline">{summary.patient.documents.map(d=>{const fact=summary.patient.facts.find(f=>f.source===d.id&&d.text.includes(f.quote));const index=fact?d.text.indexOf(fact.quote):-1;const issues=summary.issues.filter(i=>i.document_ids.includes(d.id));return <li className="card stack-tight" key={d.id}><div className="row spread wrap"><strong title={d.id}>{d.title}</strong><time>{d.date}</time></div><span className="eyebrow">{d.type}</span><p>{fact&&index>=0?<>{d.text.slice(0,index)}<mark>{fact.quote}</mark>{d.text.slice(index+fact.quote.length)}</>:d.text}</p>
          <div className="row wrap">{summary.patient.facts.filter(f=>f.source===d.id).map((f,i)=><span className="tag" key={f.field+i} title={f.quote}>{fieldName(f.field)} · {String(f.value)} {f.unit}</span>)}{issues.map((i,n)=><span className="tag tag-unknown" key={n}>{fieldName(i.kind)}</span>)}</div></li>})}</ol></>}
    </section>}
    {step===3&&<section id="screening-events" className="stack">
      <div className="row spread wrap"><h2>{replay?'Recorded replay':working?'Screening now':job?.state==='complete'?'New screening finished':'Screening status'}</h2><div className="row wrap"><Button disabled={!events.length} aria-pressed={paused} onClick={()=>{setPaused(!paused);setCursor(visible.length)}}>{paused?(replay?'Show all recorded events':'Follow latest received events'):'Pause and explain'}</Button>
        {paused&&<Button disabled={cursor>=events.length} onClick={()=>setCursor(n=>n+1)}>Next event</Button>}
        {paused&&<Button onClick={()=>setCursor(0)}>First event</Button>}
        {job?.state==='complete'&&<Button onClick={()=>{setPaused(false);setReplay(undefined);setStep(4)}}>View shortlist</Button>}</div></div>
      {replay?<section className="card replay-notice"><strong>RECORDED REPLAY</strong><p>{replay.label}</p><p>These are saved events from that completed run.</p></section>:<section className="card stack-tight">
        <strong>{working&&job?.step==='Retrieve'?(source==='live'?'Fetching current registry records now':'Loading the saved registry capture'):working?'New screening in progress':job?.state==='complete'?'This is a newly completed screening':error?'Screening stopped':'Waiting to start a new screening'}</strong>
        <p>{job?.registry_source?.mode==='frozen'?'Source is a saved registry capture.':source==='live'?'Source is the live ClinicalTrials.gov registry.':'Source is a saved registry capture.'}</p>
        {job?.registry_source?.retrieved_at&&<p>{job.registry_source.mode==='live'?'Retrieved':'Captured'} {displayTime(job.registry_source.retrieved_at)}</p>}
        {job?.created_at&&<p className="small">Run started {displayTime(job.created_at)} · {job.run_id}</p>}
        {paused&&<p className="tag tag-unknown">{working?'Explanation paused. Screening continues in the background.':'You are inspecting saved events from this finished run.'}</p>}
      </section>}
      <div className="screening-grid"><section className="stack" aria-label="Studies loaded during screening">{loaded.map(e=><article className="card stack-tight" key={e.sequence}><span className="mono">{String(e.payload.nct_id)}</span><h3>{String(e.payload.title)}</h3><p>{String(e.payload.chart_criteria_count)} chart requirements loaded</p>{visible.some(v=>v.type==='trial_verdict'&&v.payload.nct_id===e.payload.nct_id)&&<span className="tag">Assessment recorded</span>}</article>)}</section>
      <aside className="card stack event-narration" aria-label="Screening explanation"><span className="eyebrow">{replay?'Recorded events':paused?'Received events being inspected':'Events received'} · showing {visible.length} of {events.length}</span><h3>{error?'Screening stopped before completion.':current?describe(current):paused?'Select Next event to inspect the recorded work.':working&&job?.step==='Retrieve'?'Retrieving trial records before the checks begin.':'Waiting for the first screening event.'}</h3>
        {current&&<><span className="small mono">{current.recorded_at}</span>{Boolean(current.payload.source_id)&&<span title={String(current.payload.source_id)}>Requirement {String(current.payload.source_id).replace(/^C0*/,'')}</span>}</>}
        {documents.map(d=><p key={d.id}>Found evidence in {d.title} · {d.date}</p>)}
        {Boolean(current?.payload.registry_quote)&&<blockquote>Registry · {String(current?.payload.registry_quote)}</blockquote>}
        {Boolean(current?.payload.chart_quote)&&<blockquote>Chart · {String(current?.payload.chart_quote)}</blockquote>}
        {current?.type==='check_result'&&current.payload.category==='chart'&&<Badge value={String(current.payload.result)}/>}
      </aside></div>
    </section>}
    {step===4&&<section className="stack" id="trial-shortlist" aria-label="Trial shortlist"><div className="row spread wrap"><h2>Trial shortlist</h2><span>{trials.length} screened</span></div><p className="fresh-result-label">New run {job?.run_id} · {job?.registry_source?.mode==='live'?'Live registry records':'Saved registry records'}{job?.registry_source?.retrieved_at?' · '+displayTime(job.registry_source.retrieved_at):''}</p>
      <p className="small muted">Counts show completed chart checks, not an eligibility probability. A coordinator confirms eligibility at review.</p>
      <div className="row wrap"><Button onClick={()=>void loadReplay()}>Open recorded replay</Button><Button tone="primary" onClick={planner}>What to collect next</Button><Button onClick={()=>setStep(1)}>Choose another patient</Button><Button onClick={()=>window.print()}>Print report</Button></div>
      {filter&&<p>Showing studies with {fieldName(filter)} <Button onClick={clearFilter}>Clear filter</Button></p>}
      {trials.map((trial,index)=><div className="stack-tight" key={trial.id}><TrialCard trial={trial} index={index} active={false} open={()=>open(trial)}/><p className="small muted">{trial.ranking_reason}</p></div>)}
    </section>}
  </div>;
}
