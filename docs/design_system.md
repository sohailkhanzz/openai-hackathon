# TrialBridge design system

## Clinical Precision

TrialBridge is a coordinator workspace. Calm hierarchy leaves room to read the actual criterion. Exact typography aligns NCT identifiers, units and dates so reviewers can recognize what changed. Evidential design gives the registry quotation and supporting synthetic chart excerpt equal space. Violet identifies action and focus, while teal identifies verified source text. A trial screen-out uses neutral styling, and each criterion status has an icon and label.

## Foundations

| Area | Decision | Why it helps |
| --- | --- | --- |
| Color | OKLCH variables in `web/src/design/tokens.css`. Independent dark palette and semantic status triplets. Accent is reserved for selected elements and primary actions. | Keeps decision states legible in both themes with redundant visual cues. |
| Type | Self-hosted Geist Sans and Geist Mono. Tabular figures, balanced headings, constrained prose widths. | Makes patient values and source IDs easier to compare and removes a font CDN dependency. |
| Layout | Four pixel scale, 1360 pixel content limit, small sticky navigation and a responsive chart panel. | Keeps evidence and review actions in a stable location as the workspace changes. |
| Depth | Thin borders, modest light-mode elevation, and dark-mode surface separation. | Makes evidence adjacent to clinical actions without clutter. |
| Motion | Shared Framer Motion durations and easing, with reduced motion respected in rings, list entrances and the connector. | Indicates which evidence selection changed. Capture mode uses reduced motion. |
| Brand | Original bridge glyph, one accent and text-only team attribution. | Gives the product a recognizable mark without implying use of partner logos. |

## Component evidence

| Component | Behavior | Evidence |
| --- | --- | --- |
| Trial card, match ring, and eligibility ribbon | The ring encodes criteria met out of captured criteria. Status and exact counts are visible, and each segment follows the criterion order. | [Shortlist](screenshots/light-1366-patient-shortlist.png) |
| Evidence quote, connector and criterion table | Registry excerpt is verified by code. The selected row shows its chart excerpt or its unresolved state. Column order can be sorted. | [Detail](screenshots/light-1366-trial-detail.png) · [Table](screenshots/dark-1920-criterion-table.png) |
| Worklist and replay | A ranked missing-field worklist and a bounded synthetic check replay show why the next lookup matters. | [Planner](screenshots/light-1366-missing-information.png) |
| KPI tiles and charts | Measured data keeps its denominator. No calibrated scores or manual baseline appears until captured independently. | [KPI dashboard](screenshots/dark-1920-kpi-dashboard.png) |
| Review timeline | Time-stamped coordinator actions are separate from machine assessments. The visual test's example is labelled synthetic. | [Review timeline](screenshots/light-1366-review-timeline.png) |
| Design route | Development-only specimen sheet, theme switch, outlined review states and typography. | [Direct capture](screenshots/dark-1920-style-guide.png) |
| Print and export | A4 report with 18 mm margins. Browser print isolates the report and preserves source text, statuses and snapshot date. | [Rendered page](screenshots/light-1366-exported-report.png) |

## Accessibility and QA

Native form labels, navigation landmarks, sticky keyboard-focusable tables, visible focus rings, and reduced motion support are built in. The app supports a keyboard command palette (Ctrl or Command K), presentation mode (P), and light or dark theme. The product uses labeled status icons throughout. The typography and glyph assets are served locally.

Run `npm run shots` from `web/` to refresh visual baselines in both themes at 1366 × 768 and 1920 × 1080. Playwright waits for fonts and the network, uses reduced motion and a fixed browser clock, and runs axe against each screen. The visual threshold is 1% changed pixels. Browser print produces the report and PyMuPDF renders its first page for review. The real coordinator workflow test saves a clearly synthetic review to the local audit store.

The report and dashboard keep retrieved quotes, prescreening decisions and coordinator actions distinct. The prototype still requires independent human labels and paired timings before reporting clinical performance.

## Five changes after the first screenshot review

1. The match ring picked up a generic utility outline. An explicit component class now owns its shape, color and spacing.
2. Overline labels picked up an unintended text rule above the label. The dedicated eyebrow class keeps the small type and removes that extra line.
3. Zero percent on a wholly unassessed trial was easy to read as a failed match. The ring now shows a dash until there is an assessed result.
4. The full registry title crowded the detail ring, and the connector drew even when chart evidence was missing. A fixed ring column keeps the title readable, and the connector appears with a real chart excerpt. The primary demo study now shows code-verified demographic and ECOG checks.
5. The long initial trial stack delayed navigation to the planner. The workspace opens with four cards and offers the full set on demand. The A4 report now labels its three-trial summary scope.
