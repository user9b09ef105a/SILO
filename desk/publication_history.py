"""Local publication ledger. Git is the immutable source; mutations only prepare a new release."""
import hashlib
import difflib
import json
import os
import re
import subprocess
import tempfile
import threading
from pathlib import Path

SHA = re.compile(r'[0-9a-f]{40,64}\Z')
CONFIG = {'_data/profile.json', '_data/public_access.json', 'assets/media/space/catalog.json'}
MAX_BLOB = 50 * 1024 * 1024
MAX_TEXT = 256 * 1024
LOCK = threading.RLock()


def git(repo, *args, limit=8*1024*1024):
    with tempfile.TemporaryFile() as f:
        p = subprocess.run(['git', '--no-optional-locks', '--literal-pathspecs', *args], cwd=repo, stdout=f, stderr=subprocess.PIPE, timeout=30)
        if p.returncode: raise ValueError('Git inspection failed: ' + p.stderr.decode('utf-8', 'replace')[:400])
        f.seek(0); b = f.read(limit+1)
    if len(b)>limit: raise ValueError('Git result exceeds inspection limit; use the local Git CLI for this release.')
    return b


def text(repo,*args,limit=8*1024*1024): return git(repo,*args,limit=limit).decode('utf-8','replace').strip()


def base(repo):
    return text(repo,'rev-parse','--verify','refs/remotes/origin/main')


def commit(repo, ref, tip):
    if not isinstance(ref,str) or not SHA.fullmatch(ref): raise ValueError('Select an exact release commit.')
    # Membership in first-parent history, not merely an arbitrary Git object or branch.
    if ref not in text(repo,'rev-list','--first-parent',tip).splitlines(): raise ValueError('Release is not in the last fetched main history.')
    return ref


def parent(repo, ref):
    parts=text(repo,'rev-list','--parents','-n','1',ref).split()
    return parts[1] if len(parts)>1 else None


def receipt(repo,ref):
    for p in (repo/'.silo/desk/publications'/f'{ref}.json',repo/'.silo/desk/release-last-publication.json'):
        try:
            if p.stat().st_size>32768: continue
            d=json.loads(p.read_text(encoding='utf-8-sig'))
            if d.get('commit')==ref and d.get('state') in ('merged','verified'):
                return {k:d.get(k) for k in ('state','at','pr','message','base','merged_at','verified_at')}
        except (OSError,ValueError,TypeError,AttributeError): pass
    return None


def ledger(repo,offset=0,limit=25,query=''):
    tip=base(repo); offset=int(offset); limit=int(limit)
    if offset<0 or not 1<=limit<=100: raise ValueError('Invalid page.')
    if not isinstance(query,str) or len(query)>200 or '\0' in query: raise ValueError('Invalid search.')
    filters=['--fixed-strings','--regexp-ignore-case','--grep='+query] if query else []
    raw=git(repo,'log','--first-parent',f'--skip={offset}',f'-{limit+1}','--format=%H%x1f%cI%x1f%s%x00',*filters,tip)
    rows=[]
    for rec in raw.decode('utf-8','replace').split('\0'):
        fields=rec.strip('\n').split('\x1f',2)
        if len(fields)!=3: continue
        ref,at,msg=fields; rows.append({'commit':ref,'at':at,'message':msg,'receipt':receipt(repo,ref)})
    return {'base':tip,'rows':rows[:limit],'next':offset+limit if len(rows)>limit else None}


def files(repo, ref, prev):
    args=['diff-tree','--no-commit-id','--no-renames','--raw','--no-abbrev','-r','-z']
    raw=git(repo,*args,*([prev,ref] if prev else ['--root',ref]))
    fields=raw.split(b'\0'); rows=[]
    for i in range(0,len(fields)-1,2):
        oldmode,newmode,oldoid,newoid,status=fields[i].decode('ascii').lstrip(':').split(); path=fields[i+1].decode('utf-8','strict')
        rows.append({'status':status,'path':path,'managed':managed(path) and oldmode in ('000000','100644','100755') and newmode in ('000000','100644','100755'),'before_blob':oldoid if oldmode!='000000' else None,'after_blob':newoid if newmode!='000000' else None})
    return rows


