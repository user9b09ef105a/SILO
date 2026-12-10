"""Portable state packages: no Git history, no live restore, no remote mutation.
Run on a stopped checkout for a coherent snapshot. Packages are private data.
"""
import argparse, hashlib, json, os, re, stat, subprocess, tempfile, zipfile, shutil
from pathlib import Path
from contextlib import ExitStack
from datetime import datetime, timezone

SCHEMA='silo-state/v1'
GROUPS=('source','published','drafts','media','profile','website')
MAX_FILE=100*1024**2
MAX_TOTAL=4*1024**3
MAX_FILES=30000
REQUIRED={'silo.version.json','silo.ownership.json','_config.yml','_data/profile.json','_data/public_access.json','.gitignore','scripts/setup-github.ps1'}
BLOCKED={'.git','.silo','.ssh','_site','private-vault','approved-vault','silo-records','silo-backups','silo-workspace','silo-ip','node_modules','__pycache__','vendor','.jekyll-cache','.bundle','silo-dev','silo-stage','silo-test'}

def valid(path):
    if not isinstance(path,str) or not path or len(path)>512 or '\\' in path or any(c in path for c in ':<>"|?*') or any(ord(c)<32 for c in path): raise ValueError('Unsafe path')
    parts=path.split('/')
    if any(not x or x in ('.','..') or x.endswith(('.', ' ')) or x.casefold() in BLOCKED or re.match(r'^(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\.|$)',x,re.I) for x in parts): raise ValueError('Unsafe path: '+path)
    if any(x.lower().startswith('.env') or x.lower() in ('id_rsa','id_ed25519','credentials.json') for x in parts) or re.search(r'\.(pem|key|p12|pfx|sqlite3?|db|log|bak|pyc)$',path,re.I): raise ValueError('Excluded private/runtime path: '+path)
    if re.match(r'assets/silo-.*-preview/',path): raise ValueError('Excluded preview path')
    return path

def check_collisions(paths):
    seen={}; files={p.casefold() for p in paths}
    for p in paths:
        parts=p.split('/')
        for i in range(1,len(parts)+1):
            name='/'.join(parts[:i]);key=name.casefold()
            if key in seen and seen[key]!=name:raise ValueError('Case collision: '+name)
            seen[key]=name
            if i<len(parts) and key in files:raise ValueError('File/directory collision: '+name)

def group(p):
    if p.startswith('_posts/'):return 'published'
    if p.startswith('_drafts/') and p!='_drafts/.gitkeep':return 'drafts'
    if p.startswith('assets/media/') and p!='assets/media/.gitkeep':return 'media'
    if p=='_data/profile.json':return 'profile'
    if p=='_data/public_access.json':return 'website'
    return 'source'

def git(repo,*args):
    return subprocess.check_output(['git','--no-optional-locks','-c','safe.directory='+str(repo),'-C',str(repo),*args],stderr=subprocess.PIPE)

def regular(repo,p):
    valid(p); target=repo/p
    for part in [target,*target.parents]:
        if part==repo:break
        if part.is_symlink() or getattr(part.lstat(),'st_file_attributes',0)&1024:raise ValueError('Link/reparse point: '+p)
    if not target.is_file():raise ValueError('Not a regular file: '+p)
    return target

def inventory(repo, include_drafts=False, include_local=False):
    repo=Path(repo).resolve()
    tracked=git(repo,'ls-files','-z','--stage').split(b'\0'); paths=set()
    for row in tracked:
        if not row:continue
        meta,name=row.split(b'\t',1); mode,_,stage=meta.split()
        if mode not in (b'100644',b'100755') or stage!=b'0':raise ValueError('Unsupported Git index entry')
        p=name.decode('utf-8');valid(p);paths.add(p)
    if not include_local and git(repo,'status','--porcelain','--untracked-files=normal'):raise ValueError('Clean Git worktree required; use --local-data explicitly for managed local edits.')
    if include_local:
        # Only managed data can be dirty; source must match HEAD.
        changed=git(repo,'diff','--name-only','-z','HEAD').decode().split('\0')
        if any(group(p)=='source' for p in changed if p):raise ValueError('Commit/review source changes first.')
        for prefix in ('_posts','assets/media'):
            folder=repo/prefix
            if folder.exists():
                for f in folder.rglob('*'):
                    if f.is_symlink():raise ValueError('Symlink in managed data')
                    if f.is_file():paths.add(f.relative_to(repo).as_posix())
    if include_drafts:
        for f in (repo/'_drafts').rglob('*'):
            if f.is_symlink():raise ValueError('Symlink in drafts')
            if f.is_file():paths.add(f.relative_to(repo).as_posix())
    paths={p for p in paths if include_drafts or group(p)!='drafts'}
    if include_local:paths={p for p in paths if (repo/p).exists() or group(p)=='source'}
    if not REQUIRED<=paths:raise ValueError('Required platform files missing')
    check_collisions(paths)
    return sorted(paths)

