import json
import tempfile
import unittest
import subprocess
from pathlib import Path
from unittest.mock import patch
from local_changes import Journal, revision, lock


class LocalChangesTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.repo=Path(self.tmp.name)/'repo'; self.repo.mkdir()
        self.data=Path(self.tmp.name)/'private'; self.data.mkdir()
        self.git('init','-b','main'); self.git('config','user.name','SILO test'); self.git('config','user.email','test@example.invalid')
        self.put('_data/profile.json',b'{"original":true}\n'); self.put('_data/public_access.json',b'{}\n')
        self.put('README.md',b'original source\n'); self.git('add','--all'); self.git('commit','-m','Initial')
        self.j=Journal(self.repo,self.data)
    def git(self,*args):
        return subprocess.check_output(['git',*args],cwd=self.repo,stderr=subprocess.DEVNULL).decode().strip()
    def put(self,path,value):
        p=self.repo/path; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(value); return p
    def ids(self): return [r['id'] for r in self.j.list()['rows'] if r['available']]
    def test_exact_identity_undo_and_new_media(self):
        before=revision(self.repo)
        with self.j.record('Identity',('identity',)):
            self.put('_data/profile.json',b'{"updated":true}\n'); self.put('assets/media/profile/p.png',b'\0new binary')
        self.put('README.md',b'unrelated source\n')
        self.j.undo(self.ids()); self.assertEqual((self.repo/'_data/profile.json').read_bytes(),b'{"original":true}\n')
        self.assertFalse((self.repo/'assets/media/profile/p.png').exists()); self.assertEqual((self.repo/'README.md').read_bytes(),b'unrelated source\n')
        self.assertEqual(self.git('diff','--cached','--name-only'),''); self.assertEqual(revision(self.repo),before)
    def test_two_saves_discard_newest_first(self):
        for b in (b'first',b'second'):
            with self.j.record('Identity',('identity',)): self.put('_data/profile.json',b)
        ids=self.ids(); self.assertEqual(len(ids),2)
        with self.assertRaisesRegex(ValueError,'conflict'): self.j.undo([ids[1]])
        self.assertEqual((self.repo/'_data/profile.json').read_bytes(),b'second')
        self.j.undo(ids); self.assertEqual((self.repo/'_data/profile.json').read_bytes(),b'{"original":true}\n')
    def test_independent_later_changes_preserved(self):
        with self.j.record('Identity',('identity',)): self.put('_data/profile.json',b'profile')
        old=self.ids()[0]
        with self.j.record('Website',('website',)): self.put('_data/public_access.json',b'website')
        self.j.undo([old]); self.assertEqual((self.repo/'_data/public_access.json').read_bytes(),b'website')
    def test_external_conflict_is_atomic(self):
        with self.j.record('Identity',('identity',)):
            self.put('_data/profile.json',b'edit'); self.put('assets/media/profile/new.png',b'new')
        self.put('_data/profile.json',b'external')
        with self.assertRaisesRegex(ValueError,'conflict'): self.j.undo(self.ids())
        self.assertEqual((self.repo/'assets/media/profile/new.png').read_bytes(),b'new')
    def test_publication_boundary(self):
        with self.j.record('Identity',('identity',)): self.put('_data/profile.json',b'edit')
        ids=self.ids(); self.git('add','--all'); self.git('commit','-m','Publish')
        self.assertEqual(self.ids(),[])
        with self.assertRaisesRegex(ValueError,'revision'): self.j.undo(ids)
    def test_staged_file_refused(self):
        with self.j.record('Identity',('identity',)): self.put('_data/profile.json',b'edit')
        self.git('add','_data/profile.json')
        with self.assertRaisesRegex(ValueError,'staged'): self.j.undo(self.ids())
    def test_private_session_and_upload_restored(self):
        sid='a'*32; root=self.data/'sessions'/sid; root.mkdir(parents=True)
        p=root/'session.json'; p.write_text(json.dumps({'id':sid,'body':'old','updated_at':'old'})); (root/'uploads').mkdir(); u=root/'uploads'/'a.png';u.write_bytes(b'old media')
        with self.j.record('Private edit',sid=sid):
            p.write_text(json.dumps({'id':sid,'body':'new','updated_at':'later'}));u.unlink()
        p.write_text(json.dumps({'id':sid,'body':'new','updated_at':'preview','preview':{'url':'/old'}}))
        out=self.j.undo(self.ids());self.assertEqual(out['sessions'],[sid]);self.assertEqual(json.loads(p.read_text())['body'],'old');self.assertEqual(u.read_bytes(),b'old media');self.assertNotIn('preview',json.loads(p.read_text()))
    def test_content_save_and_private_draft_removal(self):
        draft=self.put('_drafts/a.md',b'private');self.put('assets/silo-desk-preview/drafts/a/media.json',b'private media')
        with self.j.record('Post saved',('content',)):
            draft.unlink();self.put('_posts/2026-01-01-a.md',b'post');self.put('assets/media/content/a/media.json',b'public media')
        self.j.undo(self.ids());self.assertEqual(draft.read_bytes(),b'private');self.assertFalse((self.repo/'_posts/2026-01-01-a.md').exists());self.assertFalse((self.repo/'assets/media/content/a/media.json').exists())
    def test_noop_does_not_create_record(self):
        with self.j.record('No change',('identity',)): pass
        self.assertEqual(self.ids(),[])
    def test_failed_write_preserves_recovery(self):
        with self.assertRaises(RuntimeError):
            with self.j.record('Partial failure',('identity',)):
                self.put('_data/profile.json',b'partial');raise RuntimeError('failure')
        self.j.undo(self.ids());self.assertEqual((self.repo/'_data/profile.json').read_bytes(),b'{"original":true}\n')
    def test_invalid_or_tampered_record_does_not_write(self):
        with self.j.record('Identity',('identity',)): self.put('_data/profile.json',b'edit')
        row=self.j.entries()[0]; old=row['before']['repo/_data/profile.json'];(self.j.blobs/old).write_bytes(b'corrupt')
        with self.assertRaisesRegex(ValueError,'damaged'): self.j.undo(self.ids())
        self.assertEqual((self.repo/'_data/profile.json').read_bytes(),b'edit')
        with self.assertRaises(ValueError): self.j.undo(['../../README.md'])
    def test_symlink_refused(self):
        (self.repo/'assets/media/profile').mkdir(parents=True);(self.repo/'assets/media/profile/link').symlink_to(self.repo/'README.md')
        with self.assertRaisesRegex(ValueError,'symbolic'):
            with self.j.record('Identity',('identity',)): pass
    def test_shared_media_reference_blocks_undo(self):
        with self.j.record('Upload',('identity',)):
            self.put('assets/media/profile/shared.png',b'image')
        first=self.ids()[0]
        with self.j.record('Website',('website',)):
            self.put('_data/public_access.json',b'{"banner":"/assets/media/profile/shared.png"}')
        with self.assertRaisesRegex(ValueError,'still referenced'): self.j.undo([first])
        self.assertTrue((self.repo/'assets/media/profile/shared.png').exists())
        self.j.undo(self.ids());self.assertFalse((self.repo/'assets/media/profile/shared.png').exists())
    def test_private_draft_reference_blocks_undo(self):
        with self.j.record('Upload',('identity',)):
            self.put('assets/media/profile/draft-picture.png',b'image')
        self.put('_drafts/my-private-draft.md',b'![](/assets/media/profile/draft-picture.png)')
        with self.assertRaisesRegex(ValueError,'still referenced'): self.j.undo(self.ids())
    def test_restore_failure_rolls_back_already_applied_files(self):
        self.put('assets/media/profile/file.png',b'old')
        with self.j.record('Identity',('identity',)):
            self.put('_data/profile.json',b'changed');self.put('assets/media/profile/file.png',b'new')
        import local_changes
        original=local_changes.atomic
        def fail_once(path,data):
            if path==self.repo/'assets/media/profile/file.png' and data==b'old':
                raise OSError('simulated restore I/O failure')
            return original(path,data)
        with patch('local_changes.atomic',side_effect=fail_once):
            with self.assertRaisesRegex(OSError,'simulated'): self.j.undo(self.ids())
        self.assertEqual((self.repo/'_data/profile.json').read_bytes(),b'changed')
        self.assertEqual((self.repo/'assets/media/profile/file.png').read_bytes(),b'new')
        self.assertEqual(len(self.ids()),1)
    def test_host_poll_can_skip_busy_lock(self):
        with lock(self.data):
            with self.assertRaises(BlockingIOError):
                with lock(self.data,blocking=False): pass
    def test_real_post_prepare_and_undo(self):
        import os
        from contextlib import ExitStack
        with patch.dict(os.environ, {'SILO_REPO':str(self.repo),'SILO_DESK_DATA_ROOT':str(self.data)}):
            import core
        paths={'REPO':self.repo,'DATA_ROOT':self.data,'SESSION_ROOT':self.data/'sessions',
               'SNAPSHOT_ROOT':self.data/'snapshots','POSTS_ROOT':self.repo/'_posts','DRAFTS_ROOT':self.repo/'_drafts',
               'PUBLIC_MEDIA_ROOT':self.repo/'assets/media/content','PREVIEW_MEDIA_ROOT':self.repo/'assets/silo-desk-preview'}
        with ExitStack() as stack:
            for k,v in paths.items():
                stack.enter_context(patch.object(core,k,v))
                if k!='REPO': v.mkdir(parents=True,exist_ok=True)
            sid='b'*32
            d={'id':sid,'fields':{**core.default_fields(),'title':'Recovery test','slug':'recovery-test','content_id':'recovery-test'},'body':'Private text','media':[{'id':'one','name':'file.pdf','kind':'document','source':'upload','stored_name':'file.pdf'}],'target':{}}
            uploads=core.session_dir(sid)/'uploads';uploads.mkdir(parents=True);(uploads/'file.pdf').write_bytes(b'%PDF-fixture')
            core.save_session(d)
            with self.j.record('Prepare post',('content',),sid):
                result=core.execute_session(core.load_session(sid),'post')
            post=self.repo/result['relpath'];self.assertTrue(post.exists())
            self.j.undo(self.ids());self.assertFalse(post.exists());self.assertFalse((paths['PUBLIC_MEDIA_ROOT']/'recovery-test'/'media-01.pdf').exists())
            self.assertEqual(core.load_session(sid)['target'],{});self.assertEqual((uploads/'file.pdf').read_bytes(),b'%PDF-fixture')
    def test_real_profile_save_and_undo(self):
        from profile_editor import save_profile
        from test_profile_editor import Upload
        raw=(Path(__file__).parent.parent/'scripts/defaults/profile.json').read_bytes()
        p=self.put('_data/profile.json',raw)
        with self.j.record('Save identity',('identity',)):
            updated=save_profile(self.repo,{'signature_quote_en':'New quote'}, {'signature_avatar':Upload('portrait.png',b'\x89PNG\r\n\x1a\nfixture')},1024)
        asset=self.repo/updated['signature_avatar'].lstrip('/');self.assertTrue(asset.exists())
        self.j.undo(self.ids());self.assertEqual(p.read_bytes(),raw);self.assertFalse(asset.exists())
    def test_retention_and_dedup(self):
        with patch('local_changes.MAX_RECORDS',2):
            for i in range(3):
                with self.j.record('Identity',('identity',)):self.put('_data/profile.json',str(i).encode())
            self.assertEqual(len(self.j.entries()),2);self.assertEqual(len(list(self.j.blobs.iterdir())),3)

if __name__=='__main__':unittest.main()
