"""Local Git candidate and Desk navigation regression checks (no live publication)."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
_import_runtime = tempfile.TemporaryDirectory()
with patch.dict(os.environ, {"SILO_REPO": str(Path(_import_runtime.name)/"repo"), "SILO_DESK_DATA_ROOT": str(Path(_import_runtime.name)/"runtime")}):
    import core



class ExecuteReviewTests(unittest.TestCase):
    def test_untitled_workspace_is_not_publishable(self):
        data={'id':'f'*32,'fields':core.default_fields(),'body':'','workspace_saved_at':'2026-12-03T00:00:00Z'}
        self.assertTrue(core._workspace_is_visible(data))
        self.assertFalse(core.workspace_to_entry(data)['has_title'])
        data['fields']['title']='Article'
        self.assertTrue(core.workspace_to_entry(data)['has_title'])

    def test_candidate_tracks_changes_without_staging_private_data(self):
        with tempfile.TemporaryDirectory() as d:
            repo = Path(d)
            def git(*args, env=None):
                return subprocess.check_output(['git', *args], cwd=repo, env=env, text=True, stderr=subprocess.PIPE).strip()
            git('init', '-b', 'main')
            git('config', 'user.email', 'test@example.invalid')
            git('config', 'user.name', 'test')
            (repo/'.gitignore').write_text('.silo/\n_drafts/\n')
            (repo/'index.md').write_text('before\n')
            git('add', '.'); git('commit', '-m', 'base')
            git('update-ref', 'refs/remotes/origin/main', 'HEAD')
            (repo/'index.md').write_text('after\n')
            (repo/'new.md').write_text('new content\n')
            for private in ('.silo', '_drafts'):
                (repo/private).mkdir(); (repo/private/'private.txt').write_text('private\n')
            original = (repo/'.git/index').read_bytes()
            env = dict(os.environ, GIT_INDEX_FILE=str(repo/'.git/candidate-index'))
            git('read-tree', 'HEAD', env=env); git('add', '--all', env=env)
            tree = git('write-tree', env=env)
            self.assertEqual(original, (repo/'.git/index').read_bytes())
            self.assertEqual(git('ls-tree', '-r', '--name-only', tree).splitlines(), ['.gitignore','index.md','new.md'])
            with patch.object(core, 'REPO', repo):
                info = core.git_info()
            self.assertTrue(info['available']); self.assertFalse(info['clean'])
            self.assertIn('+after', info['diff']); self.assertIn('?? new.md', info['status'])
            self.assertNotIn('private.txt', str(info))
            (repo/'index.md').write_text('changed again\n')
            git('add', '--all', env=env)
            self.assertNotEqual(tree, git('write-tree', env=env))

    def test_review_identity_requires_exact_hashes(self):
        self.assertEqual(core.validate_review_identity("a"*40, "b"*40), ("a"*40, "b"*40))
        for tree, base in [("", "b"*40), ("HEAD", "b"*40), ("a"*40, None), ("a"*40, "origin/main")]:
            with self.assertRaises(ValueError):
                core.validate_review_identity(tree, base)

    def test_release_history_and_exact_candidate(self):
        import json
        with tempfile.TemporaryDirectory() as d:
            repo = Path(d)
            def git(*args, env=None):
                return subprocess.check_output(['git', *args], cwd=repo, env=env, text=True, stderr=subprocess.PIPE).strip()
            git('init', '-b', 'main'); git('config', 'user.email', 'test@example.invalid'); git('config', 'user.name', 'test')
            (repo/'.gitignore').write_text('.silo/\n_drafts/\n')
            (repo/'old.md').write_text('remove\n'); (repo/'edit.md').write_text('before\n')
            git('add', '.'); git('commit', '-m', 'Initial'); base = git('rev-parse', 'HEAD')
            git('update-ref', 'refs/remotes/origin/main', base)
            (repo/'old.md').unlink(); (repo/'edit.md').write_text('after\n'); (repo/'new file.md').write_text('new content\n')
            (repo/'.silo/desk').mkdir(parents=True); (repo/'.silo/secret').write_text('private')
            # The exact candidate is a temporary index, not the live staging index.
            env = dict(os.environ, GIT_INDEX_FILE=str(repo/'.git/candidate-index'))
            git('read-tree', 'HEAD', env=env); git('add', '--all', env=env); tree=git('write-tree',env=env)
            (repo/'.silo/desk/release-reviewed.json').write_text(json.dumps({'tree':tree,'base':base,'at':'2026-12-02T00:00:00Z'}))
            with patch.object(core, 'REPO', repo):
                pending=core.git_info()['pending']; receipt=core.read_release_metadata()
                self.assertEqual(pending['counts'], {'A':1,'M':1,'D':1})
                self.assertEqual(receipt['candidate']['counts'], pending['counts'])
                self.assertTrue(receipt['current'])
                self.assertIn('+new content', receipt['candidate']['diff'])
                self.assertNotIn('secret', str(receipt))
                (repo/'edit.md').write_text('later edit\n')
                self.assertFalse(core.read_release_metadata()['current'])
                self.assertIn('+after', core.read_release_metadata()['candidate']['diff'])
                self.assertNotIn('later edit', core.read_release_metadata()['candidate']['diff'])
                git('add','--all'); git('commit','-m','Published change'); commit=git('rev-parse','HEAD')
                git('update-ref','refs/remotes/origin/main',commit)
                (repo/'.silo/desk/release-last-publication.json').write_text(json.dumps({'state':'merged','commit':commit,'base':base,'at':'2026-12-02T00:00:00Z','pr':2,'message':'Published change'}))
                info=core.git_info(); self.assertEqual(info['history'][0]['commit'],commit)
                self.assertEqual(info['pending']['total'],0)
                pub=core.read_release_metadata()['publication']; self.assertEqual(pub['state'],'merged')
                self.assertEqual(pub['changes']['counts'], {'A':1,'M':1,'D':1})
                self.assertIn('+later edit',pub['changes']['diff'])
                (repo/'.silo/desk/release-last-publication.json').write_text(json.dumps({'state':'verified','commit':commit,'base':base}))
                self.assertEqual(core.read_release_metadata()['publication']['state'],'verified')

    def test_create_draft_prepare_post_and_edit(self):
        data = {'id': 'a'*32, 'fields': {**core.default_fields(), 'title': 'Mixed media fixture', 'slug': 'mixed-fixture', 'content_id':'mixed-fixture'}, 'body': 'A private draft becoming a public post.', 'media': []}
        uploads = core.session_dir(data['id']) / 'uploads'
        uploads.mkdir(parents=True, exist_ok=True)
        (uploads/'sample.pdf').write_bytes(b'%PDF-1.4 fixture')
        data['media'] = [{'id':'doc1','name':'sample.pdf','kind':'document','source':'upload','stored_name':'sample.pdf'}]
        draft = core.execute_session(data, 'draft')
        self.assertTrue(draft['relpath'].startswith('_drafts/'))
        self.assertTrue((core.REPO/draft['relpath']).exists())
        self.assertFalse((core.PUBLIC_MEDIA_ROOT/'mixed-fixture').exists())
        post = core.execute_session(data, 'post')
        self.assertTrue(post['relpath'].startswith('_posts/'))
        self.assertFalse((core.REPO/draft['relpath']).exists())
        self.assertTrue((core.PUBLIC_MEDIA_ROOT/'mixed-fixture'/'media-01.pdf').exists())
        data['body'] = 'Updated content.'
        edited = core.execute_session(data, 'post')
        self.assertEqual(post['relpath'], edited['relpath'])
        self.assertIn('Updated content.', (core.REPO/edited['relpath']).read_text())

    def test_failed_edit_preserves_post_and_media(self):
        data = {'id':'b'*32,'fields':{**core.default_fields(),'title':'Recovery fixture','slug':'recovery-fixture','content_id':'recovery-fixture'},'body':'Original','media':[]}
        uploads=core.session_dir(data['id'])/'uploads'; uploads.mkdir(parents=True,exist_ok=True)
        (uploads/'original.pdf').write_bytes(b'%PDF-1.4 original')
        data['media']=[{'id':'one','name':'original.pdf','kind':'document','source':'upload','stored_name':'original.pdf'}]
        post=core.execute_session(data,'post'); path=core.REPO/post['relpath']; media=core.PUBLIC_MEDIA_ROOT/'recovery-fixture'/'media-01.pdf'
        original=path.read_bytes(); original_media=media.read_bytes()
        import copy
        stale=copy.deepcopy(data)
        broken=copy.deepcopy(data); broken['media'].append({'id':'missing','name':'missing.pdf','kind':'document','source':'upload','stored_name':'missing.pdf'})
        with self.assertRaises(ValueError): core.execute_session(broken,'post')
        self.assertEqual(path.read_bytes(),original); self.assertEqual(media.read_bytes(),original_media)
        changed=copy.deepcopy(data); changed['body']='Changed'
        with patch.object(core,'save_session',side_effect=OSError('fixture write failure')):
            with self.assertRaises(OSError): core.execute_session(changed,'post')
        self.assertEqual(path.read_bytes(),original); self.assertEqual(media.read_bytes(),original_media)
        duplicate={'id':'c'*32,'fields':{**data['fields'],'slug':'other-slug'},'body':'Duplicate','media':[]}
        with self.assertRaises(ValueError): core.execute_session(duplicate,'post')
        data['body']='New version';core.execute_session(data,'post')
        with self.assertRaises(ValueError): core.execute_session(stale,'post')
        result=core.delete_entry(post['relpath']);self.assertFalse(path.exists());self.assertFalse(media.exists());self.assertTrue(Path(result['snapshot']).is_file())

    def test_unsafe_content_paths(self):
        for path in ('_posts/../LICENSE','_posts/silo-desk-preview-123.md','assets/media/x.md','_posts/sub/x.md','_posts/file.txt'):
            with self.assertRaises(ValueError): core.safe_repo_path(path)
        with tempfile.TemporaryDirectory() as d:
            repo=Path(d); (repo/'_posts').mkdir(); (repo/'private.md').write_text('private')
            (repo/'_posts/linked.md').symlink_to(repo/'private.md')
            with patch.object(core,'REPO',repo):
                with self.assertRaises(ValueError): core.safe_repo_path('_posts/linked.md')


if __name__ == '__main__':
    unittest.main()
