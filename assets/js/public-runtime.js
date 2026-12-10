/* Static Git-backed presentation. Same-origin JSON only; no external service. */
(()=>{'use strict';
 const script=document.currentScript,base=script.dataset.base||'',keys=['graph','utilities','cooperate','solutions','terminal','space'];let cfg={};
 const state=(now=Date.now())=>Object.fromEntries(keys.map(k=>{const f=cfg.features?.[k]||(['cooperate','solutions','terminal','space'].includes(k)?{enabled:true}:null);const start=f?.starts?Date.parse(f.starts):-Infinity,end=f?.ends?Date.parse(f.ends):Infinity;return [k,cfg.version===1&&cfg.master===true&&f?.enabled===true&&now>=start&&now<end]}));
 const localPath=p=>typeof p==='string'&&/^\/assets\/(brand|media)\/[A-Za-z0-9_./-]+$/.test(p)&&!p.split('/').includes('..')?base+p:'';
 const runtime={get cfg(){return cfg},base,state,localPath,enabled:k=>state()[k]===true};
 runtime.ready=fetch(script.dataset.settingsUrl,{cache:'no-cache'}).then(r=>{if(!r.ok)throw Error('Settings unavailable');return r.json()}).then(j=>{if(j?.version!==1)throw Error('Settings schema');cfg=j;return true}).catch(()=>false);
 runtime.call=async(path,opts={})=>{if(!await runtime.ready)throw Error('Public settings unavailable');if(opts.data!==undefined)throw Error('Static settings are read-only');if(path==='/access')return state();if(path==='/utilities/config'&&runtime.enabled('utilities'))return {effective:{occasions:true,cube:true,farm:true,retro:true,...(cfg.tools||{})}};if(path==='/graph'&&runtime.enabled('graph'))return {links:Array.isArray(cfg.graph?.links)?cfg.graph.links:[],groups:Array.isArray(cfg.graph?.groups)?cfg.graph.groups:[]};if(path.startsWith('/panel-banner?')){const f=new URLSearchParams(path.split('?')[1]).get('feature');if(!runtime.enabled(f))throw Error('Hidden');const p=cfg.panels?.[f];return {mode:p?.mode||'original',image:localPath(p?.image)}}throw Error('Unavailable on static SILO');};
 window.SILOPublic=runtime;
})();
