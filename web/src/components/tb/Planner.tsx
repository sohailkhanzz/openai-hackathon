import { useEffect, useState } from 'react';
import { ArrowRight, BookOpen, Check, FileSearch, GitBranch, RotateCcw } from 'lucide-react';
import { motion, useReducedMotion } from 'motion/react';
import { api, type Job, type Replay, unwrap } from '../../api/client';
import { Button } from '../ui/primitives';
import { Badge, EmptyState, EvidenceQuote, documentName, fieldName } from './core';
import { duration, easeOut } from '../../design/motion';

export function PlannerBars({ rows, filter }: { rows: NonNullable<Job['worklist']>; filter?:(field:string)=>void }) {
  const largest = Math.max(1, ...rows.map(row=>row.trials.length));
  const reduced = useReducedMotion();
  if (!rows.length) return <p className="muted small">Screen a synthetic chart to build its evidence worklist.</p>;
  return <div className="stack-tight">{rows.map((row,i) => <div key={row.field} className="planner-bar">
    <div className="row spread wrap"><button className="table-rule" onClick={()=>filter?.(row.field)}>{fieldName(row.field)} →</button>
      <span className="row">{i === 0 && <span className="tag tag-accent">Ask first</span>}<span className="mono">{row.trials.length} affected</span></span></div>
    <div className="bar-track" aria-hidden="true"><motion.div initial={{ width: reduced ? `${row.trials.length / largest * 100}%` : 0 }}
      animate={{ width: `${row.trials.length / largest * 100}%` }} transition={{ duration: reduced ? 0 : duration.emphasis, ease: easeOut }} /></div>
    {!!row.only_recorded_gap.length && <p className="small muted"><span className="tag">Last blocker · {row.only_recorded_gap.length} trials</span></p>}
  </div>)}</div>;
}