def managed(path):
    return isinstance(path,str) and (path in CONFIG or bool(re.fullmatch(r'_posts/[^/]+\.md',path)) or (path.startswith('assets/media/') and not path.endswith(('/.gitkeep','/catalog.json'))))


def safe_path(repo,path):
    if not isinstance(path,str) or not path or '\\' in path or ':' in path or '\x00' in path or any(p in ('','.','..') or p.startswith('.') for p in path.split('/')):
        raise ValueError('Unsafe publication path.')
    p=repo
    for part in path.split('/'):
        p=p/part
        if p.is_symlink(): raise ValueError('Symbolic links are not supported.')
    if not p.resolve().is_relative_to(repo.resolve()): raise ValueError('Path escapes repository.')
    return p


def blob(repo,ref,path,read=True):
    if not ref: return None
    raw=git(repo,'ls-tree','-z',ref,'--',path)
    if not raw: return None
    meta, name=raw.rstrip(b'\0').split(b'\t',1)
    mode,kind,oid=meta.decode('ascii').split()
    if name.decode('utf-8')!=path or kind!='blob' or mode not in ('100644','100755'): raise ValueError('Not a regular Git file.')
    size=int(text(repo,'cat-file','-s',oid))
    if not read: return {'oid':oid,'size':size}
    if size>MAX_BLOB: raise ValueError('File exceeds the 50 MiB history operation limit.')
    return git(repo,'cat-file','blob',oid,limit=MAX_BLOB)


def current(repo,path):
    p=safe_path(repo,path)
    if not p.exists(): return None
    if not p.is_file() or p.stat().st_size>MAX_BLOB: raise ValueError('Current file is not a supported regular file.')
    return p.read_bytes()


def token(value): return 'missing' if value is None else hashlib.sha256(value).hexdigest()


def display(value):
    if value is None: return {'exists':False,'text':None,'size':0}
    s=None
    if len(value)<=MAX_TEXT and b'\0' not in value:
        try: s=value.decode('utf-8-sig')
        except UnicodeDecodeError: pass
    return {'exists':True,'text':s,'size':len(value),'sha256':token(value)}


def detail(repo,ref,offset=0,manifest=False):
    tip=base(repo); ref=commit(repo,ref,tip); prev=parent(repo,ref); rows=files(repo,ref,prev)
    offset=int(offset)
    if offset<0: raise ValueError('Invalid page.')
    version=None
    try: version=json.loads(blob(repo,ref,'silo.version.json') or b'{}').get('version')
    except (ValueError,TypeError,AttributeError): pass
    return {'base':tip,'commit':ref,'tree':text(repo,'rev-parse',ref+'^{tree}'),'version':version,'parent':prev,'receipt':receipt(repo,ref),'total':len(rows),'can_reverse_release':bool(prev and rows and len(rows)<=500 and all(r['managed'] for r in rows)),'files':rows if manifest else rows[offset:offset+100],'next':None if manifest else offset+100 if offset+100<len(rows) else None}


def json_object(value):
    if value is None: return {}
    result=json.loads(value)
    if not isinstance(result,dict): raise ValueError('Historical configuration is not an object.')
    return result


