// Historical name retained as a read-only unit guard. Never rewrite package sources.
import fs from 'node:fs/promises';import {fileURLToPath}from'node:url';import path from'node:path';
const root=path.dirname(fileURLToPath(import.meta.url));
for(const f of ['analyse.py','figures.mjs','ui-data.mjs','output/analyses.json']){
 const s=await fs.readFile(path.join(root,f),'utf8');
 if(/days\/week|Days\/week|이용일수/.test(s))throw Error(f+': stale TVnews unit; correct the author input explicitly');
}
console.log('Unit guard passed; no source/result files modified.');
