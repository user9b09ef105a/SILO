const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const source = fs.readFileSync(path.join(__dirname, '../assets/js/brand-preview.js'), 'utf8');
function fixture() {
  const make = () => ({listeners:{}, addEventListener(k,f){this.listeners[k]=f;}, focus(){this.focused=true;}, closest(){return null;}});
  const home=make(), preview=make(), close=make(), dialog=make(), win=make();
  home.href='https://example.test/SILO/';
  Object.assign(dialog,{open:false,querySelector:()=>close,showModal(){this.open=true;},close(){this.open=false;this.listeners.close();},getBoundingClientRect:()=>({left:0,right:100,top:0,bottom:100})});
  const timers=new Map();let seq=0, navigations=[];
  win.location={href:'https://example.test/SILO/about/',assign:url=>navigations.push(url)};
  vm.runInNewContext(source,{document:{getElementById:()=>dialog,querySelectorAll:s=>s==='[data-brand-home]'?[home]:[preview],querySelector:()=>null},window:win,setTimeout:fn=>{timers.set(++seq,fn);return seq;},clearTimeout:id=>timers.delete(id)});
  const click=(target,options={})=>{const e={button:0,detail:1,preventDefault(){this.defaultPrevented=true;},...options};target.listeners.click(e);return e;};
  const flush=()=>{for(const [id,fn] of [...timers]){timers.delete(id);fn();}};
  return {home,preview,dialog,close,click,flush,navigations};
}
{
  const f=fixture();assert(f.click(f.home).defaultPrevented);f.flush();assert.deepEqual(f.navigations,[f.home.href]);assert(!f.dialog.open);
}
{
  const f=fixture();f.click(f.home);f.click(f.home,{detail:2});f.flush();assert(f.dialog.open);assert.equal(f.navigations.length,0);f.close.listeners.click();assert(!f.dialog.open);assert(f.home.focused);
}
{
  const f=fixture();assert(!f.click(f.home,{ctrlKey:true}).defaultPrevented);assert(!f.click(f.home,{detail:0}).defaultPrevented);assert(!f.click(f.home,{pointerType:'touch'}).defaultPrevented);f.flush();assert.equal(f.navigations.length,0);
}
{
  const f=fixture();f.home.listeners.keydown({key:'Enter',shiftKey:true,preventDefault(){}});assert(f.dialog.open);f.dialog.close();f.click(f.preview);assert(f.dialog.open);f.dialog.listeners.click({target:f.dialog,clientX:-1,clientY:20});assert(!f.dialog.open);
}
console.log('SILO brand preview tests passed (4 scenarios)');

// One approved bilingual statement, without legacy promotional fields.
const homeTemplate=fs.readFileSync(path.join(__dirname,'../_layouts/home.html'),'utf8');
const siteScript=fs.readFileSync(path.join(__dirname,'../assets/js/site.js'),'utf8');
const appearanceScript=fs.readFileSync(path.join(__dirname,'../desk/static/desk.js'),'utf8');
assert(!/profile\.(statement_|home_title_|home_copy_|home_sigil|home_wave_)/.test(homeTemplate));
assert(!siteScript.includes('Find what matters. Keep what matters.'));
assert(homeTemplate.includes('Fetch · Decode · Execute · Impact'));
assert(homeTemplate.includes('دریافت · رمزگشایی · اجرا · اثرگذاری'));
assert(homeTemplate.includes('assign statement_value = "FDEI"'));
assert(!homeTemplate.includes('The meaning of Decode matters.'));
for (const file of ['../_data/profile.json','defaults/profile.json']) { const profile=JSON.parse(fs.readFileSync(path.join(__dirname,file),'utf8')); assert.equal(profile.home_statement_code,'FDEI'); assert.equal(profile.home_statement_en,'Fetch · Decode · Execute · Impact'); assert.equal(profile.home_statement_fa,'دریافت · رمزگشایی · اجرا · اثرگذاری'); assert.equal(profile.home_statement_note_en,''); }
assert(homeTemplate.indexOf('class="silo-hero-art"') < homeTemplate.indexOf('silo-manifesto'));
assert(homeTemplate.indexOf('silo-manifesto') < homeTemplate.indexOf('class="hero-actions"'));
assert(appearanceScript.includes('home_statement_en') && appearanceScript.includes('home_statement_mode'));
assert(siteScript.includes('silo-heritage-forest'));
assert(homeTemplate.includes('silo-home-hero') && homeTemplate.includes('data-brand-preview'));
assert(homeTemplate.includes('#library-query') && homeTemplate.includes('data-i18n="home.latest"'));
console.log('Minimal homepage source and bilingual copy checks passed');
