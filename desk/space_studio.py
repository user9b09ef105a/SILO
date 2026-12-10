"""Local owner-only Space catalog. No visitor write endpoint or external fetch."""
import hashlib
import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from profile_editor import atomic_write

ROOT = Path('assets/media/space')
CATALOG = 'catalog.json'
ID = re.compile(r'[a-z0-9][a-z0-9-]{0,63}\Z')
MEDIA = {'.png':'image','.jpg':'image','.jpeg':'image','.webp':'image','.gif':'image','.mp4':'video','.webm':'video','.mp3':'audio','.ogg':'audio','.wav':'audio','.m4a':'audio','.pdf':'document'}
KINDS = ('statement','text','image','video','audio','document','link','mixed')
MAX_BYTES = 20*1024*1024
MAX_MEDIA_BYTES = 500*1024*1024
MAX_MEDIA_FILES = 2000


def defaults():
    groups=[('thoughts','Perspectives','دیدگاه‌ها'),('engineering','Engineering','مهندسی'),('security','Security','امنیت'),('research','Research & Intelligence','پژوهش و تحلیل'),('strategy','Strategy & Leadership','راهبرد و رهبری'),('discovery','Resources','منابع')]
    channels=[('statements','thoughts','Statements','گزاره‌ها','statement'),('notes','thoughts','Field Notes','یادداشت‌ها','text'),('perspectives','thoughts','Perspectives','دیدگاه‌ها','any'),('systems','engineering','Systems & Architecture','سامانه‌ها و معماری','any'),('implementation','engineering','Implementation','پیاده‌سازی','any'),('security-research','security','Security Research','پژوهش امنیت','any'),('operations','security','Operations & Resilience','عملیات و تاب‌آوری','any'),('findings','research','Findings','یافته‌ها','any'),('experiments','research','Experiments','آزمایش‌ها','any'),('leadership','strategy','Leadership','رهبری','any'),('consulting','strategy','Consulting','مشاوره','any'),('resources','discovery','Resources','منابع','any'),('collections','discovery','Curated Collections','مجموعه‌ها','any'),('references','discovery','References','ارجاعات','link')]
    return {'version':1,'categories':[dict(id=i,en=e,fa=f,visible=True) for i,e,f in groups], 'channels':[dict(id=i,category=c,en=e,fa=f,kind=k,visible=True) for i,c,e,f,k in channels], 'posts':[]}


def root(repo):
    repo=Path(repo).resolve(); p=repo/ROOT
    for part in (repo/'assets',repo/'assets/media',p):
        if part.is_symlink(): raise ValueError('Unsafe Space directory.')
    return p


def shape(x,keys):
    if not isinstance(x,dict) or set(x)!=set(keys.split()): raise ValueError('Unexpected Space record fields.')
    return x


def txt(x,n,required=False):
    if not isinstance(x,str) or len(x)>n or (required and not x.strip()) or '\x00' in x: raise ValueError('Invalid or excessively long Space text.')
    return x


def ident(x):
    if not isinstance(x,str) or not ID.fullmatch(x): raise ValueError('Use a lowercase Latin ID with letters, digits and hyphens.')
    return x


def flag(x):
    if type(x) is not bool: raise ValueError('Invalid visibility or pin flag.')


def link(x):
    txt(x,1500)
    if not x: return x
    if any(c.isspace() or ord(c)<32 for c in x) or '\\' in x: raise ValueError('Invalid link.')
    if x.startswith('/'):
        if x.startswith('//') or '%' in x or '?' in x or any(s.startswith(('.', '_')) for s in x.split('#')[0].split('/') if s) or x.split('/')[1].lower() in {'desk','desk-preview','scripts','private-vault','approved-vault','docs','vendor','silobot','relay'}: raise ValueError('Use a public SILO-relative path.')
        if x.startswith('/assets/') and not x.startswith(('/assets/media/','/assets/brand/')): raise ValueError('Use public media or artwork paths only.')
        if not re.fullmatch(r'/[A-Za-z0-9/_.,~-]*(?:#[A-Za-z0-9_.~-]+)?',x): raise ValueError('Invalid internal link.')
    else:
        u=urlsplit(x)
        if u.scheme!='https' or not u.hostname or u.username or u.password: raise ValueError('External links must use HTTPS.')
    return x


def media_name(x):
    if not isinstance(x,str) or not re.fullmatch(r'[a-f0-9]{32}\.[a-z0-9]+',x) or Path(x).suffix not in MEDIA: raise ValueError('Invalid Space media name.')
    return x


