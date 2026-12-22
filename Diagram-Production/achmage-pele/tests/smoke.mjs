import fs from 'node:fs';
import {createNodeRenderer} from '../runtime/node.mjs';
import {catalog} from '../runtime/catalog.mjs';
const engine=await createNodeRenderer();
const results=catalog.map(c=>{const r=engine.render({kind:'mermaid',source:c.source,title:c.name},{idPrefix:c.id+'-'});return {id:c.id,ok:r.ok,width:r.width,height:r.height,diagnostics:r.diagnostics};});
const out=process.argv[2];if(out)fs.writeFileSync(out,JSON.stringify({fonts:engine.fonts,results},null,2));
console.log(JSON.stringify({passed:results.filter(x=>x.ok).length,total:results.length,failures:results.filter(x=>!x.ok)},null,2));
if(results.some(x=>!x.ok))process.exitCode=1;
