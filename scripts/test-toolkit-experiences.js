'use strict';
const assert=require('node:assert/strict');
const games=require('../assets/js/experiences.js');
for(let i=0;i<6;i++){assert.equal(games.move(games.move(0,i),i),0);assert.equal(games.masks[i].toString(2).replaceAll('0','').length,5)}
for(let level=1;level<=100;level++){let p=games.challenge(level);assert.notEqual(p.state,p.target);let path=games.solve(p.state,p.target);assert(path&&path.length>0);assert.equal(path.reduce(games.move,p.state),p.target)}
let s=games.fresh();assert(games.validFarm(s));assert.equal(games.farmAction(s,'plant',15,0),null);assert.equal(games.farmAction(s,'plant',0,9),null);let planted=games.farmAction(s,'plant',0,0);assert.equal(s.tiles[0],null);assert.equal(planted.coins,17);assert.equal(games.farmAction(planted,'harvest',0),null);for(let i=0;i<4;i++)planted=games.farmAction(planted,'day');assert.equal(planted.tiles[0].age,4);let harvested=games.farmAction(planted,'harvest',0);assert.equal(harvested.coins,25);assert.equal(harvested.tiles[0].age,0);assert.equal(harvested.harvest,1);assert.equal(games.farmAction(harvested,'expand').unlocked,12);assert.equal(games.farmAction(harvested,'remove',0).tiles[0],null);assert(!games.validFarm({...s,water:-1}));assert(!games.validFarm({...s,tiles:Array(16).fill({kind:99,age:1})}));assert(games.validFarm(JSON.parse(JSON.stringify(harvested))));
console.log('Toolkit regression passed: 100 generated cube puzzles, farm lifecycle and persistence validation');
for(let layers=1;layers<=3;layers++)for(let n=0;n<100;n++){let p=games.latticeChallenge(layers,n+1),path=games.latticeSolve(p.state,p.target,layers);assert(path&&path.length>0);assert.equal(path.reduce((s,i)=>games.latticeMove(s,i,layers),p.state),p.target)}
let d=games.farmAction(games.fresh(),'salvage');assert.equal(games.farmAction(d,'salvage'),null);assert(games.farmAction(games.farmAction(d,'day'),'salvage'));
console.log('300 coupled-layer puzzles and daily recovery passed');

for(let layers=1;layers<=3;layers++){for(let i=0;i<layers*6;i++){const a=games.latticeMove(0,i,layers);assert.notEqual(a,0);assert.equal(games.latticeMove(a,i,layers),0);assert(a<2**(layers*6));}}
console.log('NEXUS reversible energy layers passed');
// Expanded grove retains the original four species IDs and save schema.
assert.equal(games.crops.length,8);
for(let kind=0;kind<games.crops.length;kind++){
  const crop=games.crops[kind];let state=games.farmAction(games.fresh(),'plant',0,kind);
  assert(state&&games.validFarm(JSON.parse(JSON.stringify(state))));
  for(let day=0;day<crop.days;day++)state=games.farmAction(state,'day');
  assert.equal(state.tiles[0].age,crop.days);
  assert.equal(games.farmAction(state,'harvest',0).coins,20-crop.cost+crop.yield);
}
assert.equal(games.farmAction(games.fresh(),'plant',0,8),null);
console.log('Eight tree species, growth, harvest and saved-state compatibility passed');
