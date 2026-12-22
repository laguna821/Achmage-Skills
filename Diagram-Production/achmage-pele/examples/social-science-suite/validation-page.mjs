import fs from'node:fs/promises';import path from'node:path';
export async function writeValidation(root,out){
 const reports=[];for(const name of ['statistical-verification.json','product-verification.json','reproduction.json']){
  try{const data=JSON.parse(await fs.readFile(path.join(root,name),'utf8'));await fs.writeFile(path.join(out,name),JSON.stringify(data,null,2));reports.push('<li><a href="'+name+'">'+name+'</a> · generated evidence</li>');}catch(e){if(e.code!=='ENOENT')throw e;reports.push('<li>'+name+' · not generated in this run</li>');}
 }
 await fs.writeFile(path.join(out,'validation.html'),'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Verification scope</title><body><main><h1>Verification scope</h1><p>This staged reproduction separates semantic/data checks from current browser, physical-device and statistical-reference verification.</p><ul>'+reports.join('')+'</ul><p>No new browser or physical-device pass is implied. Presentation HTML requires the upper pinned renderer; deck.json is author input.</p><a href="index.html">Back to benchmark</a></main></body></html>');
}