def json_items(path,before,after):
    if path not in CONFIG: return []
    try: a=json_object(before); b=json_object(after)
    except (ValueError,UnicodeError): return []
    out=[]
    for k in sorted(set(a)|set(b)):
        x,y=a.get(k),b.get(k)
        if x==y and (k in a)==(k in b): continue
        if path.endswith('/catalog.json') and k in ('posts','categories','channels'):
            old={v['id']:v for v in x or []}; new={v['id']:v for v in y or []}
            for i in sorted(set(old)|set(new)):
                if old.get(i)!=new.get(i): out.append({'key':k,'id':i,'label':k+' / '+i})
        elif path=='_data/public_access.json' and (isinstance(x,dict) or isinstance(y,dict)):
            x=x or {}; y=y or {}
            for i in sorted(set(x)|set(y)):
                if x.get(i)!=y.get(i) or (i in x)!=(i in y): out.append({'key':k,'id':i,'label':k+' / '+i})
        elif k!='version': out.append({'key':k,'id':None,'label':k})
    return out


MISSING=object()


def item_value(path, data, item):
    obj=json_object(data); k=item['key']; i=item.get('id')
    if i is None: return obj.get(k,MISSING)
    if path.endswith('/catalog.json'):
        return next((r for r in obj.get(k,[]) if r['id']==i),MISSING)
    return obj.get(k,{}).get(i,MISSING)


def item_display(path,data,item):
    v=item_value(path,data,item)
    return display(None if v is MISSING else json.dumps(v,ensure_ascii=False,indent=2).encode())


def file_detail(repo,ref,path,selected_item=None):
    tip=base(repo); ref=commit(repo,ref,tip); prev=parent(repo,ref)
    if path not in {r['path'] for r in files(repo,ref,prev)}: raise ValueError('File is not part of this release.')
    old=blob(repo,prev,path); new=blob(repo,ref,path); live=blob(repo,tip,path)
    work=current(repo,path) if managed(path) else None
    a,b=display(old),display(new)
    patch=None
    if (old is None or a['text'] is not None) and (new is None or b['text'] is not None):
        patch=''.join(difflib.unified_diff((a['text'] or '').splitlines(True),(b['text'] or '').splitlines(True),fromfile='before/'+path,tofile='after/'+path))
        if len(patch)>MAX_TEXT: patch=patch[:MAX_TEXT]+'\n[Patch truncated; inspect exact Git commit.]'
    items=json_items(path,old,new)
    result={'commit':ref,'base':tip,'path':path,'managed':managed(path),'before':a,'after':b,'main':display(live),'working':display(work),'token':token(work),'patch':patch,'items':items,'can_revert':live==new and work==live,'can_restore':live in (old,new,None) and work==live,'changed_later':live!=new,'local_changed':managed(path) and work!=live}
    if work is not None and path.startswith('_posts/'):
        try: result['bundle']=owned_post_files(repo,path,work)
        except (ValueError,OSError,UnicodeError): result['bundle']=[]
    if selected_item is not None:
        selected_item=next((x for x in items if x['key']==selected_item.get('key') and x['id']==selected_item.get('id')),None)
        if selected_item is None: raise ValueError('Select a changed field or record.')
        result['item']={**selected_item,'before':item_display(path,old,selected_item),'after':item_display(path,new,selected_item),'main':item_display(path,live,selected_item),'working':item_display(path,work,selected_item)}
        if path.endswith('/catalog.json') and selected_item['key']=='posts':
            value=item_value(path,work,selected_item)
            result['item']['bundle']=[] if value is MISSING else ['assets/media/space/'+name for name in value.get('media',[])]
    return result


def validate_config(repo,path,data):
    v=json.loads(data)
    if path=='assets/media/space/catalog.json':
        from space_studio import validate
        validate(repo,v)
    elif path=='_data/public_access.json':
        from public_studio import validate
        validate(repo,v)
    elif path=='_data/profile.json':
        # Use the existing profile validation on a disposable directory; never write the real profile during validation.
        from profile_editor import save_profile
        with tempfile.TemporaryDirectory() as d:
            scratch=Path(d); (scratch/'_data').mkdir(); (scratch/'assets').symlink_to(repo/'assets',target_is_directory=True)
            (scratch/path).write_bytes(data)
            save_profile(scratch,v,{},MAX_BLOB)


