import {expect,test} from '@playwright/test';

test('screen from an empty journey, inspect evidence and save a coordinator review',async({page},info)=>{
  test.skip(info.project.name!=='light-1366');
  await page.goto('/?view=workspace');
  await expect(page.getByRole('button',{name:'Open evidence'})).toHaveCount(0);
  await page.getByRole('button',{name:'Read chart for P-001'}).click();
  await expect(page.getByRole('region',{name:'Chart information to verify'})).toBeVisible();
  await page.getByLabel('Rules only').check();
  await page.getByRole('combobox',{name:'Trial source',exact:true}).selectOption('frozen');
  await page.getByRole('button',{name:'Screen the saved registry capture'}).click();
  await page.getByRole('button',{name:'View shortlist',exact:true}).click();
  await expect(page.getByText('8 screened',{exact:true})).toBeVisible();
  await expect(page.getByRole('region',{name:'Screening provenance'})).toContainText('NEW RUN COMPLETE');
  await page.locator('.trial-card').filter({hasText:'NCT07455188'}).getByRole('button',{name:'Open evidence'}).click();
  await expect(page.getByText('Verified in source',{exact:true}).first()).toBeVisible();
  await expect(page.getByRole('heading',{name:'Suppressed evidence'})).toBeVisible();
  await page.getByLabel('Review note').fill('Synthetic browser QA observation.');
  await page.getByRole('button',{name:'Save comment',exact:true}).click();
  await expect(page.getByText('Coordinator review saved',{exact:true})).toBeVisible();
  await page.getByRole('button',{name:'Review log',exact:true}).click();
  await expect(page.getByText('Synthetic browser QA observation.',{exact:true}).first()).toBeVisible();
  await page.keyboard.press('Control+k');await expect(page.getByRole('dialog')).toBeVisible();
  await page.keyboard.press('Escape');await expect(page.getByRole('dialog')).toHaveCount(0);
});

test('six-step guided journey, recorded event replay and active planner path at phone width',async({page},info)=>{
  test.skip(info.project.name!=='light-1366');
  await page.setViewportSize({width:390,height:844});await page.goto('/');
  await page.getByRole('button',{name:'Start a new live screening'}).click();
  await page.getByRole('button',{name:'Next step'}).click();
  await expect(page.locator('#patient-timeline')).toBeVisible();
  await page.getByRole('combobox',{name:'Trial source',exact:true}).selectOption('frozen');
  await page.getByRole('button',{name:'Next step'}).click();
  await expect(page.locator('#screening-events')).toBeVisible();
  await page.getByRole('button',{name:'View shortlist',exact:true}).waitFor();
  await page.getByRole('button',{name:'Next step'}).click();
  await expect(page.locator('#trial-shortlist')).toBeVisible();
  await page.getByRole('button',{name:'Open recorded replay'}).click();
  await expect(page.getByText(/^Replay of run /).first()).toBeVisible();
  await expect(page.getByRole('region',{name:'Screening provenance'})).toContainText('RECORDED REPLAY');
  await page.getByRole('button',{name:'Next event',exact:true}).click();
  await expect(page.getByRole('heading',{name:'Started screening P-001 against 8 studies.'})).toBeVisible();
  await page.getByRole('button',{name:'View shortlist',exact:true}).click();
  await page.getByRole('button',{name:'Next step'}).click();
  await expect(page.locator('#planner-conflict')).toBeVisible();
  await page.getByRole('button',{name:'Medication administration record',exact:true}).click();
  await page.getByRole('button',{name:'Confirm this source'}).click();
  await expect(page.locator('.tree-scroll g.tree-active rect')).toHaveCount(2);
  await page.getByRole('button',{name:'Reset replay'}).click();
  await expect(page.locator('.tree-scroll g.tree-active rect')).toHaveCount(1);
  await page.getByRole('button',{name:'Next step'}).click();
  await expect(page.getByLabel('Review note')).toBeVisible();
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1)).toBeTruthy();
  await page.getByRole('button',{name:'Finish tour'}).click();
  await expect(page.getByRole('complementary',{name:'Guided tour'})).toHaveCount(0);
});

test('failed live retrieval offers recovery and starts a fresh screening request',async({page},info)=>{
  test.skip(info.project.name!=='light-1366');
  const failedId='22222222-2222-2222-2222-222222222222';
  let attempts=0;
  await page.route('**/api/screen',async route=>{
    if(++attempts===1)await route.fulfill({status:202,json:{job_id:failedId}});
    else await route.fallback();
  });
  await page.route('**/api/screen/'+failedId,route=>route.fulfill({json:{
    state:'error',step:'Retrieve',current:0,total:0,events:[],trials:[],worklist:[],
    error:'ClinicalTrials.gov could not load live trials (HTTP 400). Return to the chart to retry or choose Frozen snapshot.'
  }}));
  await page.goto('/?view=workspace');
  await page.getByRole('button',{name:'Read chart for P-005'}).click();
  await page.getByRole('combobox',{name:'Trial source',exact:true}).selectOption('live');
  await page.getByRole('button',{name:'Fetch live trials and start new screening'}).click();
  await expect(page.getByRole('alert')).toContainText('HTTP 400');
  await expect(page.getByRole('heading',{name:'Screening stopped before completion.'})).toBeVisible();
  await expect(page.getByRole('button',{name:'Pause and explain'})).toBeDisabled();
  await page.screenshot({path:info.outputPath('registry-error.png'),fullPage:true});
  await expect(page.getByRole('button',{name:'Retry screening',exact:true})).toBeVisible();
  await page.getByRole('button',{name:'Back to chart',exact:true}).click();
  await page.getByRole('combobox',{name:'Trial source',exact:true}).selectOption('frozen');
  await page.getByRole('button',{name:'Screen the saved registry capture',exact:true}).click();
  await page.getByRole('button',{name:'View shortlist',exact:true}).click();
  await expect(page.getByText('8 screened',{exact:true})).toBeVisible();
  expect(attempts).toBe(2);
});

test('patient catalogue exposes multiple conditions and scenario filters',async({page},info)=>{
  test.skip(info.project.name!=='light-1366');
  await page.goto('/?view=workspace');
  await expect(page.getByText('32 synthetic patients across 9 conditions.',{exact:false})).toBeVisible();
  await expect(page.locator('.patient-choice-card')).toHaveCount(9);
  await page.getByRole('combobox',{name:'Condition',exact:true}).selectOption('heart failure');
  await expect(page.locator('.patient-choice-card')).toHaveCount(2);
  await page.getByRole('button',{name:'Read chart for P-029'}).click();
  await expect(page.locator('#patient-timeline')).toContainText('LVEF 35%.');
  await expect(page.getByRole('combobox',{name:'Trial source',exact:true})).toHaveValue('live');
});
