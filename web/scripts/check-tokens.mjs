import { readdir, readFile } from 'node:fs/promises';
import { join } from 'node:path';

async function inspect(directory) {
  const issues = [];
  for (const entry of await readdir(directory, { withFileTypes: true })) {
    const path = join(directory, entry.name);
    if (entry.isDirectory()) {
      if (entry.name !== 'api') issues.push(...await inspect(path));
    } else if (/\.(?:css|tsx?|svg)$/.test(path) && entry.name !== 'tokens.css') {
      const source = await readFile(path, 'utf8');
      if (/#(?:[0-9a-f]{8}|[0-9a-f]{6}|[0-9a-f]{4}|[0-9a-f]{3})\b/i.test(source)) issues.push(path);
    }
  }
  return issues;
}

const issues = await inspect('src');
if (issues.length) {
  console.error('Raw CSS hex colors found:', issues.join(', '));
  process.exitCode = 1;
}