def replace_item(path, old, new, work, live, item, direction):
    c=json_object(work); k=item['key']; i=item.get('id')
    src,dst=(new,old) if direction=='revert' else (old,new)
    if direction in ('replace_item','remove_record','remove_record_bundle'):
        # Explicit historical replacement or deletion is bound to the inspected current main value.
        if item_value(path,work,item)!=item_value(path,live,item): raise ValueError('This record has pending local edits. Resolve those first.')
    elif item_value(path,work,item)!=item_value(path,src,item):
        raise ValueError('This field or record was modified later. Inspect and choose explicit replacement, or use its editor.')
    target=MISSING if direction in ('remove_record','remove_record_bundle') else item_value(path,dst,item)
    if direction in ('remove_record','remove_record_bundle') and not (path.endswith('/catalog.json') and k=='posts' and i is not None): raise ValueError('Only individual Space posts can be removed here.')
    if i is None:
        if target is not MISSING: c[k]=target
        else: c.pop(k,None)
    elif path.endswith('/catalog.json'):
        rows=c.get(k)
        if not isinstance(rows,list): raise ValueError('Current collection is missing.')
        index=next((n for n,r in enumerate(rows) if r['id']==i),len(rows))
        if index<len(rows): rows.pop(index)
        if target is not MISSING: rows.insert(index,target)
    else:
        if not isinstance(c.get(k),dict): raise ValueError('Current setting group is missing.')
        if target is not MISSING: c[k][i]=target
        else: c[k].pop(i,None)
    return (json.dumps(c,ensure_ascii=False,indent=2)+'\n').encode()


def public_text_paths(repo):
    names=git(repo,'ls-files','--cached','--others','--exclude-standard','-z').split(b'\0')
    for raw in set(names):
        if not raw: continue
        rel=raw.decode('utf-8','strict')
        if rel.startswith(('_drafts/','.silo/','desk/','scripts/','docs/','.github/','.vscode/')) or rel.startswith('.') or '/.' in rel: continue
        if Path(rel).suffix.lower() in ('.md','.json','.yml','.yaml','.html','.js','.css','.xml','.txt','.svg'):
            yield rel


def check_media_deletions(repo,plan):
    deleted=[p for p,v in plan.items() if v is None and p.startswith('assets/media/')]
    if not deleted: return
    refs=set(public_text_paths(repo))|{p for p in plan if Path(p).suffix.lower() in ('.md','.json','.html')}
    for rel in refs:
        if rel in deleted: continue
        value=plan[rel] if rel in plan else current(repo,rel)
        if value is None: continue
        for path in deleted:
            # Names in Space are unique and stored without a path. Generic managed names like cover.png are not.
            needles=[path.encode()]
            if path.startswith('assets/media/space/') or not path.startswith('assets/media/content/'):
                needles.append(Path(path).name.encode())
            if any(n in value for n in needles): raise ValueError('Media '+path+' is still referenced by '+rel+'. Remove that reference first.')


def owned_post_files(repo,path,work):
    # The format is generated by core.build_front. Do not infer ownership for arbitrary user files.
    raw=work.decode('utf-8-sig').replace('\r\n','\n')
    if not raw.startswith('---\n') or '\n---\n' not in raw[4:]: return []
    front=raw[4:raw.index('\n---\n',4)]
    if not re.search(r'^desk_managed:\s*true\s*$',front,re.M): return []
    cid=re.search(r'^content_id:\s*["\']?([a-z0-9][a-z0-9-]*)["\']?\s*$',front,re.M)
    if not cid: return []
    folder='assets/media/content/'+cid.group(1)
    manifest=folder+'/media.json'
    if not re.search(r'^desk_media_manifest:\s*["\']?/'+re.escape(manifest)+r'["\']?\s*$',front,re.M): return []
    f=safe_path(repo,folder)
    if not safe_path(repo,manifest).is_file() or not f.is_dir(): return []
    out=[]
    for p in f.iterdir():
        if p.is_symlink() or not p.is_file(): raise ValueError('Unexpected managed media directory entry; inspect manually.')
        out.append(p.relative_to(repo).as_posix())
    return sorted(out)


