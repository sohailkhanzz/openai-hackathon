import { useEffect,useState } from 'react';
import type { Patient,Trial } from '../../api/client';
import { Button } from '../ui/primitives';
import { criterionName } from './core';

type Kind='labels'|'criteria'|'references';
type Case={patient_id:string;nct_id:string;title:string;registry:string;demographics:Record<string,string|null>;documents:Patient['documents'];assistance?:Trial};
type Item=Case&{index:number;total:number;token:string;source_id?:string;source_quote?:string;interpretation?:string;excerpt?:string;doc_id?:string};
type Session={id:string;mode:'manual'|'assisted'|'complete';index:number;total:number;started:number;times:Record<string,number>;case:Case|null};
async function request<T>(path:string,body?:unknown):Promise<T>{
  const r=await fetch('/api/measurement/'+path,body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  if(!r.ok)throw Error('Could not save or load this item. Check the fields and retry.');
  return r.json();
}
function Sources({item}:{item:Case}){
  return <div className="stack"><h2>{item.title}</h2><p className="mono">{item.patient_id} · {item.nct_id}</p>
    <div className="grid-halves"><section className="card stack-tight"><h3>Synthetic chart</h3>{item.documents.map(d=><div key={d.id}><strong title={d.id}>{d.title} · {d.date}</strong><p>{d.text}</p></div>)}</section>
    <section className="card stack-tight"><h3>Frozen eligibility text</h3><p>{Object.entries(item.demographics).filter(([,v])=>v).map(([k,v])=>k.replace('_',' ')+' '+v).join(' · ')}</p><div className="source-text" tabIndex={0} role="region" aria-label="Full registry text">{item.registry}</div></section></div></div>
}
const options=[['ELIGIBLE','Eligible'],['NOT_ELIGIBLE','Not eligible'],['UNKNOWN','Needs info']];
export function Measurement({timed,patient}:{timed:boolean;patient:string}){
  const [kind,setKind]=useState<Kind>('labels'),[index,setIndex]=useState(0),[item,setItem]=useState<Item>();
  const [reviewer,setReviewer]=useState(''),[reason,setReason]=useState(''),[value,setValue]=useState(''),[category,setCategory]=useState('');
  const [message,setMessage]=useState(''),[busy,setBusy]=useState(false),[session,setSession]=useState<Session>(),[now,setNow]=useState(Date.now());
  useEffect(()=>{let live=true;setItem(undefined);setReason('');setValue('');setCategory('');
    if(!timed)request<Item>('item?kind='+kind+'&index='+index).then(r=>{if(live)setItem(r)}).catch(e=>{if(live)setMessage(e.message)});
    return ()=>{live=false};
  },[timed,kind,index]);
  useEffect(()=>{if(!timed)return;const id=sessionStorage.getItem('tb-timer');if(id)request<Session>('timed/'+id).then(setSession).catch(()=>sessionStorage.removeItem('tb-timer'));
  },[timed]);
  useEffect(()=>{if(!session||session.mode==='complete')return;const t=setInterval(()=>setNow(Date.now()),500);return ()=>clearInterval(t)},[session]);
  async function act(fn:()=>Promise<void>){setBusy(true);setMessage('');try{await fn()}catch(e){setMessage(String(e))}finally{setBusy(false)}}
  async function save(){if(!item)return;await request('label',{kind,index,reviewer,reason,value,category,token:item.token});setMessage('Reviewer observation saved.');if(index+1<item.total)setIndex(index+1)}
  async function start(){const s=await request<Session>('timed',{patient_id:patient,reviewer});sessionStorage.setItem('tb-timer',s.id);setSession(s)}
  async function finish(decision:string){if(!session?.case)return;const s=await request<Session>('timed/'+session.id+'/decision',{nct_id:session.case.nct_id,mode:session.mode,decision});setSession(s);if(s.mode==='complete')sessionStorage.removeItem('tb-timer')}
  return <div className="stack"><div className="hero"><div className="hero-copy"><span className="eyebrow">Human measurement</span><h1>{timed?'Timed screening':'Reviewer mode'}</h1>
    <p>{timed?'Screen the same randomized patient–trial set twice. The stopwatch runs from the first record to your last decision in each pass.':'Compare the original registry text with the synthetic chart and record your independent judgement.'}</p></div></div>
    <section className="card stack-tight"><label>Reviewer name <input value={reviewer} onChange={e=>setReviewer(e.target.value)} autoComplete="off"/></label>
    {timed?!session&&<><p>Selected chart {patient}. The order of the two passes is randomized.</p><Button disabled={busy||!reviewer.trim()} onClick={()=>void act(start)}>Start paired session</Button></>:<label>Review sheet <select aria-label="Review sheet" value={kind} onChange={e=>{setKind(e.target.value as Kind);setIndex(0)}}><option value="labels">Blinded trial pairs</option><option value="criteria">Criterion interpretation</option><option value="references">Reference relevance</option></select></label>}</section>
    {message&&<p role="status">{message}</p>}
    {!timed&&item&&<><div className="row wrap"><Button disabled={!index||busy} onClick={()=>setIndex(index-1)}>Previous item</Button><span>Item {index+1} of {item.total}</span><Button disabled={index+1===item.total||busy} onClick={()=>setIndex(index+1)}>Next item</Button></div>
      <Sources item={item}/><section className="card stack-tight"><h2>{kind==='labels'?'Independent decision':kind==='criteria'?'Does the interpretation follow the source?':'Does the cited chart excerpt support this check?'}</h2>
      {item.source_id&&<p title={item.source_id}>{criterionName(item.source_id)} · {item.source_quote}</p>}{item.interpretation&&<p>{item.interpretation}</p>}{item.excerpt&&<blockquote>{item.excerpt}</blockquote>}
      <label>Assessment <select aria-label="Assessment" value={value} onChange={e=>setValue(e.target.value)}><option value="">Choose an assessment</option>{(kind==='labels'?options:[['yes','Yes'],['no','No']]).map(([v,t])=><option value={v} key={v}>{t}</option>)}</select></label>
      <label>Reason <textarea aria-label="Reason" value={reason} onChange={e=>setReason(e.target.value)} /></label><label>Error category (optional) <select value={category} onChange={e=>setCategory(e.target.value)}><option value="">Unassigned</option>{['scope','missing fact','rule error','retrieval miss'].map(v=><option key={v}>{v}</option>)}</select></label>
      <Button disabled={busy||!reviewer.trim()||!reason.trim()||!value} onClick={()=>void act(save)}>Save observation</Button></section></>}
    {timed&&session&&(session.case?<><section className="card stack-tight"><h2>{session.mode==='manual'?'Manual pass':'Assisted pass'}</h2><p>Study {session.index+1} of {session.total} · <span role="timer">{Math.max(0,Math.floor(now/1000-session.started))} s</span></p>
      {session.case.assistance&&<><strong>{session.case.assistance.summary.text}</strong><details><summary>See assisted screening checks</summary>{session.case.assistance.criteria.map(c=><p key={c.id}>{criterionName(c.id)} · {c.status} · {c.quote} {c.evidence.map(e=>e.quote).join(' ')}</p>)}</details></>}</section>
      <Sources item={session.case}/><div className="row wrap">{options.map(([v,t])=><Button key={v} disabled={busy} onClick={()=>void act(()=>finish(v!))}>{t}</Button>)}</div></>:<section className="card"><h2>Paired session saved</h2><p>Manual {session.times.manual?.toFixed(1)} s · Assisted {session.times.assisted?.toFixed(1)} s · {session.total} identical trials per pass.</p><Button onClick={()=>setSession(undefined)}>New session</Button></section>)}
  </div>
}
