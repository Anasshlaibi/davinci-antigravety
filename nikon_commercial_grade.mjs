import fs from 'node:fs/promises';
import { createRequire } from 'node:module';
const require=createRequire(import.meta.url);
const {generateMultiNodeDRX}=require('./davinci-resolve-mcp/resolve-advanced/vendor/drx-codec/drx-generator.js');
function normalizeNewNode(n){const p=structuredClone(n.params);for(const [w,f] of [['lift',2],['gamma',4]])if(p[w])for(const c of Object.keys(p[w]))p[w][c]*=f;return {...n,params:p};}
const nodes=[
 {label:'01 - Creamy contrast and colour density',params:{contrast:1.16,pivot:.40,saturation:53,gamma:{master:.007},lift:{master:-.007}}},
 {label:'02 - Soft highlight shoulder',params:{hdrHighlight:{exposure:-.28},hdrLight:{exposure:-.05}}},
 {label:'03 - Calm emerald foliage',params:{qualifier:{hueCenter:33,hueWidth:28,hueSoft:12,satLow:7,satHigh:100,satLowSoft:7,lumLow:0,lumHigh:100,blur:3},gamma:{master:-.018,r:-.007,g:.001,b:.012},saturation:49}},
 {label:'04 - Natural luminous skin',params:{qualifier:{hueCenter:8,hueWidth:24,hueSoft:10,satLow:7,satHigh:80,satLowSoft:6,satHighSoft:10,lumLow:10,lumHigh:90,lumLowSoft:8,lumHighSoft:8,blur:4},gamma:{master:.025,r:.001,g:.003,b:.006},saturation:47}},
 {label:'05 - Subtle cool shadow separation',params:{logShadow:{r:-.003,g:.001,b:.003},logHigh:{r:.002,g:.001,b:-.001}}},
 {label:'06 - Neutral white fabric protection',params:{qualifier:{hueCenter:50,hueWidth:100,hueSoft:0,satLow:0,satHigh:12,satHighSoft:10,lumLow:50,lumHigh:100,lumLowSoft:12,blur:4},gamma:{r:.014,g:.004,b:-.014},saturation:43}}
].map(n=>normalizeNewNode(n));
const xml=await generateMultiNodeDRX(nodes,nodes.slice(1).map((_,i)=>({from:i+1,to:i+2})),{label:'PAT 6149 - Creamy Daylight Commercial',width:6048,height:3402});
await fs.writeFile('nikon-commercial/Creamy-Daylight.drx',xml);
await fs.writeFile('nikon-commercial/grade-nodes.json',JSON.stringify(nodes,null,2));
console.log('Six native colour nodes generated; no LUT.');