def apply_plan(repo,tip,plan,expected,metadata):
    if not plan: raise ValueError('No changes needed.')
    if len(plan)>500 or sum(len(v or b'')+len(expected[p] or b'') for p,v in plan.items())>250*1024*1024: raise ValueError('History transaction exceeds 500 files or 250 MiB. Use smaller changes.')
    check_media_deletions(repo,plan)
    from uuid import uuid4
    from profile_editor import atomic_write
    backup=repo/'.silo/desk/history-backups'/uuid4().hex
    if any(p.is_symlink() for p in (repo/'.silo',repo/'.silo/desk',repo/'.silo/desk/history-backups')): raise ValueError('Unsafe private backup directory.')
    backup.mkdir(parents=True,exist_ok=False)
    for index,(path,before) in enumerate(expected.items()):
        if before is not None: atomic_write(backup/f'{index}.before',before)
    metadata={**metadata,'state':'prepared','files':[{'path':p,'before':token(expected[p]),'after':token(v),'backup':f'{i}.before' if expected[p] is not None else None} for i,(p,v) in enumerate(plan.items())]}
    atomic_write(backup/'action.json',json.dumps(metadata,ensure_ascii=False,indent=2).encode())
    if base(repo)!=tip or text(repo,'rev-parse','HEAD')!=tip or any(current(repo,p)!=v for p,v in expected.items()): raise ValueError('Source changed during preparation; no action applied.')
    applied=[]
    try:
        for path,value in plan.items():
            p=safe_path(repo,path)
            if value is None: p.unlink()
            else: atomic_write(p,value)
            applied.append(path)
        # Validate against the complete proposed workspace, including restored media.
        for path,value in plan.items():
            if path in CONFIG:
                if value is None: raise ValueError('Required configuration cannot be deleted.')
                validate_config(repo,path,value)
    except Exception as exc:
        failures=[]
        for path in reversed(applied):
            try:
                p=safe_path(repo,path); before=expected[path]
                if current(repo,path)!=plan[path]: raise ValueError('Unexpected concurrent modification')
                if before is None: p.unlink(missing_ok=True)
                else: atomic_write(p,before)
            except Exception: failures.append(path)
        metadata['state']='recovery_required' if failures else 'rolled_back'
        metadata['failed_restore']=failures
        atomic_write(backup/'action.json',json.dumps(metadata,ensure_ascii=False,indent=2).encode())
        if failures: raise ValueError('History action failed and needs manual recovery from '+str(backup)+': '+', '.join(failures)) from exc
        raise
    metadata['state']='applied'
    atomic_write(backup/'action.json',json.dumps(metadata,ensure_ascii=False,indent=2).encode())
    return {'ok':True,'paths':list(plan),'pending':True,'backup':backup.name}


