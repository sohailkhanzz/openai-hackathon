import type { Workspace } from '../../api/client';
import { Button } from '../ui/primitives';
import { Badge, BrandMark, EligibilityRibbon, EvidenceQuote, MatchRing, TrustStrip } from './core';

const swatches = ['bg','bg-subtle','surface','border','text','text-muted','accent','clinical','met','fail','unknown'];
export function Design({ workspace }: { workspace: Workspace }) {
  const trial=workspace.trials[0];
  const checks=trial?.criteria ?? [];
  return <section className="stack">
    <div className="hero"><div className="hero-copy"><span className="eyebrow">TrialBridge design system</span>
      <h1>Clinical Precision</h1><p>Source excerpts and clinical status are treated as primary content.</p></div></div>
    <section className="card stack"><h2>Color tokens</h2><div className="swatches">
      {swatches.map(name=><div key={name} className="swatch stack-tight"><span style={{ background: `var(--${name})` }} /><code>--{name}</code></div>)}
    </div></section>
    <div className="grid-halves">
      <section className="card stack"><h2>Typography</h2><span className="spec-display">Patient screening</span>
        <h3>Eligibility criteria</h3><p>Pre-screen for coordinator review.</p><code>NCT06377852 · 67 years</code>
      </section>
      <section className="card stack"><h2>Review controls</h2>
        <div className="row wrap"><Button tone="primary">Screen patient</Button><Button>View evidence</Button><Button tone="ghost">Open chart</Button></div>
        <div className="row wrap"><Button tone="accept">Accept</Button><Button tone="reject">Reject</Button><Button tone="flag">Flag</Button></div>
        <div className="row wrap"><span className="brand-icon"><BrandMark /></span><kbd>Ctrl K</kbd><span className="tag tag-clinical">Synthetic</span></div>
      </section>
    </div>
    <section className="card stack"><h2>Semantic states</h2><div className="row wrap">
      {['MET','NOT_MET','UNKNOWN','CRITERIA_MET_FOR_REVIEW','NEEDS_INFO','CRITERION_NOT_MET','Verified','Removed'].map(value=><Badge key={value} value={value} />)}
    </div><TrustStrip workspace={workspace}/><div className="row"><MatchRing rows={checks} /><MatchRing rows={checks} large /></div>
    <EligibilityRibbon rows={checks} /></section>
    {trial?.criteria[0] && <EvidenceQuote id={trial.id} check={trial.criteria[0]} quote={trial.criteria[0].quote} />}
  </section>;
}
