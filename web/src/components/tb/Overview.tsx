import {useEffect,useState} from 'react';
import {Button,Hint} from '../ui/primitives';
type Example={trial_id:string;registry_quote:string;chart_quote:string;verified:boolean;result:string};
const measurements=[
  {name:'Verified source lines',value:'10 → 94',scope:'Across the original 10 synthetic patients. Both rule coverage and chart content were expanded. This measures source-line coverage.'},
  {name:'Evidence found in top three',value:'32 / 36',scope:'Current keyword retrieval on 36 authored queries using expanded charts. The earlier smaller corpus had 32/36 hits. Each hit places the expected document in the top three.'},
  {name:'Checks settled by the planner',value:'16 vs 8',scope:'Adaptive and fixed-order lookup strategies on 8 authored scenarios, 2 selected checks per scenario and a 2-lookup budget.'}
];
export function Overview({start}:{start:()=>void}){
  const [example,setExample]=useState<Example>(),[error,setError]=useState(''),[retrieval,setRetrieval]=useState('Awaiting measurement');
  useEffect(()=>{fetch('/api/overview').then(r=>{if(!r.ok)throw Error('The worked example could not load.');return r.json()}).then(r=>{setExample(r.example);setRetrieval(r.retrieval_hits+' / '+r.retrieval_n)}).catch(e=>setError(e.message))},[]);
  return <div className="stack overview"><section className="hero"><div className="hero-copy"><span className="eyebrow">TrialBridge · Synthetic patient demonstration</span><h1>Which trial should we review next?</h1><p>A coordinator reads medical records against a study's requirements. TrialBridge brings the evidence together and shows what still needs checking.</p></div><Button tone="primary" onClick={start}>Start guided demo</Button></section>
    <section className="stack"><h2>One patient, one explained decision</h2><p>A patient chart is their medical folder. A trial requirement is a condition a study sets for participation.</p>
      {error&&<p role="alert">{error}</p>}{example?<div className="worked-example">
        <article className="card stack-tight"><span className="tag">Code · Registry requirement</span><h3>The study requires HER2-positive cancer</h3><blockquote>{example.registry_quote}</blockquote><span className="small mono">{example.trial_id}</span></article>
        <article className="card stack-tight"><span className="tag">Code · Patient evidence</span><h3>The chart records HER2-negative cancer</h3><blockquote>{example.chart_quote}</blockquote><span className="small">Synthetic patient P-001</span></article>
        <article className="card stack-tight"><span className="tag tag-clinical">Code · Quote verifier</span><h3>{example.verified?'Both source quotes verified':'Verification needs review'}</h3><p>The words exist in their sources. This clear mismatch screens the study out.</p><span className="badge badge-fail">Screened out</span></article>
        <article className="card stack-tight"><span className="tag">Human · Coordinator review</span><h3>Review the reason and decide</h3><p>Open the original evidence, ask for clarification or record a review decision.</p><span className="small muted">AI is optional for interpreting more complex requirements.</span></article>
      </div>:!error&&<div className="skeleton skeleton-card"/>}
    </section>
    <section className="card stack"><h2>What we measured so far</h2><div className="measurement-strip">{measurements.map(m=><Hint key={m.name} text={m.scope}><div className="stack-tight" tabIndex={0}><strong className="kpi-value">{m.name==='Evidence found in top three'?retrieval:m.value}</strong><span>{m.name}</span><span className="small muted">{m.name==='Verified source lines'?'10 synthetic patients':m.name==='Checks settled by the planner'?'8 authored scenarios':'36 authored queries'}</span></div></Hint>)}</div><p className="small muted">Clinical accuracy and time saved · independent reviewer study in progress.</p></section>
  </div>
}