def prepare(repo,req):
    """Prepare reviewed local data changes; never stage, commit, push or rewrite Git."""
    with LOCK:
        tip=base(repo)
        if req.get('base')!=tip or text(repo,'branch','--show-current')!='main' or text(repo,'rev-parse','HEAD')!=tip: raise ValueError('Synchronize local main with fetched main before changing history.')
        if text(repo,'diff','--cached','--name-only'): raise ValueError('Unstage existing changes first.')
        ref=commit(repo,req.get('commit'),tip); prev=parent(repo,ref); action=req.get('action'); path=req.get('path'); item=req.get('item')
        rows=files(repo,ref,prev)
        if action=='revert_release':
            if req.get('confirm')!='REVERSE RELEASE': raise ValueError('Type REVERSE RELEASE to continue.')
            if not prev or not rows or len(rows)>500 or not all(r['managed'] for r in rows): raise ValueError('Only non-initial, data-only releases of up to 500 files can be reversed together. Use individual controls.')
            plan={}; expected={}
            for row in rows:
                p=row['path']; live=blob(repo,tip,p); after=blob(repo,ref,p); before=blob(repo,prev,p); work=current(repo,p)
                if live!=after or work!=live: raise ValueError('Later or pending changes conflict at '+p+'. Use individual controls.')
                if p in CONFIG and before is None: raise ValueError('Cannot remove a required configuration.')
                if before!=work: plan[p]=before; expected[p]=work
            return apply_plan(repo,tip,plan,expected,{'release':ref,'base':tip,'action':action})
        if not managed(path) or path not in {r['path'] for r in rows if r['managed']}: raise ValueError('Only published owner data files can be changed here; source code is inspect-only.')
        work=current(repo,path)
        if token(work)!=req.get('token'): raise ValueError('File changed since inspection. Refresh first.')
        live=blob(repo,tip,path); old=blob(repo,prev,path); new=blob(repo,ref,path)
        if item is None and work!=live: raise ValueError('This file has pending local changes. Publish or resolve them before another whole-file history action.')
        if item is not None:
            if action not in ('revert','restore','replace_item','remove_record','remove_record_bundle') or item not in json_items(path,old,new): raise ValueError('Select a valid changed field or record.')
            word={'replace_item':'REPLACE WITH HISTORY','remove_record':'REMOVE FROM SITE','remove_record_bundle':'REMOVE FROM SITE'}.get(action,'PREPARE CHANGE')
            if req.get('confirm')!=word: raise ValueError('Type '+word+' to continue.')
            if work is None: raise ValueError('Current configuration is missing.')
            result=replace_item(path,old,new,work,live,item,action)
        elif action in ('revert','restore','replace'):
            word='REPLACE WITH HISTORY' if action=='replace' else 'PREPARE CHANGE'
            if req.get('confirm')!=word: raise ValueError('Type '+word+' to continue.')
            if action=='revert':
                if live!=new: raise ValueError('Later changes exist. Revert would overwrite them; use the editor or select an unchanged field.')
                result=old
            else:
                if action=='restore' and live not in (old,new,None): raise ValueError('Later changes exist. Inspect and explicitly replace or merge in the editor.')
                if action=='replace' and new is None: raise ValueError('Selected version is absent. Use the removal action.')
                result=new
        elif action in ('remove','remove_bundle'):
            if req.get('confirm')!='REMOVE FROM SITE': raise ValueError('Type REMOVE FROM SITE to continue.')
            if path in CONFIG: raise ValueError('Do not delete configuration files; remove individual entries in their studio.')
            if work is None: raise ValueError('File is already absent.')
            result=None
        else: raise ValueError('Unknown history action.')
        if path in CONFIG and result is None: raise ValueError('Required configuration cannot be deleted.')
        if result==work: raise ValueError('No change needed.')
        plan={path:result}; expected={path:work}
        if action=='remove_bundle':
            if not path.startswith('_posts/'): raise ValueError('Bundle removal is only available for Desk-managed knowledge posts.')
            media=owned_post_files(repo,path,work)
            if not media: raise ValueError('No exclusively managed attachment bundle was found. Remove the post alone and inspect media separately.')
            for p in media:
                v=current(repo,p)
                if v is None or v!=blob(repo,tip,p): raise ValueError('Attachment has local changes or is not in fetched main: '+p)
                plan[p]=None; expected[p]=v
        if action=='remove_record_bundle':
            record=item_value(path,work,item)
            if record is MISSING: raise ValueError('Space post is already absent.')
            from space_studio import media_name
            for name in record.get('media',[]):
                p='assets/media/space/'+media_name(name)
                v=current(repo,p)
                if v is None or v!=blob(repo,tip,p): raise ValueError('Attachment has local changes or is not in fetched main: '+p)
                plan[p]=None; expected[p]=v
        return apply_plan(repo,tip,plan,expected,{'release':ref,'base':tip,'action':action,'item':item})