def digest(data):return hashlib.sha256(data).hexdigest()
def snapshot(repo,dest,include_drafts=False,include_local=False):
    repo=Path(repo).resolve();dest=Path(dest)
    if dest.is_symlink():raise ValueError('Destination is a link')
    dest=dest.resolve()
    if dest.is_relative_to(repo):raise ValueError('State package must live outside source checkout.')
    if dest.exists():raise FileExistsError(dest)
    paths=inventory(repo,include_drafts,include_local); revision=git(repo,'rev-parse','HEAD').decode().strip(); entries=[];total=0;seen=set();file_stats={}
    dest.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=dest.parent,suffix='.tmp');os.close(fd)
    try:
        with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as z:
            for p in paths:
                if p.casefold() in seen:raise ValueError('Case collision: '+p)
                seen.add(p.casefold());f=regular(repo,p)
                if f.stat().st_size>MAX_FILE:raise ValueError('File exceeds limit: '+p)
                before=f.stat();data=f.read_bytes();after=f.stat();file_stats[p]=(before.st_size,before.st_mtime_ns)
                if (after.st_size,after.st_mtime_ns)!=file_stats[p]:raise ValueError('File changed during export: '+p)
                total+=len(data)
                if total>MAX_TOTAL or len(entries)>=MAX_FILES:raise ValueError('Package exceeds limits')
                z.writestr('files/'+p,data);entries.append({'path':p,'group':group(p),'bytes':len(data),'sha256':digest(data)})
            manifest={'schema':SCHEMA,'created_utc':datetime.now(timezone.utc).isoformat(),'version':json.loads((repo/'silo.version.json').read_text(encoding='utf-8-sig'))['version'],'revision':revision,'local_data':include_local,'drafts_included':include_drafts,'files':entries}
            z.writestr('manifest.json',json.dumps(manifest,ensure_ascii=False,indent=2))
        if git(repo,'rev-parse','HEAD').decode().strip()!=revision or inventory(repo,include_drafts,include_local)!=paths:raise ValueError('Repository changed during export')
        for p,stamp in file_stats.items():
            current=regular(repo,p).stat()
            if (current.st_size,current.st_mtime_ns)!=stamp:raise ValueError('File changed during export: '+p)
        verify(tmp)
        if dest.exists():raise FileExistsError(dest)
        os.rename(tmp,dest)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
    return manifest

def verify(package):
    if Path(package).is_symlink() or not Path(package).is_file():raise ValueError('Package must be a regular file')
    with zipfile.ZipFile(package) as z:
        infos=z.infolist();names=[i.filename for i in infos]
        if len(infos)>MAX_FILES+1 or len(names)!=len(set(names)) or 'manifest.json' not in names:raise ValueError('Invalid ZIP inventory')
        if z.getinfo('manifest.json').file_size>16*1024**2:raise ValueError('Manifest too large')
        m=json.loads(z.read('manifest.json'))
        if m.get('schema')!=SCHEMA or not isinstance(m.get('files'),list):raise ValueError('Unknown schema')
        total=0;seen=set();expected={'manifest.json'};paths=set()
        for e in m['files']:
            p=valid(e['path']);key=p.casefold()
            if key in seen or e['group']!=group(p):raise ValueError('Invalid entry: '+p)
            seen.add(key);paths.add(p);name='files/'+p;expected.add(name);info=z.getinfo(name)
            if info.is_dir() or stat.S_ISLNK(info.external_attr>>16) or info.file_size!=e['bytes'] or info.file_size>MAX_FILE:raise ValueError('Invalid size/type: '+p)
            total+=info.file_size
            if total>MAX_TOTAL:raise ValueError('Package too large')
            if digest(z.read(name))!=e['sha256']:raise ValueError('Hash mismatch: '+p)
        if set(names)!=expected or not REQUIRED<=paths:raise ValueError('Unexpected/missing package files')
        check_collisions(paths)
        return m

