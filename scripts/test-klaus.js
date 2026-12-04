const assert=require('node:assert/strict');
const {find,terms,safePath,routeEntries}=require('../assets/js/klaus.js');
const rows=[{title:'Distributed systems',summary:'Resilience',text:'Replication helps distributed systems recover.',url:'/SILO/systems/',lang:'en',keywords:'architecture'},{title:'امنیت شبکه',text:'امنیت شبکه و مهندسی',url:'/SILO/security/',lang:'fa'},{title:'Gardening',text:'Plants need water',url:'/SILO/garden/',lang:'en'}];
assert.equal(find('How do distributed systems recover?',rows)[0].title,'Distributed systems');assert.match(find('replication',rows)[0].excerpt,/Replication/);assert.equal(find('امنيت شبكه',rows,'fa')[0].title,'امنیت شبکه');assert.deepEqual(find('quantum teleportation',rows),[]);assert.deepEqual(terms('please find architecture'),['architecture']);
assert.equal(safePath('/SILO/systems/','/SILO','https://example.org'),'/SILO/systems/');for(const p of ['//evil.org/','/SILO/../private','/SILO/_drafts/a','/SILO/desk/a','/SILO/%2e%2e/a','/elsewhere/','/SILO/test?x=1'])assert.equal(safePath(p,'/SILO','https://example.org'),null,p);
const routes=routeEntries({base:'/SILO',cfg:{names:{space:{en:'Field notes'}}},enabled:k=>k!=='cooperate'},'en');assert(routes.some(r=>r.title==='Field notes'));assert(!routes.some(r=>r.url.endsWith('/cooperate/')));console.log('Klaus retrieval, Persian normalization, source paths and feature gates passed');

// Exercise actual static-ui visibility handling using a minimal DOM fixture.
(async()=>{
 const vm=require('node:vm'),fs=require('node:fs');
 const source=fs.readFileSync(require('node:path').join(__dirname,'../assets/js/static-ui.js'),'utf8');
 for(const [solutions,klaus,view,expected] of [[true,true,true,true],[true,false,true,false],[false,true,true,false],[true,false,false,true],[true,true,false,true]]){
  const page={dataset:{staticFeature:'solutions'},hidden:true,hasAttribute:k=>k==='data-klaus-view'&&view};
  const link={hidden:true},wall={hidden:false};
  const document={documentElement:{dataset:{}},querySelector:s=>s==='[data-static-feature]'?page:null,querySelectorAll:s=>s==='[data-klaus-link]'?[link]:[],getElementById:()=>wall,addEventListener(){},dispatchEvent(){}};
  const window={SILOPublic:{cfg:{klaus},call:async()=>({solutions})}};
  vm.runInNewContext(source,{document,window,MutationObserver:class{observe(){}},CustomEvent:class{},setInterval(){}});
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(page.hidden,!expected);assert.equal(wall.hidden,expected);assert.equal(link.hidden,!(solutions&&klaus));
 }
 console.log('Klaus switch and direct-view gating passed');
})().catch(e=>{console.error(e);process.exitCode=1});