type Tree = Replay['tree'];
const lookupNames:Record<string,string>={setting:'Treatment setting',recency:'Course end date',progression:'Progression assessment'};
function DecisionTree({tree,observed}:{tree:Tree;observed:Record<string,string>}) {
  const lines:React.ReactNode[]=[];
  let leaves=0;
  function draw(node:Tree,depth:number,path:string,active:boolean):number {
    const children=Object.entries(node.branches);
    const x=12+depth*254;
    const positions=children.map(([answer,child])=>({answer,y:draw(child,depth+1,path+'/'+answer,active&&observed[node.lookup||'']===answer)}));
    const y=positions.length?positions.reduce((n,c)=>n+c.y,0)/positions.length:40+leaves++*82;
    for(const child of positions) {
      const chosen=active&&observed[node.lookup||'']===child.answer;
      lines.push(<g key={path+child.answer} className={chosen?'tree-active':''}><path d={`M ${x+162} ${y} L ${x+184} ${y} L ${x+184} ${child.y} L ${x+254} ${child.y}`} fill="none" stroke="currentColor"/><text x={x+186} y={child.y-5} fontSize="10">{child.answer.replace('documented absent','absent').replace('older than 12 months','&gt;12 mo').replace('within 12 months','≤12 mo').replace('&gt;','>')}</text></g>);
    }
    lines.push(<g key={path} className={active?'tree-active':''}><rect x={x} y={y-24} width={162} height={49} rx="6"/>{node.lookup?<text x={x+8} y={y+4}>{lookupNames[node.lookup]}</text>:Object.entries(node.settled).map(([id,v],i)=><text key={id} x={x+8} y={y-4+i*17}>{id} · {v==='MET'?'met':'not met'}</text>)}</g>);
    return y;
  }
  draw(tree,0,'root',true);
  return <div className="tree-scroll" tabIndex={0} role="region" aria-label="Scrollable lookup decision tree"><svg role="img" aria-label="Lookup decision tree with two registry outcomes at each leaf" viewBox={`0 0 696 ${leaves*82}`}>{lines}</svg></div>;
}
export function Planner({ rows, showSources,filter }: { rows: NonNullable<Job['worklist']>; showSources?: boolean;filter?:(field:string)=>void }) {
  const [revealed, setRevealed] = useState<string[]>([]);
  const [confirmed, setConfirmed] = useState(false);
  const [data, setData] = useState<Replay>();
  const [problem, setProblem] = useState('');
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    let active = true;
    void api.POST('/api/replay', { body: { revealed, confirmed } }).then(({ data, error }) => {
      if (!active) return;
      setData(unwrap(data, error, 'The chart replay could not load'));
      setProblem('');
    }).catch(error => { if (active) setProblem(String(error.message)); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [revealed, confirmed]);
  function change(next: string[], accept: boolean) {
    setLoading(true);
    setRevealed(next);
    setConfirmed(accept);
  }
  return <div className="stack">
    <section className="hero"><div className="hero-copy">
      <span className="eyebrow">Coordinator worklist</span><h1>Missing information</h1><p>Find the chart evidence most likely to resolve an open check.</p>
    </div></section>
    <section className="card stack-tight"><h2>Evidence to verify</h2><PlannerBars rows={rows} filter={filter} /></section>
    <p>Two notes disagree about whether a past treatment was for early or advanced cancer. That changes the answer for two selected trial checks. Here is the record to check first, and why.</p>
    <section className="stack" aria-busy={loading}>
      <div className="row spread wrap"><div className="stack-tight">
        <span className="eyebrow">Authored scenario demonstration · P-001</span><h2>One chart, two interpretations</h2>
      </div>{revealed.length > 0 && <Button onClick={() => change([],false)}><RotateCcw size={16} strokeWidth={1.5} aria-hidden="true" />Reset replay</Button>}</div>
      {problem && <div className="error-panel" role="alert">{problem}</div>}
      {!data && !problem && <div className="skeleton skeleton-panel" />}
      {data && !data.available && <EmptyState title="Replay sources unavailable" body="Use the bundled frozen registry snapshot." />}
      {data?.available && <>
        <section id="planner-conflict" className="card stack-tight"><h3>Two notes disagree → It changes two trial checks → Check this record first</h3><p>Abemaciclib + letrozole course · {data.explanation}</p><DecisionTree tree={data.tree} observed={data.observed}/></section>
        <div className="grid-halves">
          {data.conflict.map(item => <article className="card conflict-card stack-tight" key={item.doc_id}><span className="row mono"><GitBranch size={16} strokeWidth={1.5} aria-hidden="true" /><span title={item.doc_id}>{documentName(item.doc_id)} · {item.date}</span></span><p>{item.quote}</p></article>)}
        </div>
        <section className="card lookup-card stack-tight">
          <div className="row spread wrap"><h3>Next chart lookup</h3><span className="tag tag-accent">{2-revealed.length} lookups remaining</span></div>
          <p className="row"><FileSearch size={20} strokeWidth={1.5} aria-hidden="true" />{data.next_lookup ?? 'Review the checks resolved in this replay'}</p>
          <div className="row wrap">
            {data.documents.filter(item=>item.text===null).map(item=><Button disabled={revealed.length>=2||loading}
              key={item.id} onClick={()=>change([...revealed,item.id],confirmed)}><BookOpen size={16} strokeWidth={1.5} aria-hidden="true" />{item.name}</Button>)}
          </div>
          {data.documents.filter(item=>item.text!==null).map(item=><div key={item.id} className="replay-doc stack-tight">
            <strong>{item.name}</strong><p>{item.text}</p>
            {item.id==='RX-LOG'&&!confirmed&&<Button tone="primary" onClick={()=>change(revealed,true)}><Check size={16} strokeWidth={1.5} aria-hidden="true" />Confirm this source</Button>}
          </div>)}
          {Object.entries(data.settled).map(([id,value])=><div className="row spread" key={id}><span className="mono">{id}</span><Badge value={value} /></div>)}
        </section>
        <div className="grid-halves">
          {data.branches.map(branch=><article className="card stack-tight" key={branch.setting}>
            <h3>If documented as {branch.setting}</h3>
            {Object.entries(branch.checks).map(([id,outcome])=><div className="row spread wrap" key={id}>
              <code>{id}</code>{outcome.length===1 ? <Badge value={outcome[0]??'UNKNOWN'} /> : <span className="tag tag-unknown">{branch.next_lookup}</span>}
            </div>)}
            {branch.next_lookup&&<p className="row small muted"><ArrowRight size={14} strokeWidth={1.5} aria-hidden="true" />{branch.next_lookup}</p>}
          </article>)}
        </div>
        <details className="card" open={showSources}><summary>View the exact registry criteria</summary>
          <div className="stack">{data.sources.map(source=>source.quotes.map(quote=><EvidenceQuote key={source.id+quote} id={source.id} quote={quote} />))}</div>
        </details>
        <p className="small muted">These projections apply to the cited checks. Full trial review remains with the coordinator.</p>
      </>}
    </section>
  </div>;
}