def compare(a,b):
    aa={e['path']:e['sha256'] for e in verify(a)['files']};bb={e['path']:e['sha256'] for e in verify(b)['files']}
    return {'added':sorted(bb.keys()-aa.keys()),'removed':sorted(aa.keys()-bb.keys()),'changed':sorted(p for p in aa.keys()&bb.keys() if aa[p]!=bb[p])}

def prepare(package,dest,groups=GROUPS,base=None,baseline=False,exclude=()):
    """Restore to NEW directory. Optional base supplies all nonselected groups."""
    dest=Path(dest)
    if dest.is_symlink():raise ValueError('Destination is a link')
    dest=dest.resolve();m=verify(package);chosen=set(groups)
    if not chosen<=set(GROUPS):raise ValueError('Unknown group')
    if dest.exists():raise FileExistsError(dest)
    if baseline:chosen.discard('drafts')
    sources={e['path']:(package,e) for e in m['files'] if e['group'] in chosen}
    if base:
        for e in verify(base)['files']:
            if e['group'] not in chosen and not (baseline and e['group']=='drafts'):sources[e['path']]=(base,e)
    for p in exclude:
        valid(p)
        if p not in sources:raise ValueError('Exclusion not found: '+p)
        del sources[p]
    if not REQUIRED<=sources.keys():raise ValueError('Restore lacks required platform files; supply a full base package.')
    check_collisions(sources)
    dest.parent.mkdir(parents=True,exist_ok=True);temp=Path(tempfile.mkdtemp(prefix='.silo-restore-',dir=dest.parent))
    try:
        with ExitStack() as stack:
            archives={a:stack.enter_context(zipfile.ZipFile(a)) for a in {a for a,_ in sources.values()}}
            for p,(archive,e) in sorted(sources.items()):
                target=temp/p;target.parent.mkdir(parents=True,exist_ok=True)
                info=archives[archive].getinfo('files/'+p)
                if info.file_size!=e['bytes'] or info.file_size>MAX_FILE:raise ValueError('Package changed during restore')
                data=archives[archive].read(info)
                if digest(data)!=e['sha256']:raise ValueError('Package changed during restore')
                target.write_bytes(data)
        for folder in ('_posts','_drafts','assets/media'):(temp/folder).mkdir(parents=True,exist_ok=True)
        if dest.exists():raise FileExistsError(dest)
        os.rename(temp,dest)
    finally:
        if temp.exists():shutil.rmtree(temp)
    return {'destination':str(dest),'files':len(sources),'baseline':baseline,'excluded':list(exclude),'groups':sorted(chosen),'warning':'Review all content and validate before publication; no remote or live checkout changed.'}

def exposure(repo):
    paths=inventory(repo,False,True);media=[p for p in paths if group(p)=='media']; refs=[]
    for p in paths:
        if p.endswith(('.md','.html','.json','.yml','.yaml','.js','.css','.xml')) and group(p)!='media':
            f=regular(Path(repo),p)
            if f.stat().st_size<5*1024**2:refs.append(f.read_text(encoding='utf-8',errors='replace'))
    text='\n'.join(refs)
    return {'files':len(paths),'media_count':len(media),'possible_unused':[p for p in media if p not in text and Path(p).name not in text],'warning':'Heuristic only; dynamic references, drafts, remote history and external copies are not proven absent. Never auto-delete.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True)
    a=sub.add_parser('export');a.add_argument('repo');a.add_argument('package');a.add_argument('--drafts',action='store_true');a.add_argument('--local-data',action='store_true')
    a=sub.add_parser('verify');a.add_argument('package')
    a=sub.add_parser('compare');a.add_argument('first');a.add_argument('second')
    for cmd in ('restore','baseline'):
        a=sub.add_parser(cmd);a.add_argument('package');a.add_argument('destination');a.add_argument('--base');a.add_argument('--groups',nargs='+',choices=GROUPS,default=list(GROUPS));a.add_argument('--exclude',action='append',default=[])
    a=sub.add_parser('exposure');a.add_argument('repo')
    args=p.parse_args();action=args.action
    if action=='export':result=snapshot(args.repo,args.package,args.drafts,args.local_data);result={k:v for k,v in result.items() if k!='files'}|{'count':len(result['files'])}
    elif action=='verify':result=verify(args.package)
    elif action=='compare':result=compare(args.first,args.second)
    elif action=='exposure':result=exposure(Path(args.repo).resolve())
    else:result=prepare(args.package,args.destination,args.groups,args.base,action=='baseline',args.exclude)
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
