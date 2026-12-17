import assert from 'node:assert/strict';import {resolveLayers} from '../runtime/layers.mjs';
const ctx={bodyVersion:'v1',pose:'front',conflicts:[['dress','top']]};
const item=(id,slot,z,pose='front')=>({id,slot,bodyVersion:'v1',pose,layers:[{id:'main',z,file:id+'.png'}]});
assert.deepEqual(resolveLayers([item('a','hair',60),item('b','body',20)],ctx).map(x=>x.key),['b/main','a/main']);
assert.throws(()=>resolveLayers([item('a','dress',40),item('b','top',45)],ctx),/slot conflict/);
assert.throws(()=>resolveLayers([item('a','shoes',45,'heels')],ctx),/incompatible/);
assert.throws(()=>resolveLayers([item('a','hair',10),item('b','hair',60)],ctx),/duplicate/);
console.log('4 deterministic layer contract checks passed; no visual acceptance claimed');
