import { lazy, Suspense, useEffect, useState } from 'react';
import { Command } from 'cmdk';
import {
  Activity, ArrowRight, BookOpenCheck, ChartNoAxesColumnIncreasing, CircleHelp, ClipboardList,
  FileSearch, FlaskConical, History, LayoutGrid, Maximize2, Moon, Printer, Search, Sun,
} from 'lucide-react';
import { Toaster, toast } from 'sonner';
import { api, type Job, type ReviewRequest, type Trial, type Workspace, unwrap } from './api/client';
import { Button, Hint, Modal } from './components/ui/primitives';
import { BrandMark, EmptyState, fieldName, PatientPanel, PipelineStepper, TrialCard, TrustStrip } from './components/tb/core';
import { TrialDetail } from './components/tb/TrialDetail';
import { Planner } from './components/tb/Planner';
const Performance = lazy(() => import('./components/tb/Metrics').then(module => ({ default: module.Performance })));
import { RegistryRecheck, ReviewTimeline } from './components/tb/Audit';
import { Design } from './components/tb/Design';
import { Printable } from './components/tb/Printable';

import { Overview } from './components/tb/Overview';
import { Measurement } from './components/tb/Measurement';
const sections = [
  { id:'overview',name:'Overview',icon:BookOpenCheck },
  { id: 'workspace', name: 'Screening', icon: LayoutGrid },
  { id: 'evidence', name: 'Trial evidence', icon: FileSearch },
  { id: 'planner', name: 'Lookup planner', icon: ClipboardList },
  { id:'reviewer',name:'Reviewer mode',icon:ClipboardList },
  { id:'timed',name:'Timed session',icon:Activity },
  { id: 'metrics', name: 'Performance', icon: ChartNoAxesColumnIncreasing },
  { id: 'audit', name: 'Review log', icon: History },
  { id: 'registry', name: 'Registry recheck', icon: BookOpenCheck },
] as const;
type View = typeof sections[number]['id'];
const query = new URLSearchParams(window.location.search);
const initial = sections.find(page => page.id === query.get('view'))?.id ?? 'overview';
const isDesign = import.meta.env.DEV && window.location.pathname === '/design';

function initials() {
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
}

