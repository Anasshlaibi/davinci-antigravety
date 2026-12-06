import fs from 'node:fs/promises';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url);
const {generateMultiNodeDRX}=require('./davinci-resolve-mcp/resolve-advanced/vendor/drx-codec/drx-generator.js');
const presets=JSON.parse(await fs.readFile('nikon-commercial/rebuild-presets.json','utf8'));
for(const [name,spec] of Object.entries(presets)) {
 const nodes=spec.map(n=>{const p=structuredClone(n.params);for(const [w,f] of [['lift',2],['gamma',4]])if(p[w])for(const c of Object.keys(p[w]))p[w][c]*=f;return {...n,params:p};});
 const xml=await generateMultiNodeDRX(nodes,nodes.slice(1).map((_,i)=>({from:i+1,to:i+2})),{label:name,width:6048,height:3402});
 await fs.writeFile(`nikon-commercial/${name}.drx`,xml);
}
console.log('Generated',Object.keys(presets));
