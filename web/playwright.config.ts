import { defineConfig, devices } from '@playwright/test';

const desktop = devices['Desktop Chrome'];
const projects = ['light','dark'].flatMap(theme =>
  [[1366,768],[1920,1080]].map(([width,height])=>({
    name: `${theme}-${width}`,
    use: { ...desktop, viewport:{width,height}, deviceScaleFactor:2,
      reducedMotion:'reduce' as const, colorScheme:theme as 'light'|'dark',
      channel: process.platform==='win32'?'msedge':undefined },
  })),
);
export default defineConfig({
  testDir:'./e2e',
  snapshotPathTemplate:'../docs/screenshots/{projectName}-{arg}{ext}',
  timeout:45000,
  expect:{ timeout:12000, toHaveScreenshot:{ maxDiffPixelRatio:.01, animations:'disabled', scale:'device' } },
  fullyParallel:true,
  workers:2,
  projects,
  use:{ baseURL:'http://127.0.0.1:5173', trace:'retain-on-failure' },
  webServer:[
    { command: process.platform==='win32' ? '.\\.venv\\Scripts\\python.exe -m uvicorn src.web.api:app --host 127.0.0.1 --port 8000'
      : './.venv/bin/python -m uvicorn src.web.api:app --host 127.0.0.1 --port 8000',
      cwd:'..',url:'http://127.0.0.1:8000/api/workspace',reuseExistingServer:true,timeout:60000 },
    { command:'npm run dev -- --strictPort --port 5173',url:'http://127.0.0.1:5173',reuseExistingServer:true,timeout:60000 },
  ],
});