def validate(repo,v,pending=()):
    shape(v,'version categories channels posts')
    if type(v['version']) is not int or v['version']!=1: raise ValueError('Unsupported Space catalog.')
    for key,cap in [('categories',40),('channels',150),('posts',5000)]:
        if not isinstance(v[key],list) or len(v[key])>cap: raise ValueError('Space catalog limit exceeded.')
    cats={}; chans={}; posts=set(); p=root(repo)
    for c in v['categories']:
        shape(c,'id en fa visible'); i=ident(c['id']); txt(c['en'],80,True); txt(c['fa'],80); flag(c['visible'])
        if i in cats: raise ValueError('Duplicate category.')
        cats[i]=c
    for c in v['channels']:
        shape(c,'id category en fa kind visible'); i=ident(c['id']); txt(c['en'],80,True); txt(c['fa'],80); flag(c['visible'])
        if i in chans or c['category'] not in cats or c['kind'] not in ('any',*KINDS): raise ValueError('Invalid or duplicate channel.')
        chans[i]=c
    for a in v['posts']:
        shape(a,'id channel kind title body lang tags date pinned media url link_title link_description')
        i=ident(a['id']); c=chans.get(a['channel']); k=a['kind']
        if i in posts or not c or k not in KINDS or c['kind'] not in ('any',k): raise ValueError('Invalid post or channel format.')
        posts.add(i); txt(a['title'],180); txt(a['body'],500 if k=='statement' else 12000); flag(a['pinned'])
        if a['lang'] not in ('en','fa','both'): raise ValueError('Invalid language.')
        if not isinstance(a['date'],str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z',a['date']): raise ValueError('Use UTC publication timestamp.')
        try: datetime.strptime(a['date'],'%Y-%m-%dT%H:%M:%SZ')
        except (ValueError,TypeError): raise ValueError('Use UTC publication timestamp.')
        if not isinstance(a['tags'],list) or len(a['tags'])>20: raise ValueError('Maximum 20 tags.')
        for t in a['tags']: txt(t,60,True)
        if not isinstance(a['media'],list) or len(a['media'])>8 or len(set(a['media']))!=len(a['media']): raise ValueError('Maximum eight distinct attachments.')
        types=[]
        for name in a['media']:
            media_name(name); types.append(MEDIA[Path(name).suffix]); f=p/name
            if name not in pending and (f.is_symlink() or not f.is_file()): raise ValueError('Missing Space attachment: '+name)
        link(a['url']); txt(a['link_title'],180); txt(a['link_description'],600)
        if k in ('statement','text') and (types or a['url'] or not a['body'].strip()): raise ValueError('Text channels require text only.')
        if k in ('image','video','audio','document') and (not types or any(t!=k for t in types) or a['url']): raise ValueError('Media does not match the channel format.')
        if k=='link' and (not a['url'] or any(t!='image' for t in types)): raise ValueError('Reference requires a URL and optional image preview.')
        if not (a['title'].strip() or a['body'].strip() or types or a['url']): raise ValueError('Empty post.')
    if len(json.dumps(v,ensure_ascii=False).encode())>8*1024*1024: raise ValueError('Catalog exceeds 8 MiB.')
    return v


def read(repo):
    p=root(repo)/CATALOG
    if p.is_symlink(): raise ValueError('Unsafe Space catalog.')
    if not p.exists(): return defaults()
    if p.stat().st_size>8*1024*1024: raise ValueError('Catalog exceeds 8 MiB.')
    return validate(repo,json.loads(p.read_text(encoding='utf-8-sig')))


def revision(v):
    return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()


def result(repo):
    v=read(repo); p=root(repo)
    files=[]
    if p.exists():
        for f in sorted(p.iterdir()):
            if f.name in (CATALOG,'.gitkeep'): continue
            media_name(f.name)
            if f.is_symlink() or not f.is_file(): raise ValueError('Unexpected Space media entry.')
            size=f.stat().st_size
            if not 0<size<=MAX_BYTES: raise ValueError('Space media exceeds size limit.')
            with f.open('rb') as stream:
                if not signature(f.suffix,stream.read(32)): raise ValueError('Invalid Space media header: '+f.name)
            files.append({'name':f.name,'bytes':size,'kind':MEDIA[f.suffix]})
    if len(files)>MAX_MEDIA_FILES or sum(x['bytes'] for x in files)>MAX_MEDIA_BYTES: raise ValueError('Space media library exceeds its configured capacity.')
    return {'catalog':v,'revision':revision(v),'files':files}


def signature(ext,d):
    return {'.png':d.startswith(b'\x89PNG\r\n\x1a\n'),'.jpg':d.startswith(b'\xff\xd8\xff'),'.jpeg':d.startswith(b'\xff\xd8\xff'),'.gif':d[:6] in (b'GIF87a',b'GIF89a'),'.webp':d[:4]==b'RIFF' and d[8:12]==b'WEBP','.wav':d[:4]==b'RIFF' and d[8:12]==b'WAVE','.mp3':d.startswith(b'ID3') or (len(d)>3 and d[0]==255 and d[1]&224==224),'.ogg':d.startswith(b'OggS'),'.mp4':d[4:8]==b'ftyp','.m4a':d[4:8]==b'ftyp','.webm':d.startswith(b'\x1a\x45\xdf\xa3'),'.pdf':d.startswith(b'%PDF-')}.get(ext,False)


def upload(repo,file):
    ext=Path(file.name).suffix.lower()
    if ext not in MEDIA or not 0<file.size<=MAX_BYTES: raise ValueError('Unsupported media or file exceeds 20 MiB.')
    d=file.read(MAX_BYTES+1)
    if not 0<len(d)<=MAX_BYTES or not signature(ext,d): raise ValueError('Unrecognized media header.')
    existing=result(repo)['files']
    if len(existing)>=MAX_MEDIA_FILES or sum(x['bytes'] for x in existing)+len(d)>MAX_MEDIA_BYTES: raise ValueError('Space media library capacity reached.')
    p=root(repo); name=uuid.uuid4().hex+ext
    atomic_write(p/name,d)
    response=result(repo); response['uploaded']=name
    return response


def save(repo,v,expected):
    current=result(repo)
    if current['revision']!=expected: raise ValueError('Catalog changed in another window. Reload before saving.')
    validate(repo,v)
    atomic_write(root(repo)/CATALOG,(json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
    return result(repo)


def remove_media(repo,name):
    result(repo)
    media_name(name)
    if any(name in p['media'] for p in read(repo)['posts']): raise ValueError('Remove attachment from all posts first.')
    f=root(repo)/name
    if f.is_symlink() or not f.is_file(): raise ValueError('Media not found.')
    f.unlink(); return result(repo)
