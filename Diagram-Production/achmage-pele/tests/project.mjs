import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import {buildProject,projectStatus,recoverProject} from '../runtime/project.mjs';
const d=await fs.mkdtemp(path.join(os.tmpdir(),'pele-project-')),specPath=path.join(d,'project.json');
const spec={schemaVersion:1,outputDir:'out',diagrams:[{id:'process',input:'flowchart LR\n A[입력]-->B[검토]'}],outputs:[
 {diagramId:'process',profile:'web',format:'html',path:'web.html'},
 {diagramId:'process',profile:'slide',format:'svg',path:'slides.svg'},
 {diagramId:'process',profile:'report',format:'png',path:'report.png'}]};
const save=()=>fs.writeFile(specPath,JSON.stringify(spec));
await save();const a=await buildProject(specPath);
assert.equal(a.files.length,3);assert.equal((await projectStatus(specPath)).status,'current');
assert.match(await fs.readFile(a.files[1].path,'utf8'),/data:font\/woff2;base64/);
spec.diagrams[0].input='flowchart LR\n A[입력]-->B[검토]-->C[완료]';await save();
assert.equal((await projectStatus(specPath)).status,'stale');
const b=await buildProject(specPath,{mode:'update'});assert.equal(b.previous,a.generation);
assert.notEqual(b.files[0].sha256,a.files[0].sha256);assert.equal((await projectStatus(specPath)).status,'current');
const pointer=await fs.readFile(path.join(d,'out/current.json'),'utf8');
spec.outputs[2].format='unsupported';await save();
await assert.rejects(buildProject(specPath,{mode:'update'}));
assert.equal(await fs.readFile(path.join(d,'out/current.json'),'utf8'),pointer);
spec.outputs[2].format='png';await save();await fs.appendFile(b.files[0].path,'<!-- human -->');
assert.equal((await projectStatus(specPath)).status,'conflict');
await assert.rejects(buildProject(specPath,{mode:'update'}),/사람이/);
assert.equal(await fs.readFile(path.join(d,'out/current.json'),'utf8'),pointer);
const lockPath=path.join(d,'out/.build-lock');
await fs.writeFile(lockPath,JSON.stringify({pid:process.pid}));
await assert.rejects(recoverProject(specPath),/존재/);await fs.unlink(lockPath);
assert.equal((await recoverProject(specPath)).status,'no-lock');
const host=path.join(d,'host.html'),spec2=path.join(d,'host.json');
await fs.writeFile(host,'<header>preserved</header><!-- pele:x -->old<!-- /pele:x --><footer>keep</footer>');
await fs.writeFile(spec2,JSON.stringify({schemaVersion:1,outputDir:'host-out',diagrams:[{id:'x',input:'flowchart LR\n A[작성]-->B[검토]'}],outputs:[{diagramId:'x',profile:'web',format:'html-host',input:'host.html',path:'web.html'}]}));
const hostResult=await buildProject(spec2);const html=await fs.readFile(hostResult.files[0].path,'utf8');
assert(html.startsWith('<header>preserved</header><!-- pele:x -->'));assert(html.endsWith('<!-- /pele:x --><footer>keep</footer>'));
console.log(JSON.stringify({passed:11,artifacts:d,scenarios:['build','embedded-font','stale','update','previous-retained','atomic-failure','manual-conflict','last-good-retained','live-lock-retained','no-lock','host-outside-preserved']}));
