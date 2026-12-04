"""Private, byte-exact local-save journal. Never stages, commits or pushes files.

All Desk mutations and host job claims use the same cross-process lock. The journal
stores content-addressed blobs outside the public source; restore checks both Git
revision and exact file bytes before writing. External editors must remain idle.
"""
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import os
import re
import subprocess
import tempfile
import uuid
import fcntl

MAX_RECORDS = 100
MAX_FILE = 64 * 1024 * 1024
MAX_STORE = 2 * 1024**3
MAX_FILES = 20000
ID = re.compile(r'[a-f0-9]{32}\Z')
HASH = re.compile(r'[a-f0-9]{64}\Z')
ROOTS = {
    'identity': ('_data/profile.json', 'assets/media/profile'),
    'website': ('_data/public_access.json', 'assets/media/public-banners'),
    'audio': ('assets/media/soundtrack',),
    'space': ('assets/media/space',),
    'content': ('_posts', '_drafts', 'assets/media/content', 'assets/silo-desk-preview/drafts'),
    'history': ('_data/profile.json', '_data/public_access.json', '_posts', 'assets/media'),
}
ALL_ROOTS = set(r for roots in ROOTS.values() for r in roots)


def now():
    return datetime.now(timezone.utc).isoformat()


def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix='.silo-write-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)


@contextmanager
def lock(data, blocking=True):
    data = Path(data)
    data.mkdir(parents=True, exist_ok=True)
    with (data/'local-changes.lock').open('a') as f:
        fcntl.flock(f, fcntl.LOCK_EX | (0 if blocking else fcntl.LOCK_NB))
        try: yield
        finally: fcntl.flock(f, fcntl.LOCK_UN)


def git(repo, *args, missing=False):
    p = subprocess.run(['git', '--no-optional-locks', '--literal-pathspecs', *args], cwd=repo,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
    if p.returncode:
        if missing and p.returncode in (1, 128): return ''
        raise ValueError('Git inspection failed: ' + p.stderr.decode('utf-8','replace')[:300])
    return p.stdout.decode('utf-8','strict').strip()


def revision(repo):
    # Missing refs are supported for pre-initialization private authoring, but an
    # inaccessible existing repository is not silently treated as an empty one.
    if not (repo/'.git').exists(): return {'head':'', 'remote':'', 'branch':'', 'origin':''}
    git(repo,'rev-parse','--is-inside-work-tree')
    return {'head':git(repo,'rev-parse','--verify','HEAD',missing=True),
            'remote':git(repo,'rev-parse','--verify','refs/remotes/origin/main',missing=True),
            'branch':git(repo,'symbolic-ref','--quiet','HEAD',missing=True),
            'origin':hashlib.sha256(git(repo,'config','--get','remote.origin.url',missing=True).encode()).hexdigest()}


def resolve(repo, data, key):
    # The journal is not a general filesystem write API. Only paths generated
    # by its own scoped scans and validated here can be restored.
    if not isinstance(key,str) or '\\' in key or '\0' in key or ':' in key:
        raise ValueError('Unsafe journal path.')
    parts = key.split('/')
    if any(p in ('','.','..') or p.startswith('.') for p in parts):
        raise ValueError('Unsafe journal path.')
    if parts[0]=='repo':
        root=repo; rel='/'.join(parts[1:]); tail=parts[1:]
        if not any(rel==r or rel.startswith(r+'/') for r in ALL_ROOTS):
            raise ValueError('Path is outside owner data.')
        if rel.startswith('_drafts/silo-desk-preview-'): raise ValueError('Transient preview is not journaled.')
    elif parts[0]=='session' and len(parts)>=3 and ID.fullmatch(parts[1]):
        root=data/'sessions'; tail=parts[1:]
        if not (len(parts)==3 and parts[2]=='session.json' or len(parts)==4 and parts[2]=='uploads'):
            raise ValueError('Invalid private session path.')
    else: raise ValueError('Unknown journal path.')
    if root.is_symlink(): raise ValueError('Unsafe journal root.')
    p=root
    for part in tail:
        p=p/part
        if p.is_symlink(): raise ValueError('Symbolic links are not supported: '+key)
    if not p.resolve().is_relative_to(root.resolve()): raise ValueError('Unsafe journal path.')
    return p


def file_hash(path):
    if not path.exists(): return None
    if not path.is_file() or path.is_symlink() or path.stat().st_size>MAX_FILE:
        raise ValueError('Unsupported local file: '+path.name)
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
    return h.hexdigest()


def payload(path, key):
    if not path.exists(): return None
    if not path.is_file() or path.is_symlink() or path.stat().st_size>MAX_FILE:
        raise ValueError('Unsupported local file: '+path.name)
    raw=path.read_bytes()
    if key.startswith('session/') and key.endswith('/session.json'):
        # Preview readiness and autosave timestamps are not author changes.
        value=json.loads(raw.decode('utf-8'))
        value.pop('preview',None); value.pop('updated_at',None)
        raw=json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2).encode('utf-8')+b'\n'
    return raw


