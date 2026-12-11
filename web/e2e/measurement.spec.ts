import { expect, test } from '@playwright/test';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { resolve } from 'node:path';

test('blinded observations and both timed passes use isolated reviewer sheets',async({page},info)=>{
  test.skip(info.project.name!=='light-1366');
  test.setTimeout(120000);
  const root=resolve('..');
  const bootstrap=[
    'import tempfile,shutil,socket,uvicorn',
    'from pathlib import Path',
    'from src.web.api import app,measurement',
    'tmp=tempfile.TemporaryDirectory()',
    'directory=Path(tmp.name)',
    'shutil.copytree(measurement.GOLD,directory/"gold")',
    'measurement.GOLD=directory/"gold"',
    'measurement.SESSIONS=directory/"sessions"',
    'sock=socket.socket();sock.bind(("127.0.0.1",0));sock.listen()',
    'print(sock.getsockname()[1],flush=True)',
    'uvicorn.Server(uvicorn.Config(app,log_level="error")).run(sockets=[sock])',
  ].join('\n');
  const child=spawn(resolve(root,process.platform==='win32'?'.venv/Scripts/python.exe':'.venv/bin/python'),['-B','-c',bootstrap],{cwd:root,windowsHide:true});
  try {
    const [port]=await once(child.stdout,'data');
    const base='http://127.0.0.1:'+String(port).trim();
    await page.route('**/api/measurement/**',async route=>{
      await route.fulfill({response:await route.fetch({url:base+new URL(route.request().url()).pathname+new URL(route.request().url()).search})});
    });
    await page.goto('/?view=reviewer');
    await page.getByLabel('Reviewer name').fill('Isolated browser reviewer');
    for(const [sheet,answer] of [['labels','UNKNOWN'],['criteria','yes'],['references','yes']]){
      await page.getByLabel('Review sheet').selectOption(sheet!);
      await page.getByLabel('Assessment',{exact:true}).selectOption(answer!);
      await page.getByLabel('Reason',{exact:true}).fill('Browser workflow in a temporary directory');
      await page.getByRole('button',{name:'Save observation'}).click();
      await expect(page.getByText('Item 2 of',{exact:false})).toBeVisible();
    }
    await page.getByRole('button',{name:'Timed session',exact:true}).click();
    await page.getByLabel('Reviewer name').fill('Isolated browser reviewer');
    await page.getByRole('button',{name:'Start paired session'}).click();
    for(let n=0;n<16;n++){
      await expect(page.getByText('Study '+(n%8+1)+' of 8',{exact:false})).toBeVisible();
      await page.getByRole('button',{name:'Needs info',exact:true}).click();
    }
    await expect(page.getByRole('heading',{name:'Paired session saved'})).toBeVisible();
  } finally {child.kill();}
});
