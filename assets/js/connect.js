/* Browser-local correspondence builder. No storage, upload, or delivery API. */
(()=>{'use strict';
 const lang=()=>document.documentElement.dataset.activeLang==='fa'?'fa':'en';
 const tr=(en,fa)=>lang()==='fa'?fa:en;
 const encode=new TextEncoder();
 const bytes=s=>encode.encode(s);
 function join(parts){const out=new Uint8Array(parts.reduce((n,p)=>n+p.length,0));let at=0;for(const p of parts){out.set(p,at);at+=p.length}return out}
 // Small, dependency-free PDF writer. JPEG page images preserve Persian shaping.
 function pdfFromImages(images){
  if(!images.length||images.length>30)throw Error('Invalid page count');
  const chunks=[bytes('%PDF-1.4\n')],offsets=[0];let size=chunks[0].length;
  const add=(id,parts)=>{offsets[id]=size;const p=join([bytes(id+' 0 obj\n'),...parts,bytes('\nendobj\n')]);chunks.push(p);size+=p.length};
  add(1,[bytes('<< /Type /Catalog /Pages 2 0 R >>')]);
  add(2,[bytes(`<< /Type /Pages /Count ${images.length} /Kids [${images.map((_,i)=>`${3+i*3} 0 R`).join(' ')}] >>`)]);
  images.forEach(({data,width,height},i)=>{const page=3+i*3,image=page+1,content=page+2;
   add(page,[bytes(`<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595.28 841.89] /Resources << /XObject << /Im0 ${image} 0 R >> >> /Contents ${content} 0 R >>`)]);
   add(image,[bytes(`<< /Type /XObject /Subtype /Image /Width ${width} /Height ${height} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ${data.length} >>\nstream\n`),data,bytes('\nendstream')]);
   const stream=bytes('q\n595.28 0 0 841.89 0 0 cm\n/Im0 Do\nQ\n');add(content,[bytes(`<< /Length ${stream.length} >>\nstream\n`),stream,bytes('endstream')]);
  });
  const xref=size;chunks.push(bytes(`xref\n0 ${offsets.length}\n0000000000 65535 f \n${offsets.slice(1).map(n=>String(n).padStart(10,'0')+' 00000 n \n').join('')}trailer\n<< /Size ${offsets.length} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`));return join(chunks);
 }
 function wrap(ctx,raw,width){const lines=[];for(const paragraph of raw.replace(/\r\n?/g,'\n').split('\n')){let line='';for(const word of paragraph.split(/\s+/)){const trial=line?line+' '+word:word;if(ctx.measureText(trial).width<=width){line=trial;continue}if(line){lines.push(line);line=''}for(const char of Array.from(word)){if(line&&ctx.measureText(line+char).width>width){lines.push(line);line=''}line+=char}}lines.push(line)}return lines}
 async function makePDF(doc){
  await document.fonts?.ready;
  const width=1240,height=1754,margin=96,maxWidth=width-2*margin,images=[];let canvas,ctx,y,page=0;
  const rtl=doc.lang==='fa';
  function flush(){if(!canvas)return;ctx.strokeStyle='#cbd5da';ctx.beginPath();ctx.moveTo(margin,1640);ctx.lineTo(width-margin,1640);ctx.stroke();ctx.font='20px sans-serif';ctx.fillStyle='#455962';ctx.direction='ltr';ctx.textAlign='left';ctx.fillText('SILO  /  '+page,margin,1680);const data=Uint8Array.from(atob(canvas.toDataURL('image/jpeg',.94).split(',')[1]),c=>c.charCodeAt(0));images.push({data,width,height});canvas.width=1;canvas.height=1;canvas=null}
  function start(){if(page>=30)throw Error('Document too long');canvas=document.createElement('canvas');canvas.width=width;canvas.height=height;ctx=canvas.getContext('2d',{alpha:false});ctx.fillStyle='#fff';ctx.fillRect(0,0,width,height);ctx.fillStyle='#123d48';ctx.fillRect(0,0,width,26);ctx.font='bold 28px sans-serif';ctx.fillText('SILO',margin,82);ctx.fillStyle='#3f646e';ctx.font='22px sans-serif';ctx.fillText(doc.date,margin,118);ctx.direction=rtl?'rtl':'ltr';ctx.textAlign=rtl?'right':'left';y=192;page++}
  function text(raw,heading=false){const font=heading?'bold 36px sans-serif':'28px sans-serif',step=heading?54:43;ctx.font=font;const lines=wrap(ctx,raw,maxWidth);for(const line of lines){if(y+step>1600){flush();start()}ctx.font=font;ctx.fillStyle=heading?'#123d48':'#1c3038';ctx.fillText(line,rtl?width-margin:margin,y);y+=step}y+=heading?9:16}
  start();text(doc.title,true);for(const f of doc.fields){text(f.label,true);text(f.value||'—')}flush();return pdfFromImages(images);
 }
 const download=(data,type,name)=>{const url=URL.createObjectURL(new Blob([data],{type})),a=document.createElement('a');a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000)};
 const markdown=d=>`# ${d.title}\n\n${d.date}\n\n`+d.fields.map(f=>`## ${f.label}\n\n${f.value||'—'}\n`).join('\n');
 const copy=async value=>{if(navigator.clipboard&&window.isSecureContext)return navigator.clipboard.writeText(value);const t=document.createElement('textarea');t.value=value;t.style.position='fixed';t.style.opacity='0';document.body.append(t);t.select();const ok=document.execCommand('copy');t.remove();if(!ok)throw Error('Clipboard unavailable')};
 if(typeof module!=='undefined'&&module.exports){module.exports={pdfFromImages,wrap,markdown};return}
 const make=(tag,parent,cls)=>{const e=document.createElement(tag);if(cls)e.className=cls;parent.append(e);return e};
 const label=(el,en,fa)=>{el.dataset.audEn=en;el.dataset.audFa=fa;el.textContent=tr(en,fa);return el};
 document.querySelectorAll('[data-connect-contacts]').forEach(root=>{for(const a of root.querySelectorAll('[data-contact-value]')){const b=make('button',root,'connect-copy');a.after(b);b.type='button';label(b,'Copy '+a.dataset.contactKind,'کپی راه ارتباطی');b.addEventListener('click',async()=>{try{await copy(a.dataset.contactValue);label(b,'Copied','کپی شد')}catch{label(b,'Copy unavailable','کپی در دسترس نیست')}})}});
 async function mountForms(){let defaults;try{const response=await fetch(window.SILOPublic.base+'/assets/js/correspondence-defaults.json',{credentials:'same-origin',redirect:'error'});if(!response.ok)throw Error('Defaults unavailable');defaults=await response.json()}catch{return}
 for(const root of document.querySelectorAll('[data-connect-form]')){
  const proposal=root.dataset.connectForm==='proposal';root.replaceChildren();
  label(make('h2',root),proposal?'Prepare your proposal':'Prepare your message',proposal?'پیشنهاد خود را آماده کنید':'پیام خود را آماده کنید');
  label(make('p',root,'connect-note'),'Your text stays in this browser. Download or copy it, then send it yourself. Nothing is submitted to SILO.','متن در همین مرورگر می‌ماند. آن را دانلود یا کپی کنید و خودتان ارسال کنید. چیزی به سایلو فرستاده نمی‌شود.');
  const form=make('form',root,'connect-form'),fields=[];form.addEventListener('submit',e=>e.preventDefault());
  function field(key,en,fa,{required=false,max=200,type='input',options=null,parent=form}={}){const l=make('label',parent);label(make('span',l),en,fa);const input=make(options?'select':type,l);input.name=key;input.required=required;if(options){for(const [v,a,b] of options){const o=make('option',input);o.value=v;label(o,a,b)}}else{input.maxLength=max;input.dir='auto';if(type==='textarea')input.rows=7}fields.push({key,en,fa,input,options});return input}
  let schema;try{schema=JSON.parse(root.dataset.formSchema||'null')}catch{};if(!Array.isArray(schema)||!schema.length)schema=defaults[root.dataset.connectForm];
  for(const f of schema){const options=f.type==='select'?[['','Choose…','انتخاب کنید…'],...f.options.filter(o=>!(proposal&&f.id==='category'&&(String(o.en).trim().toLowerCase()==='strategy'||String(o.fa).trim()==='راهبرد'))).map((o,i)=>[String(i),o.en,o.fa])]:null;field(f.id,f.en,f.fa,{required:f.required,max:f.max,type:f.type==='textarea'?'textarea':'input',options});}
  const doc=()=>({lang:lang(),date:new Date().toISOString().slice(0,10),title:proposal?tr('Collaboration proposal','پیشنهاد همکاری'):tr('Questions & ideas','پرسش‌ها و ایده‌ها'),fields:fields.map(f=>({label:tr(f.en,f.fa),value:f.options?(f.input.value?tr(...f.options.find(v=>v[0]===f.input.value).slice(1)):''):f.input.value.trim()})).filter(f=>f.value)});
  const actions=make('div',form,'connect-actions'),status=make('p',form,'connect-status');status.setAttribute('role','status');
  function button(en,fa,fn,primary=false){const b=make('button',actions,primary?'primary':'');b.type='button';label(b,en,fa);b.addEventListener('click',async()=>{if(!form.reportValidity()||fields.some(f=>f.input.required&&!f.input.value.trim())){status.textContent=tr('Complete all required fields.','فیلدهای الزامی را تکمیل کنید.');return}b.disabled=true;try{await fn(doc());status.textContent=tr('Ready. Nothing has been sent to SILO.','آماده است. چیزی به سایلو ارسال نشده است.')}catch{status.textContent=tr('Export or copy unavailable. Try Markdown.','خروجی یا کپی در دسترس نیست؛ Markdown را امتحان کنید.')}finally{b.disabled=false}});return b}
  button('Download PDF','دانلود PDF',async d=>download(await makePDF(d),'application/pdf',`silo-${proposal?'proposal':'message'}.pdf`),true);
  button('Download Markdown','دانلود Markdown',d=>download(markdown(d),'text/markdown;charset=utf-8',`silo-${proposal?'proposal':'message'}.md`));
  button('Copy text','کپی متن',d=>copy(markdown(d)));
  const email=document.querySelector('[data-contact-kind="email"]');if(email&&/^[^\s?&#@]+@[^\s?&#@]+$/.test(email.dataset.contactValue))button('Open email draft','باز کردن پیش‌نویس ایمیل',d=>{const subject=fields.find(f=>f.key==='subject')?.input.value.trim()||d.title;const body=markdown(d);const link='mailto:'+email.dataset.contactValue+'?subject='+encodeURIComponent(subject)+'&body='+encodeURIComponent(body);if(link.length>7000){status.textContent=tr('Message too long for an email URL; copy or attach the document.','پیام طولانی است؛ متن را کپی یا فایل را ضمیمه کنید.');throw Error('URL limit')}window.location.href=link});
 }
 }
 mountForms();
})();
