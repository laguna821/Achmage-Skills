import fs from 'node:fs';
import {createNodeRenderer} from '../runtime/node.mjs';
import {rasterize} from '../runtime/raster.mjs';
const engine=await createNodeRenderer();
const r=engine.render('flowchart TB\n A[한글 English α β 123] --> B[같은 원본의 도식]\n %% @key: B',{profile:'report',width:680});
const png=await rasterize(r,engine.canvasModule);
fs.writeFileSync(process.argv[2],png.bytes);console.log(JSON.stringify({width:png.width,height:png.height,bytes:png.bytes.length}));
