"""Git-backed public presentation settings. No credentials or private data accepted."""
import json
import re
import hashlib
from datetime import datetime
from pathlib import Path
from profile_editor import atomic_write

PATH = '_data/public_access.json'
FEATURES = ('graph','utilities','cooperate','solutions','terminal','space')
NEW_FEATURES = ('cooperate','solutions','terminal','space')
PANELS = ('library',*FEATURES)
TOOLS = ('clock','calendar','games','signal','logic','eq','critical','creative','strategy','scan','engineering','adapt','english','cube','farm','retro')
NAME_KEYS = ('home', 'library', 'second-brain', 'space', 'about', 'cooperate', 'solutions', 'utilities', 'terminal', 'topics', 'domains', 'projects', 'archive', 'search', 'notes', 'klaus', 'cube', 'farm', 'retro', 'audio', 'clock', 'calendar',  'games')
IMAGES = {'.png','.jpg','.jpeg','.gif','.webp'}

def form_defaults():
    return json.loads((Path(__file__).resolve().parent/'correspondence-defaults.json').read_text(encoding='utf-8'))

def defaults():
    return {'version':1,'master':True,'features':{k:{'enabled':True,'starts':'','ends':''} for k in FEATURES},'tools':{k:True for k in TOOLS},'panels':{k:{'mode':'original','image':'','heading_en':'','heading_fa':'','desc_en':'','desc_fa':''} for k in PANELS},'graph':{'links':[],'groups':[]},'forms':form_defaults(),'audio_icon':'headphones','names':{k:{'en':'','fa':''} for k in NAME_KEYS},'klaus':True}

def shape(value, keys, label):
    if not isinstance(value,dict) or set(value)!=set(keys):
        raise ValueError('Invalid fields: '+label)
    return value

def string(value, limit, label):
    if not isinstance(value,str) or len(value)>limit or '\x00' in value: raise ValueError('Invalid text: '+label)
    return value.strip()

def boolean(value):
    if type(value) is not bool: raise ValueError('Expected true or false.')
    return value

def utc(value):
    value=string(value,20,'UTC time')
    if value:
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z',value): raise ValueError('Use UTC YYYY-MM-DDTHH:MM:SSZ.')
        datetime.strptime(value,'%Y-%m-%dT%H:%M:%SZ')
    return value

def node(value):
    value=string(value,500,'graph node')
    if not re.fullmatch(r'/[A-Za-z0-9_./%\-]+',value) or value.startswith('//') or '..' in value.split('/'): raise ValueError('Graph node must be a site-relative post URL, e.g. /2026/12/01/example/.')
    return value

def local_image(repo,value,pending):
    value=string(value,300,'image')
    if not value: return ''
    if not re.fullmatch(r'/assets/(?:brand|media)/[A-Za-z0-9_./-]+',value) or '..' in value.split('/'): raise ValueError('Use a local /assets/brand/ or /assets/media/ image.')
    p=(repo/value.lstrip('/')).resolve()
    if p.suffix.lower() not in IMAGES and not (value.startswith('/assets/brand/') and p.suffix.lower()=='.svg'): raise ValueError('Only raster images or built-in brand SVGs are allowed.')
    if not p.is_relative_to((repo/'assets').resolve()) or (value not in pending and not p.is_file()): raise ValueError('Image not found: '+value)
    return value

