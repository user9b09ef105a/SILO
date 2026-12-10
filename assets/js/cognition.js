/* SILO Cognition Lab: one integrated challenge, local only, no telemetry. */
(()=>{'use strict';
const prompt=(tag,en,fa,options,answer)=>({tag,en,fa,options,answer});
const pool=[
prompt('logic','What completes the path: 2, 6, 12, 20, 30, ?','چه چیزی مسیر را کامل می‌کند: ۲، ۶، ۱۲، ۲۰، ۳۰، ؟',[['36','۳۶'],['42','۴۲'],['40','۴۰'],['48','۴۸']],1),
prompt('logic','All A are B. No B is C. Can any A be C?','همهٔ Aها B هستند. هیچ Bای C نیست. آیا A می‌تواند C باشد؟',[['Yes','بله'],['Not enough information','اطلاعات ناکافی'],['No','خیر']],2),
prompt('eq','A colleague seems tense after feedback. What opens the best next move?','همکاری پس از بازخورد متشنج به نظر می‌رسد. بهترین گام بعدی چیست؟',[['Ask how they read the situation and listen','برداشت او را بپرسید و گوش دهید'],['Repeat the criticism more sharply','انتقاد را تندتر تکرار کنید'],['Ignore the tension','تنش را نادیده بگیرید']],0),
prompt('eq','Two teammates disagree. What best restores shared direction?','دو هم‌تیمی اختلاف نظر دارند. چه چیزی بهترین بازگشت به مسیر مشترک است؟',[['Choose the louder person','فرد پرصداتر را انتخاب کنید'],['Summarize both views and the common objective','هر دو دیدگاه و هدف مشترک را جمع‌بندی کنید'],['Delay everything indefinitely','همه چیز را نامحدود به تعویق بیندازید']],1),
prompt('critical','A team reports 50% improvement with no baseline. What do you ask for first?','تیمی از بهبود ۵۰ درصدی بدون خط مبنا خبر می‌دهد. نخست چه می‌خواهید؟',[['A prettier chart','نمودار زیباتر'],['Baseline, method and comparison data','خط مبنا، روش و داده مقایسه'],['More enthusiasm','اشتیاق بیشتر']],1),
prompt('critical','A correlation appears between two variables. What follows?','میان دو متغیر همبستگی دیده می‌شود. نتیجه بعدی چیست؟',[['One causes the other','یکی علت دیگری است'],['Investigate alternatives and confounders','گزینه‌های دیگر و عوامل مداخله‌گر را بررسی کنید'],['Ignore the pattern','الگو را نادیده بگیرید']],1),
prompt('strategy','Budget: 6. A costs 4 and returns 7; B costs 3 and returns 6; C costs 3 and returns 5. Best return?','بودجه: ۶. A هزینه ۴ و بازده ۷؛ B هزینه ۳ و بازده ۶؛ C هزینه ۳ و بازده ۵. بهترین بازده؟',[['A','A'],['B + C','B + C'],['A + B','A + B']],1),
prompt('strategy','A costly decision is reversible and demand is unclear. What preserves learning with lower risk?','تصمیمی پرهزینه قابل بازگشت است و تقاضا نامشخص است. چه چیزی با ریسک کمتر یادگیری را حفظ می‌کند؟',[['Spend everything now','همه را همین حالا خرج کنید'],['Run a bounded pilot','یک پایلوت محدود اجرا کنید'],['Wait forever','برای همیشه صبر کنید']],1),
prompt('scan','Find the anomaly: R-019, R-091, R-019, R-019.','ناهنجاری را پیدا کنید: R-019، R-091، R-019، R-019.',[['First','اول'],['Second','دوم'],['Fourth','چهارم']],1),
prompt('scan','Logs: 09:00 OK; 09:01 OK; 09:02 TIMEOUT; 09:03 OK. First anomaly?','لاگ: 09:00 OK؛ 09:01 OK؛ 09:02 TIMEOUT؛ 09:03 OK. اولین ناهنجاری؟',[['09:00','09:00'],['09:03','09:03'],['09:02','09:02']],2),
prompt('engineering','A service slows down after deployment. What gives the strongest starting signal?','سرویسی پس از استقرار کند می‌شود. قوی‌ترین سیگنال آغازین چیست؟',[['Rewrite it immediately','فوراً بازنویسی کنید'],['Compare metrics, traces and recent changes','معیارها، ردیابی‌ها و تغییرات اخیر را مقایسه کنید'],['Increase every resource blindly','همه منابع را کورکورانه افزایش دهید']],1),
prompt('engineering','A queue delivers the same job twice. What property protects side effects?','صف یک کار را دوبار تحویل می‌دهد. چه ویژگی از اثرات جانبی محافظت می‌کند؟',[['Longer names','نام‌های طولانی‌تر'],['More logging','لاگ بیشتر'],['Idempotency','هم‌توانی']],2),
prompt('adapt','A critical dependency fails before delivery. What is the first useful move?','وابستگی حیاتی پیش از تحویل از کار می‌افتد. نخستین اقدام مفید چیست؟',[['Hide the issue','مسئله را پنهان کنید'],['Map impact, constraints and fallback options','اثر، محدودیت‌ها و گزینه‌های جایگزین را مشخص کنید'],['Continue unchanged','بدون تغییر ادامه دهید']],1),
prompt('adapt','New evidence invalidates your plan. What best shows adaptation?','شواهد جدید برنامه را نامعتبر می‌کند. بهترین نشانه سازگاری چیست؟',[['Defend the old plan at any cost','به هر قیمت از برنامه قبلی دفاع کنید'],['Update assumptions and revise the route','فرض‌ها را به‌روزرسانی و مسیر را بازنگری کنید'],['Abandon all goals','همه اهداف را رها کنید']],1),
prompt('english','Choose the clearest project update.','روشن‌ترین گزارش پروژه را انتخاب کنید.',[['We finished testing; deployment is scheduled for Friday.','آزمون کامل شد؛ استقرار برای جمعه برنامه‌ریزی شده است.'],['Testing finish and maybe Friday thing.','تست تمام و شاید جمعه چیزی.'],['Things are things.','چیزها چیز هستند.']],0),
prompt('english','“Mitigate” is closest to:','«Mitigate» به کدام نزدیک‌تر است؟',[['Increase','افزایش دادن'],['Reduce severity','کاهش شدت'],['Ignore','نادیده گرفتن']],1),
prompt('creative','Which choice opens the most different directions from one starting point?','کدام گزینه بیشترین مسیرهای متفاوت را از یک نقطه شروع باز می‌کند؟',[['Three clearly different uses for one object','سه کاربرد کاملاً متفاوت برای یک شیء'],['The same use written three times','یک کاربرد یکسان که سه بار نوشته شده'],['No variation at all','بدون هیچ تنوعی']],0),
prompt('creative','Which response shifts perspective most effectively?','کدام پاسخ بیشترین تغییر زاویه دید را ایجاد می‌کند؟',[['Repeat the obvious answer','پاسخ بدیهی را تکرار کنید'],['Reframe the problem from another viewpoint','مسئله را از زاویه‌ای دیگر بازتعریف کنید'],['Stop exploring immediately','اکتشاف را فوراً متوقف کنید']],1),
prompt('creative','Which move expands the space of possibilities?','کدام حرکت فضای امکان‌ها را گسترش می‌دهد؟',[['Combine two unrelated ideas','ترکیب دو ایده نامرتبط'],['Use only the first familiar idea','فقط از اولین ایده آشنا استفاده کنید'],['Reject all alternatives instantly','همه گزینه‌ها را فوراً رد کنید']],0)
];
const levels=[
{id:'l1',en:'Level 1 · Veil',fa:'سطح ۱ · پرده',rounds:3,base:2,speed:560},
{id:'l2',en:'Level 2 · Vector',fa:'سطح ۲ · بردار',rounds:4,base:3,speed:500},
{id:'l3',en:'Level 3 · Prism',fa:'سطح ۳ · منشور',rounds:5,base:4,speed:430},
{id:'l4',en:'Level 4 · Zenith',fa:'سطح ۴ · اوج',rounds:6,base:5,speed:360}
];
function sample(list,n){let a=[...list].sort(()=>Math.random()-.5);return a.slice(0,Math.min(n,a.length))}
function mount({root,A}){
 const {make:m,text:t,attribute:attr,tr}=A;
 const raw=(tag,p)=>{let e=document.createElement(tag);p.append(e);return e};
 const btn=(en,fa,p,fn)=>{let b=m('button',en,fa,p);b.type='button';b.onclick=fn;return b};
 let permissions={},enabled=false,epoch=0,level=levels[1],round=0,score=0,sequence=[],cursor=0,phase='idle',activePrompts=[],history=[];
 root.replaceChildren();
 const header=raw('div',root);header.className='nx-cog-summary';
 m('h3','Signal Array','آرایه سیگنال',header);
 m('p','Choose a level, watch the sequence, and continue through the run.','یک سطح را انتخاب کنید، توالی را ببینید و مسیر اجرا را ادامه دهید.',header);
 const levelBar=raw('div',root);levelBar.className='nx-toolbar';btn('Sound','صدا',levelBar,()=>window.SILOSound?.open());
 const levelSelect=raw('select',levelBar);attr(levelSelect,'Aria','Challenge level','سطح چالش');
 for(const l of levels){let o=m('option',l.en,l.fa,levelSelect);o.value=l.id}
 levelSelect.value=level.id;
 const status=raw('p',root);status.className='nx-cog-summary';status.setAttribute('role','status');
 const board=raw('div',root);board.className='nx-game-board';
 const promptWrap=raw('div',root);promptWrap.className='nx-focus';
 const results=raw('div',root);results.className='nx-cog-results';
 const controls=raw('div',root);controls.className='nx-toolbar';
 const glyphs=['◇','○','△','□','✦','⬡','＋','≋','∴'];
 const tiles=[];
 const wait=ms=>new Promise(r=>setTimeout(r,ms));
 const setStatus=(en,fa)=>t(status,en,fa);
 function drawResults(){results.replaceChildren();if(!history.length)return;m('h3','Recent runs','اجراهای اخیر',results);for(const item of history.slice(-6).reverse()){let p=raw('p',results);p.textContent=tr(item.en,item.fa)}btn('Clear history','پاک کردن سابقه',results,()=>{history=[];drawResults()})}
 function stop(){epoch++;phase='idle';round=0;score=0;sequence=[];cursor=0;promptWrap.replaceChildren();tiles.forEach(b=>{b.disabled=true;b.classList.remove('lit')});setStatus('Choose a level, then start.','یک سطح را انتخاب کنید و سپس شروع کنید.')}
 function allowedPromptTags(){return ['logic','eq','critical','creative','strategy','scan','engineering','adapt','english'].filter(k=>permissions[k])}
 function buildRun(){const tags=allowedPromptTags();const available=pool.filter(q=>tags.includes(q.tag));activePrompts=sample(available,level.rounds);if(!activePrompts.length)activePrompts=Array.from({length:level.rounds},()=>null)}
 function light(i,on){tiles[i].classList.toggle('lit',on);if(on)window.SILOSound?.play("tile",i)}
 async function showSequence(){const e=++epoch;phase='watch';cursor=0;sequence=Array.from({length:level.base+round},()=>Math.floor(Math.random()*9));tiles.forEach(b=>b.disabled=true);setStatus('Watch carefully.','با دقت نگاه کنید.');await wait(350);for(const i of sequence){if(e!==epoch||!enabled)return;light(i,true);await wait(level.speed);if(e!==epoch||!enabled)return;light(i,false);await wait(Math.max(140,Math.round(level.speed*.33)))}if(e!==epoch||!enabled)return;phase='play';tiles.forEach(b=>b.disabled=false);setStatus('Repeat the sequence.','توالی را تکرار کنید.')}
 function completeRun(success){window.SILOSound?.play(success?"success":"blocked");epoch++;phase='idle';tiles.forEach(b=>{b.disabled=true;b.classList.remove('lit')});const total=Math.max(1,level.rounds*2);const value=Math.max(0,Math.round((score/total)*100));let seconds=Math.round((performance.now()-started)/1000);let line=success?`Run complete · ${value}% alignment · ${seconds}s`:`Run interrupted · ${value}% alignment · ${seconds}s`;let lineFa=success?`اجرا کامل شد · هم‌راستایی ${value}٪ · ${seconds} ثانیه`:`اجرا متوقف شد · هم‌راستایی ${value}٪ · ${seconds} ثانیه`;history.push({en:line,fa:lineFa});if(history.length>30)history.shift();drawResults();promptWrap.replaceChildren();m('h4',success?'Run complete':'Run ended',success?'اجرا کامل شد':'اجرا پایان یافت',promptWrap);m('p',`Alignment: ${value}%`,`هم‌راستایی: ${value}٪`,promptWrap);m('p','Select a level and begin again whenever you want.','هر زمان خواستید سطحی را انتخاب کنید و دوباره آغاز کنید.',promptWrap);setStatus(success?'Run complete.':'Run ended.',success?'اجرا کامل شد.':'اجرا پایان یافت.')}
 function showPrompt(){promptWrap.replaceChildren();const item=activePrompts[round];if(!item){score++;round++;if(round>=level.rounds){completeRun(true);return}showSequence();return}phase='prompt';m('p',`Phase ${round+1} / ${level.rounds}`,`فاز ${round+1} / ${level.rounds}`,promptWrap);m('h4',item.en,item.fa,promptWrap);const options=raw('div',promptWrap);options.className='nx-cog-options';let nextButton;let answered=false;item.options.forEach((pair,i)=>{let b=btn(pair[0],pair[1],options,()=>{if(answered||phase!=='prompt')return;answered=true;for(const x of options.children)x.disabled=true;if(i===item.answer){window.SILOSound?.play("success");score++;b.classList.add('nx-cog-correct');m('p','Aligned. Continue.','هماهنگ بود. ادامه دهید.',promptWrap)}else{window.SILOSound?.play('blocked');b.classList.add('nx-cog-review');Array.from(options.children)[item.answer]?.classList.add('nx-cog-correct');m('p','The path bends. Continue.','مسیر خم می‌شود. ادامه دهید.',promptWrap)}nextButton.hidden=false})});nextButton=btn('Continue','ادامه',promptWrap,()=>{if(!answered)return;round++;if(round>=level.rounds)completeRun(true);else showSequence()});nextButton.hidden=true}
 let started=0;
 function start(){if(!enabled)return;const picked=levels.find(x=>x.id===levelSelect.value)||levels[1];stop();level=picked;round=0;score=0;buildRun();started=performance.now();promptWrap.replaceChildren();setStatus('Initializing…','در حال آغاز…');showSequence()}
 for(let i=0;i<9;i++){let b=btn(glyphs[i],glyphs[i],board,()=>{if(!enabled||phase!=='play')return;const current=sequence[cursor];if(current!==i){completeRun(false);return}let e=epoch;light(i,true);setTimeout(()=>{if(e===epoch)light(i,false)},160);cursor++;if(cursor===sequence.length){score++;tiles.forEach(x=>x.disabled=true);setStatus('Sequence held.','توالی حفظ شد.');setTimeout(()=>{if(e===epoch&&enabled)showPrompt()},300)}});b.setAttribute('aria-label','Tile '+(i+1)+' '+glyphs[i]);b.disabled=true;tiles.push(b)}
 btn('Start / restart','آغاز / شروع مجدد',controls,start);
 btn('Stop','توقف',controls,()=>{stop();drawResults()});
 stop();
 return {
   update(state){permissions=state||{};enabled=!!(permissions.games&&permissions.signal);root.hidden=!enabled;if(!enabled){stop();promptWrap.replaceChildren();results.replaceChildren();return}drawResults()},
   reset(){stop();drawResults()}
 }
}
window.SILOCognition={mount};
})();
