import { expect, type Page, test } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { execFileSync } from 'node:child_process';
import { mkdir, readFile } from 'node:fs/promises';
import { resolve } from 'node:path';

const created = '2026-12-11T12:30:00+00:00';
test.beforeEach(async ({ page }, info) => {
  await page.clock.setFixedTime(new Date(created));
  // Normalize only transient run metadata in screenshot fixtures.
  await page.route('**/api/screen/*',async route=>{
    const response=await route.fetch();
    const data=await response.json();
    if(data.run_id)data.run_id='11111111-1111-1111-1111-111111111111';
    if(data.created_at)data.created_at=created;
    await route.fulfill({response,json:data});
  });
  await page.addInitScript(theme => {
    localStorage.setItem('tb-theme',theme);
    localStorage.setItem('tb-density','comfortable');
  }, info.project.name.split('-')[0] ?? 'light');
});
async function ready(page:Page) {
  await page.waitForLoadState('networkidle');
  await page.evaluate(async()=>{ await document.fonts.ready; });
  expect(await page.evaluate(()=>document.documentElement.scrollWidth <= window.innerWidth + 1)).toBe(true);
}
async function accessible(page:Page) {
  const result = await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21aa','wcag22aa']).analyze();
  expect(result.violations.filter(v=>v.impact==='serious'||v.impact==='critical')).toEqual([]);
}
async function shot(page:Page,name:string) {
  await ready(page);
  await accessible(page);
  await expect(page).toHaveScreenshot(name,{ fullPage:true });
}

async function shortlist(page:Page) {
  await page.goto('/?view=workspace');
  await page.getByRole('button',{name:'Read chart for P-001'}).click();
  await page.getByRole('combobox',{name:'Trial source',exact:true}).selectOption('frozen');
  await page.getByRole('button',{name:'Screen the saved registry capture'}).click();
  await page.getByRole('button',{name:'View shortlist',exact:true}).click();
  await expect(page.getByText('8 screened',{exact:true})).toBeVisible();
}
async function evidence(page:Page) {
  await shortlist(page);
  const card=page.locator('.trial-card').filter({hasText:'NCT07455188'});
  await card.getByRole('button',{name:'Open evidence'}).click();
}
test('patient shortlist', async ({page}) => {
  await shortlist(page);
  await expect(page.getByRole('heading',{name:'Trial shortlist'})).toBeVisible();
  await shot(page,'patient-shortlist.png');
});
test('trial detail with source evidence', async ({page}) => {
  await evidence(page);
  await expect(page.getByRole('region',{name:'Selected criterion evidence'})).toBeVisible();
  await shot(page,'trial-detail.png');
});
test('criterion table and source selection', async ({page}) => {
  await evidence(page);
  const table=page.getByRole('region',{name:'Scrollable criteria'});
  await expect(table).toBeVisible();
  await table.getByRole('button',{name:'Status',exact:true}).click();
  await ready(page); await accessible(page);
  await expect(page.getByRole('region',{name:'Criterion table'})).toHaveScreenshot('criterion-table.png');
});
test('screening performance charts', async ({page}) => {
  await page.goto('/?view=metrics'); await expect(page.getByRole('heading',{name:'Screening performance'})).toBeVisible();
  await expect(page.getByRole('heading',{name:'Where it went wrong'})).toBeVisible();
  await shot(page,'kpi-dashboard.png');
});
test('missing information planner', async ({page}) => {
  await page.goto('/?view=planner'); await expect(page.getByText('Next chart lookup',{exact:true})).toBeVisible();
  await shot(page,'missing-information.png');
});
test('coordinator review timeline', async ({page}) => {
  await page.route('**/api/reviews?*',route=>route.fulfill({json:[{
    id:'synthetic-audit-example',patient_id:'P-001',trial_id:'NCT06377852',action:'flag for clinician',
    comment:'Synthetic review example: verify the treatment setting before clearing the open criterion.',
    created_at:created,
  }]}));
  await page.goto('/?view=audit'); await expect(page.getByText('Coordinator decision',{exact:true})).toBeVisible();
  await shot(page,'review-timeline.png');
});
test('development design guide', async ({page}) => {
  await page.goto('/design'); await expect(page.getByRole('heading',{name:'Clinical Precision'})).toBeVisible();
  await shot(page,'style-guide.png');
});
test('exported PDF first page', async ({page},info) => {
  await shortlist(page);
  await ready(page);
  const root=resolve('..');
  const temporary=info.outputPath('patient-report.pdf');
  await mkdir(resolve(temporary,'..'),{recursive:true});
  await page.emulateMedia({media:'print'});
  await page.pdf({path:temporary,preferCSSPageSize:true,printBackground:true});
  const preview=info.outputPath('report-raster.png');
  const python=resolve(root,process.platform==='win32'?'.venv/Scripts/python.exe':'.venv/bin/python');
  execFileSync(python,[resolve(root,'scripts/render_pdf_preview.py'),temporary,preview]);
  if (info.project.name==='light-1366') {
    const exportPath=resolve(root,'output/pdf');
    await mkdir(exportPath,{recursive:true});
    const {copyFile}=await import('node:fs/promises');
    await copyFile(temporary,resolve(exportPath,'patient-prescreen.pdf'));
  }
  await expect(await readFile(preview)).toMatchSnapshot('exported-report.png',{maxDiffPixelRatio:.01});
});


test('overview and guided demo entry',async({page})=>{
  await page.goto('/');await expect(page.getByRole('button',{name:'Start a new live screening'})).toBeVisible();await shot(page,'overview.png');
});
test('reviewer workspace',async({page})=>{
  await page.goto('/?view=reviewer');await expect(page.getByLabel('Assessment',{exact:true})).toBeVisible();await shot(page,'reviewer.png');
});

test('choose a patient before screening',async({page})=>{
  await page.goto('/?view=workspace');await expect(page.getByRole('heading',{name:'Choose a patient'})).toBeVisible();
  await expect(page.getByRole('button',{name:'Open evidence'})).toHaveCount(0);await shot(page,'patient-choice.png');
});
test('patient document timeline',async({page})=>{
  await page.goto('/?view=workspace');await page.getByRole('button',{name:'Read chart for P-001'}).click();
  await expect(page.getByRole('heading',{name:'Read the chart'})).toBeVisible();await shot(page,'patient-chart.png');
});
