import fs from 'node:fs';import zlib from 'node:zlib';import path from 'node:path';
export function measure(files){return files.map(({file,role})=>{const b=fs.readFileSync(file);return{file:path.basename(file),role,raw:b.length,gzip9:zlib.gzipSync(b,{level:9}).length};});}
if(process.argv[1]?.endsWith('measure.mjs')&&process.argv[2]){const config=JSON.parse(fs.readFileSync(process.argv[2]));console.log(JSON.stringify({files:measure(config),note:'리소스별 gzip9. 포함된 SVG·원문은 중복 합산하지 않음. 셸·폰트와 시각화 추가분을 역할로 구분.'},null,2));}