export function App() {
  const [view,setView] = useState<View>(initial);
  const [theme,setTheme] = useState(() => localStorage.getItem('tb-theme') || initials());
  const [density,setDensity] = useState(() => localStorage.getItem('tb-density') || 'comfortable');
  const [present,setPresent] = useState(false);
  const [patient,setPatient] = useState(query.get('patient') || 'P-001');
  const [workspace,setWorkspace] = useState<Workspace>();
  const [selected,setSelected] = useState(query.get('trial') || '');
  const [source,setSource] = useState<'frozen'|'live'>('frozen');
  const [fixture,setFixture] = useState(true);
  const [filter,setFilter]=useState('');
  const [tour,setTour]=useState(-1);
  const [job,setJob] = useState<Job>();
  const [jobId,setJobId] = useState('');
  const [working,setWorking] = useState(false);
  const [error,setError] = useState('');
  const [bootAttempt,setBootAttempt] = useState(0);
  const [about,setAbout] = useState(false);
  const [expanded,setExpanded] = useState(false);
  const [commands,setCommands] = useState(false);
  const [reviewPulse,setReviewPulse] = useState(0);

  useEffect(() => { document.documentElement.dataset.theme=theme; localStorage.setItem('tb-theme',theme); }, [theme]);
  useEffect(() => { document.documentElement.dataset.density=density; localStorage.setItem('tb-density',density); }, [density]);
  useEffect(() => { document.documentElement.dataset.present=String(present); }, [present]);
  useEffect(() => {
    function shortcuts(event: KeyboardEvent) {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault(); setCommands(value=>!value); return;
      }
      if (event.target instanceof HTMLElement && ['INPUT','TEXTAREA','SELECT'].includes(event.target.tagName)) return;
      if (event.key.toLowerCase()==='p' && !event.ctrlKey && !event.metaKey && !event.altKey) setPresent(value=>!value);
    }
    document.addEventListener('keydown',shortcuts);
    return () => document.removeEventListener('keydown',shortcuts);
  }, []);
  useEffect(() => {
    const controller = new AbortController();
    void api.GET('/api/workspace', { params: { query: { patient_id:patient } }, signal:controller.signal })
      .then(({data,error})=>{ if (!controller.signal.aborted) setWorkspace(unwrap(data,error,'The screening workspace could not load')); })
      .catch((reason:Error)=>{ if (!controller.signal.aborted) setError(reason.message); });
    return () => controller.abort();
  }, [patient,bootAttempt]);
  useEffect(() => {
    if (!jobId) return;
    let running=true;
    let timer:ReturnType<typeof setTimeout>|undefined;
    const refresh = async () => {
      try {
        const response = await api.GET('/api/screen/{job_id}',{params:{path:{job_id:jobId}}});
        if (!running) return;
        const current=unwrap(response.data,response.error,'Screening progress is unavailable');
        setJob(current);
        if (current.state==='running') { timer=setTimeout(()=>void refresh(),650); return; }
        setWorking(false);
        setJobId('');
        if (current.state==='error') setError(current.error || 'Could not finish screening');
        else toast.success('Screening complete');
      } catch (reason) {
        if (running) { setWorking(false); setJobId(''); setError(reason instanceof Error?reason.message:'Screening failed'); }
      }
    };
    void refresh();
    return () => { running=false; if(timer)clearTimeout(timer); };
  }, [jobId]);

  const usable = workspace?.patient.id === patient ? workspace : undefined;
  const trials = (job?.state === 'complete' ? job.trials : usable?.trials) ?? [];
  const currentTrial = trials.find(trial => trial.id===selected) ?? trials[0];

  const filtered = filter ? trials.filter(t=>t.verdict==='NEEDS_INFO'&&t.score.blocking_facts.includes(filter)) : trials;
  const tourSteps=[
    ['workspace','Review the ranked P-001 shortlist.',''],
    ['evidence','This trial requires HER2-positive disease. The chart records HER2-negative.','decision-path'],
    ['evidence','Read the exact registry and chart excerpts side by side.','source-pair'],
    ['evidence','An intentionally inexact fixture quote is suppressed.','suppression'],
    ['planner','Two oncology notes disagree. Reveal and confirm the medication record.','planner-conflict'],
    ['evidence','The coordinator can record a decision and a reason.','review-action'],
    ['metrics','See measured results and which KPIs need human review.','']
  ] as const;
  function goTour(i:number) {
    const step=tourSteps[i];if(!step){setTour(-1);return;}
    if(i===0){if(patient!=='P-001')changePatient('P-001');setJob(undefined);setJobId('');setFixture(true);setFilter('');setExpanded(true);}
    setSelected('NCT07455188');setTour(i);navigate(step[0]);
  }
  useEffect(()=>{const anchor=tourSteps[tour]?.[2];if(!anchor)return;
    let count=0;const timer=setInterval(()=>{const node=document.getElementById(anchor);if(node){node.scrollIntoView({block:'center'});clearInterval(timer)}else if(++count>30)clearInterval(timer)},100);
    return ()=>clearInterval(timer);
  },[tour]);
  function navigate(page:View) {
    if(isDesign) { window.location.assign(page==='overview' ? '/' : `/?view=${page}`); return; }
    setView(page); setCommands(false);
    const next = new URL(window.location.href);
    if (page === 'overview') next.searchParams.delete('view'); else next.searchParams.set('view',page);
    window.history.replaceState(null,'',next);
    window.scrollTo({top:0});
  }
  function open(trial:Trial) { setSelected(trial.id); navigate('evidence'); }
  function changePatient(value:string) {
    setFilter('');setPatient(value); setExpanded(false); setWorkspace(undefined); setJob(undefined); setJobId(''); setSelected(''); setError('');
  }
  async function start() {
    setJob(undefined); setError(''); setWorking(true);
    try {
      const response = await api.POST('/api/screen',{body:{
        patient_id:patient, mode:source, provider:fixture?'fixture':'configured',count:8,
      }});
      setJobId(unwrap(response.data,response.error,'The screening job could not start').job_id);
    } catch (reason) {
      setError(reason instanceof Error?reason.message:'The screening job could not start');
      setWorking(false);
    }
  }
  async function submit(action: ReviewRequest['action'], comment:string) {
    if (!currentTrial) return;
    try {
      const result=await api.POST('/api/reviews',{body:{run_id:job?.run_id??null,patient_id:patient,trial_id:currentTrial.id,action,comment}});
      unwrap(result.data,result.error,'The review could not be saved');
      setReviewPulse(value=>value+1); toast.success('Coordinator review saved');
    } catch (reason) { toast.error(reason instanceof Error?reason.message:'The review could not be saved'); }
  }

  const title = isDesign ? 'Design system' : sections.find(item=>item.id===view)?.name ?? 'Screening';
  return <>
    <a href="#main" className="skip">Skip to content</a>
    <div className="shell">
      <aside className="rail">
        <a className="brand" href="/" aria-label="TrialBridge home"><span className="brand-icon"><BrandMark /></span>TrialBridge</a>
        <div className="stack-tight"><span className="eyebrow">Workspace</span><nav aria-label="Workspace">
          {sections.map(item=><button className="nav-btn" type="button" key={item.id}
            aria-current={!isDesign&&view===item.id?'page':undefined} onClick={()=>{setTour(-1);navigate(item.id)}}>
            <item.icon size={16} strokeWidth={1.5} aria-hidden="true" />{item.name}
          </button>)}
        </nav></div>
        <div className="rail-fill" />
        <div className="rail-bottom secondary-chrome">
          <Button tone="ghost" className="rail-action" onClick={()=>setAbout(true)}><CircleHelp size={16} strokeWidth={1.5} aria-hidden="true" />About TrialBridge</Button>
          {import.meta.env.DEV&&<a className="nav-btn" href="/design" aria-current={isDesign?'page':undefined}>Design system</a>}
        </div>
      </aside>
      <div className="main">
        <header className="mast row spread wrap"><div className="mast-title row"><span className="crumb-left">Workspace /</span><strong>{title}</strong></div>
          <div className="row wrap">
            <Button className="secondary-chrome" onClick={()=>setCommands(true)} aria-label="Open command palette"><Search size={16} strokeWidth={1.5} aria-hidden="true" /><span className="search-name">Search</span><kbd>Ctrl K</kbd></Button>
            <Hint text={theme==='dark'?'Use light theme':'Use dark theme'}>
              <Button tone="ghost" className="icon-button" aria-label={theme==='dark'?'Use light theme':'Use dark theme'} onClick={()=>setTheme(theme==='dark'?'light':'dark')}>
                {theme==='dark'?<Sun size={16} strokeWidth={1.5} />:<Moon size={16} strokeWidth={1.5} />}
              </Button>
            </Hint>
            <Hint text="Presentation mode (P)"><Button tone="ghost" className="icon-button" aria-pressed={present} aria-label="Presentation mode" onClick={()=>setPresent(value=>!value)}><Maximize2 size={16} strokeWidth={1.5} /></Button></Hint>
          </div></header>
        <main className="content" id="main" tabIndex={-1}>
          {!usable && <div className="stack" aria-busy={!error}>
            {error ? <EmptyState title="Workspace unavailable" body={error} action={<Button onClick={()=>{setError('');setBootAttempt(value=>value+1);}}>Retry</Button>} /> :
              <><div className="skeleton skeleton-heading" /><div className="grid-workspace"><div className="stack"><div className="skeleton skeleton-card" /><div className="skeleton skeleton-card" /></div><div className="skeleton skeleton-panel" /></div></>}
          </div>}
          {usable && <>
            {!isDesign&&<TrustStrip workspace={usable} job={job} />}
            {isDesign ? <Design workspace={usable} /> : <>
              {tour>=0&&<aside className="card tour row spread wrap" aria-label="Guided tour"><div><strong>Guided demo · {tour+1} of {tourSteps.length}</strong><p>{tourSteps[tour]?.[1]}</p></div><div className="row"><Button onClick={()=>setTour(-1)}>Skip tour</Button><Button tone="primary" onClick={()=>goTour(tour+1)}>{tour===tourSteps.length-1?'Finish tour':'Next step'}</Button></div></aside>}
              {view==='overview'&&<Overview start={()=>goTour(0)}/>}
              {(view==='reviewer'||view==='timed')&&<Measurement key={view} timed={view==='timed'} patient={patient}/>}
              {view === 'workspace' && <>
                <section className="hero">
                  <div className="hero-copy"><span className="eyebrow">Coordinator workspace</span><h1>Patient screening</h1><p>Assess recruiting trials against a synthetic chart.</p></div>
                  <div className="row wrap"><Button onClick={()=>window.print()}><Printer size={16} strokeWidth={1.5} aria-hidden="true" />Print report</Button>
                    <Button tone="primary" disabled={working} onClick={()=>void start()}>
                      {working?<span className="spinner" aria-hidden="true" />:<Activity size={16} strokeWidth={1.5} aria-hidden="true" />}Screen patient
                    </Button></div>
                </section>
                <div className="controls row wrap">
                  <label className="row small">Patient <select value={patient} disabled={working} onChange={event=>changePatient(event.target.value)}>
                    {usable.patients.map(item=><option key={item.id} value={item.id}>{item.id} · {fieldName(item.condition)}</option>)}
                  </select></label>
                  <label className="row small">Trial source <select value={source} onChange={event=>setSource(event.target.value as typeof source)} disabled={working}>
                    <option value="frozen">Frozen snapshot</option><option value="live">Live registry</option>
                  </select></label>
                  <label className="toggle row small"><input type="checkbox" checked={fixture} onChange={event=>setFixture(event.target.checked)} disabled={working} />Rules only</label>
                </div>
                {working&&<PipelineStepper job={job} />}
                {error&&<section className="error-panel row spread wrap" role="alert"><span>{error}</span><Button onClick={()=>void start()}>Retry</Button></section>}
                <div className="grid-workspace">
                  <section className="stack" aria-label="Trial shortlist">
                    <div className="row spread wrap"><h2>Trial shortlist</h2><span className="tag">{trials.length} {job?.state==='complete'?'screened':'snapshot candidates'}</span></div>
                    {job?.state !== 'complete'&&<p className="small muted">Rules-only preview from the frozen chart and registry. Open a study to inspect its evidence.</p>}
                    {filter&&<p>Showing studies with {fieldName(filter)} <Button onClick={()=>setFilter('')}>Clear filter</Button></p>}
                    {(expanded ? filtered : filtered.slice(0,4)).map((trial,index)=><TrialCard key={trial.id} trial={trial} active={selected===trial.id} index={index} open={()=>open(trial)} />)}
                    {filtered.length>4&&<Button onClick={()=>setExpanded(value=>!value)}>{expanded ? 'Show first 4 trials' : `Show all ${filtered.length} trials`}</Button>}
                    {trials.length===0&&<EmptyState title="No recruiting trials found" body="Try the frozen snapshot or select another synthetic chart." />}
                  </section>
                  <PatientPanel patient={usable.patient} showPlanner={()=>navigate('planner')} />
                </div>
              </>}
              {view === 'evidence' && (currentTrial
                ? <TrialDetail key={currentTrial.id} trial={currentTrial} patient={usable.patient} aiAvailable={usable.ai_available&&source==='frozen'} back={()=>navigate('workspace')} submit={submit} />
                : <EmptyState title="No study selected" body="Screen a patient and open an evidence card." action={<Button onClick={()=>navigate('workspace')}>Open screening</Button>} />)}
              {view === 'planner' && <Planner rows={job?.state==='complete'?job.worklist??[]:usable.worklist} filter={field=>{setFilter(field);setExpanded(true);navigate('workspace')}} />}
              {view === 'metrics' && <Suspense fallback={<div className="skeleton skeleton-panel" />}><Performance /></Suspense>}
              {view === 'audit' && <ReviewTimeline patient={patient} pulse={reviewPulse} job={job} />}
              {view === 'registry' && <RegistryRecheck key={patient} trials={trials} />}
            </>}
          </>}
        </main>
        <footer className="footer">
          <p>Decision support only. A coordinator reviews every result.</p>
          <p>TrialBridge · Built by Accenture team RoboHive · Powered by OpenAI for submission · Prototype for PQR Pharma · Synthetic data only</p>
        </footer>
      </div>
    </div>
    {usable && <Printable patient={usable.patient} workspace={usable} trials={trials} />}
    <Modal open={about} change={setAbout} title="About TrialBridge">
      <p>Built by Accenture team RoboHive. Powered by OpenAI for submission. Prototype for PQR Pharma. Synthetic data only.</p>
      <div className="row wrap"><label htmlFor="density">Interface density</label><select id="density" value={density} onChange={event=>setDensity(event.target.value)}>
        <option value="comfortable">Comfortable</option><option value="compact">Compact</option>
      </select></div>
      <p className="small muted">A coordinator reviews every pre-screen result.</p>
    </Modal>
    <Modal open={commands} change={setCommands} title="Go to">
      <Command label="Search workspace commands" className="command">
        <div className="row command-input"><Search size={20} strokeWidth={1.5} aria-hidden="true" />
          <Command.Input placeholder="Find a screen or action" aria-label="Search screens and actions" /></div>
        <Command.List><Command.Empty>No matching screens.</Command.Empty><Command.Group heading="Workspace">
          {sections.map(item=><Command.Item key={item.id} onSelect={()=>navigate(item.id)}><item.icon size={16} strokeWidth={1.5} aria-hidden="true" />
            {item.name}<ArrowRight size={14} strokeWidth={1.5} aria-hidden="true" /></Command.Item>)}
        </Command.Group><Command.Group heading="Actions"><Command.Item onSelect={()=>{setCommands(false);window.print();}}>Print patient report</Command.Item></Command.Group></Command.List>
      </Command>
    </Modal>
    <Toaster position="bottom-right" theme={theme==='dark'?'dark':'light'} toastOptions={{ className:'tb-toast' }} />
  </>;
}
