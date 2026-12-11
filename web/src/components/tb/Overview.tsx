import { useEffect,useState } from 'react';
import { ArrowRight } from 'lucide-react';
import { Button } from '../ui/primitives';

const stages=[['Registry','Rule'],['Rule interpretation','Rule / optional AI'],['Evidence retrieval','Rule / optional AI'],['Quote verifier','Rule'],['Shortlist','Rule'],['Lookup planner','Rule'],['Coordinator review','Human']];
export function Overview({start}:{start:()=>void}) {
  const [scores,setScores]=useState<Record<string,{value:number|null;n:number;unit:string}>>({});
  const [error,setError]=useState('');
  useEffect(()=>{fetch('/api/overview').then(r=>{if(!r.ok)throw Error();return r.json()}).then(x=>setScores(x.scores)).catch(()=>setError('The fixture report could not load.'))},[]);
  return <div className="stack overview"><section className="hero"><div className="hero-copy"><span className="eyebrow">TrialBridge · Coordinator workspace</span><h1>Find the next trial worth reviewing.</h1><p>Coordinators spend hours comparing eligibility criteria with scattered chart notes. TrialBridge shows the evidence behind each match and which record to check next.</p></div><Button tone="primary" onClick={start}>Start guided demo <ArrowRight size={16}/></Button></section>
    <section className="card stack"><h2>From registry to review</h2><ol className="pipeline-flow">{stages.map(([name,role],i)=><li key={name} style={{animationDelay:i*85+'ms'}}><span>{name}</span><small>{role}</small></li>)}</ol></section>
    <section className="stack"><h2>Measured impact</h2>{error&&<p role="alert">{error}</p>}<div className="grid-kpis">{Object.entries(scores).map(([k,v])=><div className="card stack-tight" key={k}><h3>{k}</h3><strong>{v.value===null?'Awaiting measurement':v.value+' '+v.unit}</strong><span className="small muted">n = {v.n}</span></div>)}</div></section></div>
}
