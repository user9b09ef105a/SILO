"""Owner-managed public MP3 playlist. Local saves only; Git publication is separate."""
import re
import os
import unicodedata
from contextlib import contextmanager
from pathlib import Path
from profile_editor import atomic_write

MAX_TRACKS = 5
MAX_BYTES = 20 * 1024 * 1024
REL = Path('assets/media/soundtrack')
NAME = re.compile(r'[a-z0-9][a-z0-9_-]{0,79}\.mp3\Z')


def directory(repo):
    repo = Path(repo).resolve()
    root = repo / REL
    if any(p.is_symlink() for p in (repo/'assets', repo/'assets/media', root)):
        raise ValueError('Soundtrack directory must not be a symlink.')
    root.mkdir(parents=True, exist_ok=True)
    if not root.resolve().is_relative_to(repo):
        raise ValueError('Unsafe soundtrack directory.')
    return root


def tracks(repo):
    result = []
    for p in sorted(directory(repo).iterdir(), key=lambda p:p.name):
        if p.name == '.gitkeep':
            continue
        if p.is_symlink() or not p.is_file() or not NAME.fullmatch(p.name):
            raise ValueError('Soundtrack contains an unsupported file. Use lowercase MP3 names only.')
        result.append({'name':p.name,'bytes':p.stat().st_size})
    return result


def slug(name):
    name = str(name)
    if not name.lower().endswith('.mp3') or '/' in name or '\\' in name:
        raise ValueError('Choose an MP3 file.')
    stem = unicodedata.normalize('NFKD',name[:-4]).encode('ascii','ignore').decode().lower()
    stem = re.sub(r'[^a-z0-9_-]+','-',stem).strip('-_')[:80].rstrip('-_')
    if not stem or stem in {'con','prn','aux','nul',*(f'com{i}' for i in range(1,10)),*(f'lpt{i}' for i in range(1,10))}:
        raise ValueError('Rename the file using a short Latin-letter track name.')
    return stem+'.mp3'


@contextmanager
def lock(data_root):
    # Desk runs in its Linux container; flock serializes changes across workers.
    import fcntl
    root=Path(data_root); root.mkdir(parents=True,exist_ok=True)
    with (root/'soundtrack.lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX)
        try: yield
        finally: fcntl.flock(f,fcntl.LOCK_UN)


def upload(repo, file):
    name=slug(file.name)
    if not 0 < file.size <= MAX_BYTES:
        raise ValueError('MP3 must be between 1 byte and 20 MiB.')
    data=file.read(MAX_BYTES+1)
    # Basic format screening, not a full audio decoder or malware scanner.
    frame=len(data)>3 and data[0]==255 and data[1]&224==224
    if not 4<=len(data)<=MAX_BYTES or not (data.startswith(b'ID3') or frame):
        raise ValueError('File does not have a recognizable MP3 header.')
    root=directory(repo); existing=tracks(repo)
    if any(x['name']==name for x in existing):
        raise ValueError('Track already exists. Remove it first or use a different name.')
    if len(existing)>=MAX_TRACKS:
        raise ValueError('Maximum five tracks. Remove one before adding another.')
    atomic_write(root/name,data)
    return tracks(repo)


def remove(repo,name):
    if not isinstance(name,str) or not NAME.fullmatch(name):
        raise ValueError('Invalid track name.')
    root=directory(repo)
    if name not in {x['name'] for x in tracks(repo)}:
        raise ValueError('Track not found.')
    (root/name).unlink()
    return tracks(repo)