def current_hash(path,key):
    if key.startswith('session/') and key.endswith('/session.json'):
        raw=payload(path,key)
        return hashlib.sha256(raw).hexdigest() if raw is not None else None
    return file_hash(path)


class Journal:
    def __init__(self, repo, data):
        self.repo=Path(repo).resolve(); self.data=Path(data).resolve()
        self.root=self.data/'local-changes'; self.blobs=self.root/'blobs'; self.records=self.root/'records'
        self.blobs.mkdir(parents=True,exist_ok=True); self.records.mkdir(parents=True,exist_ok=True)

    def entries(self):
        rows=[]
        for p in self.records.glob('*.json'):
            if not ID.fullmatch(p.stem): continue
            d=json.loads(p.read_text(encoding='utf-8'))
            if d.get('id')!=p.stem: raise ValueError('Invalid local recovery record.')
            rows.append(d)
        return sorted(rows,key=lambda x:(x['at'],x['id']),reverse=True)

    def put(self, row):
        atomic(self.records/(row['id']+'.json'),json.dumps(row,ensure_ascii=False,separators=(',',':')).encode('utf-8'))

    def collect(self):
        # Keep the latest 100 completed records. Interrupted records are kept for
        # manual recovery, never silently purged. Only unreferenced blobs go away.
        rows=self.entries(); complete=[r for r in rows if r['state'] in ('saved','undone')]
        for row in complete[MAX_RECORDS:]: (self.records/(row['id']+'.json')).unlink()
        keep=set()
        for r in self.entries():
            for k in ('before','after'):
                keep.update(v for v in r.get(k,{}).values() if v)
        for p in self.blobs.iterdir():
            if HASH.fullmatch(p.name) and p.name not in keep: p.unlink()
        return sum(p.stat().st_size for p in self.blobs.iterdir() if HASH.fullmatch(p.name))

    def snapshot(self, scopes, sid=None):
        roots=[]
        for scope in scopes:
            roots.extend(('repo/'+r) for r in ROOTS[scope])
        if sid:
            if not ID.fullmatch(sid): raise ValueError('Invalid session id.')
            roots.extend(('session/'+sid+'/session.json','session/'+sid+'/uploads'))
        result={}; total=self.collect()
        for prefix in set(roots):
            if prefix.startswith('session/') and prefix.endswith('/uploads'):
                root=resolve(self.repo,self.data,prefix+'/placeholder').parent
            else:
                root=resolve(self.repo,self.data,prefix)
            if not root.exists(): continue
            paths=[root] if root.is_file() else root.rglob('*')
            for p in paths:
                rel='' if p==root else '/'+p.relative_to(root).as_posix()
                if any(x.startswith('.') for x in p.relative_to(root).parts): continue
                key=prefix+rel
                if key.startswith('repo/_drafts/silo-desk-preview-'): continue
                if p.is_symlink(): raise ValueError('Unsafe symbolic link in owner data.')
                if p.is_dir(): continue
                p=resolve(self.repo,self.data,key)
                digest=current_hash(p,key)
                if not digest: raise ValueError('File changed during checkpoint.')
                result[key]=digest
                if len(result)>MAX_FILES: raise ValueError('Local checkpoint exceeds file limit.')
                dest=self.blobs/digest
                if not dest.exists():
                    total+=p.stat().st_size
                    if total>MAX_STORE: raise ValueError('Local recovery storage limit reached; back up and review the private journal before saving more data.')
                    raw=payload(p,key)
                    if hashlib.sha256(raw).hexdigest()!=digest: raise ValueError('File changed during checkpoint.')
                    atomic(dest,raw)
        return result

    @contextmanager
    def record(self, label, scopes=(), sid=None):
        # The before snapshot is durable before invoking a mutator. Do not GC
        # the new blobs before they have a record pointing at them.
        before=self.snapshot(scopes,sid)
        row={'id':uuid.uuid4().hex,'at':now(),'label':label,'revision':revision(self.repo),
             'state':'pending','before':before,'after':{},'session':sid or ''}
        self.put(row)
        try:
            yield
        finally:
            after=self.snapshot(scopes,sid)
            changed={k for k in before.keys()|after.keys() if before.get(k)!=after.get(k)}
            if changed:
                row.update(state='saved',before={k:before.get(k) for k in sorted(changed)},after={k:after.get(k) for k in sorted(changed)})
                self.put(row)
            else: (self.records/(row['id']+'.json')).unlink()
            self.collect()

    def list(self):
        current=revision(self.repo)
        return {'limit':MAX_RECORDS,'rows':[{'id':r['id'],'at':r['at'],'label':r['label'],'state':r['state'],
                'available':r['state']=='saved' and r['revision']==current,
                'paths':list(r['before']), 'session':r.get('session','')} for r in self.entries()]}

    def check_media_references(self, desired):
        # Undoing an upload must not break a later reference in a different
        # workspace. Inspect the proposed text state, not just current files.
        deleted=[key for key,v in desired.items() if v is None and key.startswith(
            ('repo/assets/media/', 'repo/assets/silo-desk-preview/drafts/'))
            and key!='repo/assets/media/space/catalog.json']
        if not deleted: return
        from publication_history import public_text_paths, safe_path
        suffixes={'.md','.json','.html','.yml','.yaml','.xml','.js','.css','.txt','.svg'}
        if (self.repo/'.git').exists():
            refs={'repo/'+p for p in public_text_paths(self.repo)}
        else:
            # Before Git initialization, inspect public source and author-data
            # text without descending into hidden or application/runtime roots.
            refs=set()
            for base,dirs,files in os.walk(self.repo):
                dirs[:]=[d for d in dirs if not d.startswith('.') and d not in
                         ('desk','scripts','docs','vendor','node_modules','_site','licensing','private-vault','approved-vault','silo-desk-preview')]
                for name in files:
                    p=Path(base)/name
                    if not name.startswith('.') and p.suffix.lower() in suffixes:
                        refs.add('repo/'+p.relative_to(self.repo).as_posix())
        drafts=self.repo/'_drafts'
        if drafts.exists():
            refs.update('repo/'+p.relative_to(self.repo).as_posix() for p in drafts.glob('*.md') if not p.name.startswith('silo-desk-preview-'))
        for p in (self.data/'sessions').glob('*/session.json'):
            if ID.fullmatch(p.parent.name): refs.add('session/'+p.parent.name+'/session.json')
        refs.update(k for k in desired if Path(k).suffix.lower() in suffixes and k.startswith(('repo/','session/')))
        if len(refs)>MAX_FILES: raise ValueError('Too many files to check for shared media references. Discard fewer saves at once.')
        needles={key:[key[5:].encode()] + ([Path(key).name.encode()] if key.startswith('repo/assets/media/') and not key.startswith('repo/assets/media/content/') else []) for key in deleted}
        for key in refs:
            if key.startswith(('repo/assets/silo-desk-preview/','repo/_drafts/silo-desk-preview-')): continue
            if key in desired:
                digest=desired[key]
                raw=(self.blobs/digest).read_bytes() if digest else None
            else:
                p=safe_path(self.repo,key[5:]) if key.startswith('repo/') else resolve(self.repo,self.data,key)
                raw=payload(p,key)
            if raw is None: continue
            for media,patterns in needles.items():
                if any(n in raw for n in patterns):
                    raise ValueError('Media '+media[5:]+' is still referenced by '+key+'. Undo or remove that reference first.')

    def undo(self, ids):
        if not isinstance(ids,list) or not ids or len(ids)>MAX_RECORDS or any(not isinstance(i,str) or not ID.fullmatch(i) for i in ids) or len(set(ids))!=len(ids):
            raise ValueError('Select saved changes to discard.')
        rows=[r for r in self.entries() if r['id'] in ids]
        if len(rows)!=len(ids): raise ValueError('Recovery record no longer exists.')
        current=revision(self.repo)
        if any(r['state']!='saved' or r['revision']!=current for r in rows):
            raise ValueError('A selected save is not undoable at the current Git revision. Use Publication History for published changes.')
        # Simulate the entire reversal, newest first. Check each affected byte
        # against the exact saved version, not against an approximate diff.
        original={}; desired={}
        for r in rows:
            for key,expected in r['after'].items():
                p=resolve(self.repo,self.data,key)
                if key not in desired:
                    original[key]=current_hash(p,key); desired[key]=original[key]
                if desired[key]!=expected:
                    raise ValueError('Later or external changes conflict with '+key+'. Undo those first; nothing was changed.')
                desired[key]=r['before'][key]
        if current['head']:
            staged=git(self.repo,'diff','--cached','--name-only','-z').split('\0')
            if any(k[5:] in staged for k in desired if k.startswith('repo/')):
                raise ValueError('Affected files have staged Git changes. Review the index first.')
        # Read and verify all target and rollback blobs before touching owner data.
        for value in set(desired.values())|set(original.values()):
            if value and (not HASH.fullmatch(value) or file_hash(self.blobs/value)!=value):
                raise ValueError('Recovery blob missing or damaged; nothing was changed.')
        self.check_media_references(desired)
        if revision(self.repo)!=current: raise ValueError('Git revision changed; retry after synchronization.')
        if any(current_hash(resolve(self.repo,self.data,k),k)!=v for k,v in original.items()):
            raise ValueError('Working files changed during review; retry.')
        recovery={'id':uuid.uuid4().hex,'at':now(),'label':'Restore transaction recovery','revision':current,
                  'state':'restoring','before':original,'after':desired,'session':''}
        self.put(recovery)
        applied=[]
        def write(key,value):
            p=resolve(self.repo,self.data,key)
            if value is None: p.unlink(missing_ok=True)
            else:
                raw=(self.blobs/value).read_bytes()
                if key.startswith('session/') and key.endswith('/session.json'):
                    obj=json.loads(raw); obj['updated_at']=now()
                    raw=json.dumps(obj,ensure_ascii=False,indent=2).encode('utf-8')+b'\n'
                atomic(p,raw)
        try:
            for key,value in desired.items():
                write(key,value); applied.append(key)
        except Exception as exc:
            failures=[]
            for key in reversed(applied):
                try:
                    if current_hash(resolve(self.repo,self.data,key),key)!=desired[key]:
                        raise ValueError('Concurrent file modification during recovery.')
                    write(key,original[key])
                except Exception: failures.append(key)
            if failures:
                recovery['state']='recovery_required'; recovery['failed_restore']=failures
                self.put(recovery)
                raise RuntimeError('Automatic rollback incomplete. Private recovery record retained: '+recovery['id']) from exc
            (self.records/(recovery['id']+'.json')).unlink()
            raise
        for row in rows:
            row['state']='undone'; row['undone_at']=now(); self.put(row)
        (self.records/(recovery['id']+'.json')).unlink()
        self.collect()
        return {'ok':True,'paths':list(desired),'sessions':sorted({k.split('/')[1] for k in desired if k.startswith('session/')})}
