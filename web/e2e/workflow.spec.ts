import { expect,test } from '@playwright/test';

test('screen, inspect evidence, save a review and replan a lookup',async({page},info)=>{
  test.skip(info.project.name!=='light-1366','One workflow run avoids duplicating the saved test review');
  await page.goto('/?view=workspace');
  await page.getByLabel('Rules only').check();
  await page.evaluate(() => {
    const pageState = window as Window & { screeningShift?: number };
    pageState.screeningShift = 0;
    new PerformanceObserver(list => {
      for (const entry of list.getEntries()) {
        const shift = entry as PerformanceEntry & { value: number; hadRecentInput: boolean };
        if (!shift.hadRecentInput) pageState.screeningShift = (pageState.screeningShift ?? 0) + shift.value;
      }
    }).observe({type:'layout-shift'});
  });
  await page.getByRole('button',{name:'Screen patient',exact:true}).click();
  await expect(page.getByText('8 screened',{exact:true})).toBeVisible();
  expect(await page.evaluate(()=>(window as Window & { screeningShift?: number }).screeningShift ?? 0)).toBeLessThan(0.01);
  await page.getByRole('button',{name:'Open evidence',exact:true}).first().click();
  await expect(page.getByText('Verified in source',{exact:true}).first()).toBeVisible();
  await page.getByLabel('Review note').fill('Synthetic browser QA observation.');
  await page.getByRole('button',{name:'Save comment',exact:true}).click();
  await expect(page.getByText('Coordinator review saved',{exact:true})).toBeVisible();
  await page.getByRole('button',{name:'Review log',exact:true}).click();
  await expect(page.getByText('Synthetic browser QA observation.',{exact:true}).first()).toBeVisible();
  await page.getByRole('button',{name:'Lookup planner',exact:true}).click();
  await page.getByRole('button',{name:'Medication administration record',exact:true}).click();
  await page.getByRole('button',{name:'Confirm this source',exact:true}).click();
  await expect(page.getByText('Find the progression assessment for this course',{exact:true}).first()).toBeVisible();
  await page.keyboard.press('Control+k');
  await expect(page.getByRole('dialog')).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(page.getByRole('dialog')).toHaveCount(0);
});


test('guided tour and active planner path at phone width', async({page},info)=>{
  test.skip(info.project.name!=='light-1366');
  await page.setViewportSize({width:390,height:844});await page.goto('/');
  await page.getByRole('button',{name:'Start guided demo'}).click();
  for(const id of ['decision-path','source-pair','suppression','planner-conflict']){
    await page.getByRole('button',{name:'Next step'}).click();await expect(page.locator('#'+id)).toBeVisible();
    expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1)).toBeTruthy();
  }
  await page.getByRole('button',{name:'Medication administration record',exact:true}).click();
  await page.getByRole('button',{name:'Confirm this source'}).click();
  await expect(page.locator('.tree-scroll g.tree-active rect')).toHaveCount(2);
  await page.getByRole('button',{name:'Reset replay'}).click();
  await expect(page.locator('.tree-scroll g.tree-active rect')).toHaveCount(1);
  await page.getByRole('button',{name:'Next step'}).click();await expect(page.getByLabel('Review note')).toBeVisible();
  await page.getByRole('button',{name:'Next step'}).click();await expect(page.getByRole('heading',{name:'Screening performance'})).toBeVisible();
  await page.getByRole('button',{name:'Finish tour'}).click();await expect(page.getByRole('complementary',{name:'Guided tour'})).toHaveCount(0);
});
