#!/usr/bin/env node
import {buildProject,projectStatus,recoverProject} from '../runtime/project.mjs';
const [mode,spec,outputRoot]=process.argv.slice(2);
try{
 if(!['build','status','update','recover'].includes(mode)||!spec)throw Error('node scripts/project.mjs build|status|update|recover project.json [outputRoot]');
 const result=mode==='status'?await projectStatus(spec,outputRoot):mode==='recover'?await recoverProject(spec,outputRoot):await buildProject(spec,{mode,outputRoot});
 process.stdout.write(JSON.stringify(result,null,2)+'\n');
 if(result.status==='conflict')process.exitCode=2;
}catch(e){process.stdout.write(JSON.stringify({status:'failed',code:e.code||'BUILD_FAILED',message:e.message,conflicts:e.conflicts})+'\n');process.exitCode=1;}
