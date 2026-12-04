(() => {
  'use strict';
  const pair=(en='',fa='')=>({en,fa});
  const section=(en,fa,layout,columns)=>({title:pair(en,fa),visible:true,layout,columns:columns.map(c=>pair(...c)),rows:[]});
  const defaults=()=>({enabled:true,name:pair('Professional Profile','نمایه حرفه‌ای'),sections:[
    section('Experience','سوابق حرفه‌ای','cards',[['Role / title','سمت'],['Organization','سازمان'],['Period','بازه زمانی'],['Location / engagement','مکان / نوع همکاری'],['Responsibilities & impact','مسئولیت‌ها و دستاوردها']]),
    section('Roles & opportunities','نقش‌ها و فرصت‌ها','cards',[['Role','نقش'],['Scope / availability','دامنه / آمادگی همکاری'],['Details','جزئیات']]),
    section('Focus & core strengths','تمرکز و توانمندی‌های اصلی','cards',[['Focus / strength','تمرکز / توانمندی'],['Capabilities','قابلیت‌ها'],['Evidence / outcomes','شواهد / نتایج']]),
    section('Technology stack','پشته فناوری','table',[['Domain','حوزه'],['Technologies & tools','فناوری‌ها و ابزارها'],['Application / proficiency','کاربرد / تسلط']])
  ]});
  let model, dirty=()=>{}, selected=0;
  const el=(tag,txt,cls)=>{const e=document.createElement(tag);if(txt!=null)e.textContent=txt;if(cls)e.className=cls;return e};
  function button(txt,fn,disabled=false){const b=el('button',txt,'quiet-button');b.type='button';b.disabled=disabled;b.onclick=()=>{fn();dirty();render()};return b}
  function field(label,obj,key,multi=false,limit=100){const l=el('label',label),i=el(multi?'textarea':'input');i.value=obj[key];i.maxLength=limit;if(key==='fa')i.dir='rtl';if(multi)i.rows=3;i.oninput=()=>{obj[key]=i.value;dirty()};l.append(i);return l}
  function bilingual(label,p,multi=false,limit=100){const d=el('div',null,'professional-field-grid');d.append(field(label+' · EN',p,'en',multi,limit),field(label+' · FA',p,'fa',multi,limit));return d}
  function toggle(label,obj,key){const l=el('label',null,'professional-toggle'),i=el('input');i.type='checkbox';i.checked=obj[key];i.onchange=()=>{obj[key]=i.checked;dirty()};l.append(i,document.createTextNode(label));return l}
  function move(a,i,d){[a[i],a[i+d]]=[a[i+d],a[i]]}
  function controls(a,i,remove,onmove){const d=el('div',null,'professional-controls');d.append(button('↑ Move up',()=>{move(a,i,-1);onmove?.(-1)},i===0),button('↓ Move down',()=>{move(a,i,1);onmove?.(1)},i===a.length-1),button('Remove',()=>{if(confirm('Remove this item from the local editor? Save locally to apply.'))remove()}));return d}
  function render(){const root=document.querySelector('#professionalEditor');if(!root)return;root.replaceChildren();root.append(el('h3','Professional Profile'),el('p','Build your professional record. Only add information you intend to publish. Hidden entries are still in public Git source; remove them to exclude them from the next revision.','muted'),toggle('Show Professional Profile in About',model,'enabled'),bilingual('Tab name',model.name,false,80));
    const nav=el('div',null,'professional-controls');model.sections.forEach((s,i)=>{const b=el('button',s.title.en||s.title.fa||'Untitled','quiet-button');b.type='button';b.setAttribute('aria-pressed',String(i===selected));b.onclick=()=>{selected=i;render()};nav.append(b)});nav.append(button('+ Add section',()=>{model.sections.push(section('New section','','cards',[['Title','عنوان'],['Details','جزئیات']]));selected=model.sections.length-1},model.sections.length>=20));root.append(nav);const s=model.sections[selected];if(!s)return;
    const box=el('section',null,'professional-edit-card');box.append(bilingual('Section name',s.title),toggle('Show section',s,'visible'),controls(model.sections,selected,()=>{model.sections.splice(selected,1);selected=Math.max(0,selected-1)},d=>selected+=d));
    const l=el('label','Presentation'),sel=el('select');for(const [v,t] of [['cards','Professional entries / timeline'],['table','Structured table']]){const o=el('option',t);o.value=v;sel.append(o)}sel.value=s.layout;sel.onchange=()=>{s.layout=sel.value;dirty()};l.append(sel);box.append(l,el('h4','Fields / columns'));
    s.columns.forEach((c,i)=>{const row=el('div',null,'professional-edit-card');row.append(bilingual('Field '+(i+1),c,false,80));const actions=el('div',null,'professional-controls');for(const [d,t] of [[-1,'↑ Move up'],[1,'↓ Move down']])actions.append(button(t,()=>{move(s.columns,i,d);s.rows.forEach(r=>move(r.cells,i,d))},i+d<0||i+d>=s.columns.length));actions.append(button('Remove field',()=>{if(confirm('Remove this field and its values from every entry?')){s.columns.splice(i,1);s.rows.forEach(r=>r.cells.splice(i,1))}},s.columns.length===1));row.append(actions);box.append(row)});
    box.append(button('+ Add field',()=>{s.columns.push(pair('New field',''));s.rows.forEach(r=>r.cells.push(pair()))},s.columns.length>=10),el('h4','Entries'));
    s.rows.forEach((r,i)=>{const d=el('section',null,'professional-edit-card');d.append(el('h4',r.cells[0].en||r.cells[0].fa||'Entry '+(i+1)),toggle('Show entry',r,'visible'));r.cells.forEach((c,j)=>d.append(bilingual(s.columns[j].en||s.columns[j].fa,c,true,3000)));d.append(controls(s.rows,i,()=>s.rows.splice(i,1)));box.append(d)});
    box.append(button('+ Add entry',()=>s.rows.push({visible:true,cells:s.columns.map(()=>pair())}),s.rows.length>=100));root.append(box,el('p','Use Save locally below, inspect About preview, then publish through Execute.','muted'));
  }
  window.siloProfessionalLoad=(data,onDirty)=>{model=data?JSON.parse(JSON.stringify(data)):defaults();dirty=onDirty;selected=Math.min(selected,Math.max(0,model.sections.length-1));render()};
  window.siloProfessionalValue=()=>model;
})();