def validate(repo,v,pending=None):
    pending=pending or {}
    d=defaults()
    if isinstance(v,dict): v={**{k:d[k] for k in ('forms','audio_icon','names','klaus')},**v}
    shape(v,d,'public studio')
    v=dict(v)
    for key in ('features','panels'):
        if isinstance(v[key],dict): v[key]={**{k:d[key][k] for k in NEW_FEATURES},**v[key]}
    if type(v['version']) is not int or v['version']!=1: raise ValueError('Unsupported public studio schema.')
    for k in ('master',): d[k]=boolean(v[k])
    for k in FEATURES:
        f=shape(shape(v['features'],FEATURES,'features')[k],('enabled','starts','ends'),k)
        starts,ends=utc(f['starts']),utc(f['ends'])
        if starts and ends and ends<=starts: raise ValueError('End must be after start: '+k)
        d['features'][k]={'enabled':boolean(f['enabled']),'starts':starts,'ends':ends}
    # Older saved configurations can omit these three Kit controls.
    tools=v['tools']
    if isinstance(tools,dict):
        tools={**{k:True for k in ('cube','farm','retro')},**tools}
        tools.pop('converter',None); tools.pop('occasions',None)
    for k,val in shape(tools,TOOLS,'tools').items(): d['tools'][k]=boolean(val)
    for k,val in shape(v['panels'],PANELS,'panels').items():
        shape(val,d['panels'][k],k)
        if val['mode'] not in ('original','custom','hidden'): raise ValueError('Invalid banner mode.')
        image=local_image(repo,val['image'],pending)
        if val['mode']=='custom' and not image: raise ValueError('Custom banner requires an image: '+k)
        d['panels'][k]={'mode':val['mode'],'image':image,**{n:string(val[n],2000 if n.startswith('desc') else 200,n) for n in ('heading_en','heading_fa','desc_en','desc_fa')}}
    if v['audio_icon'] not in ('headphones','waveform','disc','music'): raise ValueError('Invalid audio icon.')
    d['audio_icon']=v['audio_icon']
    d['klaus']=boolean(v['klaus'])
    names = {**d['names'], **v['names']} if isinstance(v['names'], dict) else v['names']
    if isinstance(names,dict): names.pop('converter',None); names.pop('occasions',None)
    for key, labels in shape(names, NAME_KEYS, 'display names').items():
        d['names'][key]={lang:string(val,80,'display name') for lang,val in shape(labels,('en','fa'),'display name').items()}
    for key,fields in shape(v['forms'],('proposal','request'),'forms').items():
        if not isinstance(fields,list) or not 1<=len(fields)<=16: raise ValueError('Each form requires 1–16 fields.')
        seen=set(); result=[]
        for f in fields:
            shape(f,('id','en','fa','type','required','max','options'),'form field')
            id=string(f['id'],48,'field ID')
            if not re.fullmatch(r'[a-z][a-z0-9_-]*',id) or id in seen: raise ValueError('Invalid or duplicate field ID.')
            seen.add(id)
            if f['type'] not in ('text','textarea','select'): raise ValueError('Unsupported field type.')
            en,fa=string(f['en'],120,'English label'),string(f['fa'],120,'Persian label')
            if not en or not fa: raise ValueError('Both field labels are required.')
            if type(f['max']) is not int or not 1<=f['max']<=10000: raise ValueError('Invalid field length.')
            opts=f['options']
            if not isinstance(opts,list) or len(opts)>30 or (f['type']=='select' and not opts) or (f['type']!='select' and opts): raise ValueError('Invalid choices.')
            choices=[]
            for o in opts:
                shape(o,('en','fa'),'choice'); a,b=string(o['en'],120,'choice'),string(o['fa'],120,'choice')
                if not a or not b: raise ValueError('Both choice labels are required.')
                choices.append(dict(en=a,fa=b))
            if key=='proposal' and id=='category':
                choices=[o for o in choices if o['en'].casefold()!='strategy' and o['fa']!='راهبرد']
                if f['type']=='select' and not choices: raise ValueError('Proposal category requires a remaining choice.')
            result.append(dict(id=id,en=en,fa=fa,type=f['type'],required=boolean(f['required']),max=f['max'],options=choices))
        d['forms'][key]=result
    g=shape(v['graph'],('links','groups'),'graph')
    if not isinstance(g['links'],list) or len(g['links'])>5000 or not isinstance(g['groups'],list) or len(g['groups'])>1000: raise ValueError('Graph limits exceeded.')
    links=set(); groups={}
    for e in g['links']:
        shape(e,('a','b'),'link'); a,b=sorted((node(e['a']),node(e['b'])))
        if a==b: raise ValueError('Cannot link a post to itself.')
        links.add((a,b))
    for e in g['groups']:
        shape(e,('node','label'),'group'); groups[node(e['node'])]=string(e['label'],100,'group label')
    d['graph']={'links':[{'a':a,'b':b} for a,b in sorted(links)],'groups':[{'node':n,'label':l} for n,l in sorted(groups.items()) if l]}
    if len(json.dumps(d,ensure_ascii=False).encode())>2*1024*1024: raise ValueError('Public configuration exceeds 2 MiB.')
    return d

def read(repo):
    p=repo/PATH
    if p.is_symlink() or p.parent.is_symlink(): raise ValueError("Unsafe public configuration path.")
    return validate(repo,json.loads(p.read_text(encoding='utf-8-sig'))) if p.exists() else defaults()

def save(repo,value,uploads=None):
    p=repo/PATH
    if p.is_symlink() or p.parent.is_symlink(): raise ValueError("Unsafe public configuration path.")
    pending={}
    uploads=uploads or {}
    if isinstance(value,dict): value={**{k:defaults()[k] for k in ('names','klaus')},**value}
    shape(value,defaults(),'public studio')
    value=dict(value)
    d=defaults()
    for key in ('features','panels'):
        if isinstance(value[key],dict): value[key]={**{k:d[key][k] for k in NEW_FEATURES},**value[key]}
    shape(value['panels'],PANELS,'panels')
    for k in PANELS:
        if 'banner_'+k not in uploads: continue
        u=uploads['banner_'+k]; suffix=Path(u.name).suffix.lower()
        if suffix not in IMAGES or u.size>10*1024*1024: raise ValueError('Banner must be a raster image under 10 MiB.')
        data=u.read(10*1024*1024+1)
        good={'.png':data.startswith(b'\x89PNG\r\n\x1a\n'),'.jpg':data.startswith(b'\xff\xd8\xff'),'.jpeg':data.startswith(b'\xff\xd8\xff'),'.gif':data.startswith((b'GIF87a',b'GIF89a')),'.webp':data.startswith(b'RIFF') and data[8:12]==b'WEBP'}
        if len(data)>10*1024*1024 or not good[suffix]: raise ValueError('Invalid image signature or size.')
        rel='/assets/media/public-banners/'+k+'-'+hashlib.sha256(data).hexdigest()[:20]+suffix
        pending[rel]=data
        value['panels'][k]['image']=rel; value['panels'][k]['mode']='custom'
    result=validate(repo,value,pending)
    for path,data in pending.items():
        dst=(repo/path.lstrip('/')).resolve()
        if not dst.is_relative_to((repo/'assets/media').resolve()): raise ValueError('Unsafe banner destination.')
        atomic_write(dst,data)
    atomic_write(repo/PATH,(json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    return result
