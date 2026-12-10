"""Disposable repositories exercise the ledger without network access or publication."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import publication_history as h


class PublicationHistoryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.repo=Path(self.temp.name)
        self.git('init','-b','main'); self.git('config','user.name','SILO test'); self.git('config','user.email','silo@example.invalid'); self.git('config','core.autocrlf','false')
        self.write('.gitignore','.silo/\n_drafts/\n'); self.write('silo.version.json','{"version":"test"}'); self.first=self.commit('Initial source')

    def tearDown(self): self.temp.cleanup()

    def git(self,*args): return subprocess.check_output(['git',*args],cwd=self.repo,stderr=subprocess.PIPE,text=True).strip()
    def write(self,path,value):
        p=self.repo/path; p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(value if isinstance(value,bytes) else value.encode())
    def write_json(self,path,value): self.write(path,json.dumps(value,ensure_ascii=False,indent=2)+'\n')
    def commit(self,message):
        self.git('add','--all'); self.git('commit','-m',message); ref=self.git('rev-parse','HEAD');self.git('update-ref','refs/remotes/origin/main',ref);return ref
    def action(self,ref,path,action='revert',item=None,**extra):
        d=h.file_detail(self.repo,ref,path)
        word='REMOVE FROM SITE' if action.startswith('remove') else 'REPLACE WITH HISTORY' if action.startswith('replace') else 'PREPARE CHANGE'
        return h.prepare(self.repo,{'base':d['base'],'commit':ref,'path':path,'token':d['token'],'action':action,'confirm':word,'item':item,**extra})

    def test_paginated_history_search_initial_and_manifest(self):
        self.write('_posts/a.md','one'); a=self.commit('Research release')
        self.write('_posts/a.md','two'); b=self.commit('Update research')
        self.assertEqual([x['commit'] for x in h.ledger(self.repo,limit=1)['rows']],[b])
        self.assertEqual(h.ledger(self.repo,limit=1)['next'],1)
        self.assertEqual(h.ledger(self.repo,offset=1,limit=1)['rows'][0]['commit'],a)
        self.assertEqual(len(h.ledger(self.repo,query='RESEARCH')['rows']),2)
        initial=h.detail(self.repo,self.first,manifest=True); self.assertIsNone(initial['parent']); self.assertFalse(initial['can_reverse_release'])
        self.assertEqual(h.detail(self.repo,b)['files'][0]['status'],'M')
        self.assertEqual(h.detail(self.repo,a)['files'][0]['before_blob'],None)
        self.assertEqual(h.detail(self.repo,b)['files'][0]['after_blob'],self.git('rev-parse',b+':_posts/a.md'))
        self.assertEqual(h.detail(self.repo,b)['tree'],self.git('rev-parse',b+'^{tree}'))
        d=h.file_detail(self.repo,b,'_posts/a.md'); self.assertEqual(d['before']['text'],'one'); self.assertEqual(d['after']['text'],'two'); self.assertIn('+two',d['patch'])

    def test_receipt_distinguishes_merged_from_verified_and_legacy(self):
        self.write('_posts/a.md','article'); ref=self.commit('Article')
        self.write_json('.silo/desk/release-last-publication.json',{'commit':ref,'state':'merged','at':'time','pr':2})
        self.assertEqual(h.ledger(self.repo)['rows'][0]['receipt']['state'],'merged')
        self.write_json('.silo/desk/publications/'+ref+'.json',{'commit':ref,'state':'verified','verified_at':'later','pr':2})
        self.assertEqual(h.detail(self.repo,ref)['receipt']['verified_at'],'later')
        self.assertIsNone(h.detail(self.repo,self.first)['receipt'])

    def test_local_reversal_no_commit_or_staging_private_backup(self):
        self.write('_posts/a.md','first'); self.commit('First')
        self.write('_posts/a.md','second'); ref=self.commit('Second')
        index=(self.repo/'.git/index').read_bytes()
        r=self.action(ref,'_posts/a.md'); self.assertEqual((self.repo/'_posts/a.md').read_text(),'first')
        self.assertEqual(self.git('rev-parse','HEAD'),ref); self.assertEqual((self.repo/'.git/index').read_bytes(),index)
        backup=self.repo/'.silo/desk/history-backups'/r['backup']; self.assertEqual((backup/'0.before').read_text(),'second'); self.assertEqual(json.loads((backup/'action.json').read_text())['state'],'applied')
        self.assertNotIn('.silo',self.git('status','--porcelain','--untracked-files=all'))

    def test_stale_revision_wrong_confirmation_and_pending_file(self):
        self.write('_posts/a.md','article'); ref=self.commit('Article'); d=h.file_detail(self.repo,ref,'_posts/a.md')
        with self.assertRaisesRegex(ValueError,'Type REMOVE'): self.action(ref,'_posts/a.md','remove',confirm='DELETE')
        self.write('_posts/a.md','local edit')
        with self.assertRaisesRegex(ValueError,'changed since'): self.action(ref,'_posts/a.md','remove',token=d['token'])
        with self.assertRaisesRegex(ValueError,'pending local'): self.action(ref,'_posts/a.md','remove')
        self.assertEqual((self.repo/'_posts/a.md').read_text(),'local edit')
        with self.assertRaises(ValueError): self.action(ref,'_posts/a.md','remove',base='f'*40)
        with self.assertRaises(ValueError): self.action(self.first,'silo.version.json','remove')
        self.git('switch','-c','other')
        with self.assertRaisesRegex(ValueError,'Synchronize'): self.action(ref,'_posts/a.md','remove')

    def test_later_changes_conflict_and_explicit_replacement(self):
        self.write('_posts/a.md','one'); a=self.commit('One'); self.write('_posts/a.md','two'); self.commit('Two')
        self.assertTrue(h.file_detail(self.repo,a,'_posts/a.md')['changed_later'])
        with self.assertRaisesRegex(ValueError,'Later changes'): self.action(a,'_posts/a.md')
        with self.assertRaisesRegex(ValueError,'Later changes'): self.action(a,'_posts/a.md','restore')
        self.action(a,'_posts/a.md','replace'); self.assertEqual((self.repo/'_posts/a.md').read_text(),'one')

    def test_website_record_reversal_preserves_later_other_settings(self):
        from public_studio import defaults
        p='_data/public_access.json'; v=defaults(); self.write_json(p,v); self.commit('Settings')
        v['features']['space']['enabled']=False; self.write_json(p,v); a=self.commit('Hide Space')
        v['features']['terminal']['enabled']=False; self.write_json(p,v); self.commit('Hide terminal')
        item=next(i for i in h.file_detail(self.repo,a,p)['items'] if i['id']=='space')
        self.assertTrue(h.file_detail(self.repo,a,p,{'key':'features','id':'space'})['item']['before']['exists'])
        self.action(a,p,item=item); result=json.loads((self.repo/p).read_text()); self.assertTrue(result['features']['space']['enabled']); self.assertFalse(result['features']['terminal']['enabled'])

    def test_profile_field_reversal_validates_and_preserves_other_pending_fields(self):
        p='_data/profile.json'; v={'name':'Owner','headline_en':'First','bio_en':'Original','links':{}}; self.write_json(p,v); self.commit('Profile')
        v['headline_en']='Second'; v['bio_en']='Changed'; self.write_json(p,v); a=self.commit('New profile')
        items=h.file_detail(self.repo,a,p)['items']
        self.action(a,p,item=next(i for i in items if i['key']=='headline_en'))
        self.action(a,p,item=next(i for i in items if i['key']=='bio_en'))
        result=json.loads((self.repo/p).read_text()); self.assertEqual(result['headline_en'],'First'); self.assertEqual(result['bio_en'],'Original')

    def space_post(self,id,media=None):
        return dict(id=id,channel='statements',kind='statement',title=id,body='Text',lang='en',tags=[],date='2026-01-01T00:00:00Z',pinned=False,media=media or [],url='',link_title='',link_description='')

    def test_space_individual_removal_and_shared_attachment_guard(self):
        from space_studio import defaults
        p='assets/media/space/catalog.json'; v=defaults(); self.write_json(p,v); self.commit('Space')
        name='a'*32+'.png'; media='assets/media/space/'+name; self.write(media,b'\x89PNG\r\n\x1a\nfixture')
        a=self.space_post('first'); a.update(channel='notes',kind='mixed',media=[name]); b={**a,'id':'second','title':'Second'}; a['channel']=b['channel']='perspectives'
        v['posts']=[a,b]; self.write_json(p,v); ref=self.commit('Two posts')
        item=next(i for i in h.file_detail(self.repo,ref,p)['items'] if i['id']=='first')
        with self.assertRaisesRegex(ValueError,'still referenced'): self.action(ref,p,'remove_record_bundle',item)
        self.assertEqual(len(json.loads((self.repo/p).read_text())['posts']),2)
        self.action(ref,p,'remove_record',item); self.assertEqual([x['id'] for x in json.loads((self.repo/p).read_text())['posts']],['second']); self.assertTrue((self.repo/media).exists())
        # Second separate record can be removed with the now-exclusive attachment in the same local candidate.
        item2=next(i for i in h.file_detail(self.repo,ref,p)['items'] if i['id']=='second')
        self.action(ref,p,'remove_record_bundle',item2); self.assertFalse((self.repo/media).exists()); self.assertEqual(json.loads((self.repo/p).read_text())['posts'],[])

    def test_knowledge_bundle_removes_post_and_owned_files(self):
        path='_posts/2026-01-01-note.md'; folder='assets/media/content/note'; mf=folder+'/media.json'; image=folder+'/cover.png'
        self.write(path,'---\nlayout: post\ncontent_id: "note"\ndesk_managed: true\ndesk_media_manifest: "/'+mf+'"\n---\nPost\n')
        self.write_json(mf,{'items':[{'path':'/'+image}]}); self.write(image,b'png'); ref=self.commit('Knowledge and media')
        self.assertEqual(h.file_detail(self.repo,ref,path)['bundle'],sorted([mf,image]))
        r=self.action(ref,path,'remove_bundle');self.assertEqual(set(r['paths']),{path,mf,image}); self.assertTrue(all(not (self.repo/p).exists() for p in (path,mf,image)))

    def test_whole_release_reversal_and_rollback_on_validation_failure(self):
        from space_studio import defaults
        p='assets/media/space/catalog.json'; v=defaults(); self.write_json(p,v); self.commit('Space config')
        self.write('_posts/a.md','first'); self.write('_posts/b.md','second'); ref=self.commit('Two posts')
        r=h.prepare(self.repo,{'base':ref,'commit':ref,'action':'revert_release','confirm':'REVERSE RELEASE'}); self.assertEqual(set(r['paths']),{'_posts/a.md','_posts/b.md'}); self.assertFalse((self.repo/'_posts/a.md').exists()); self.assertEqual(self.git('rev-parse','HEAD'),ref)
        self.git('restore','--','_posts/a.md','_posts/b.md')
        v['posts']=[self.space_post('single')]; self.write_json(p,v); self.write('_posts/a.md','edited'); ref2=self.commit('Post and catalog')
        before=(self.repo/p).read_bytes()
        with patch.object(h,'validate_config',side_effect=ValueError('fixture validation failure')):
            with self.assertRaisesRegex(ValueError,'fixture validation failure'): h.prepare(self.repo,{'base':ref2,'commit':ref2,'action':'revert_release','confirm':'REVERSE RELEASE'})
        self.assertEqual((self.repo/p).read_bytes(),before); self.assertEqual((self.repo/'_posts/a.md').read_text(),'edited')

    def test_non_main_commit_and_unsafe_path_rejected(self):
        self.git('switch','-c','private'); self.write('_posts/private.md','not main');self.git('add','--all');self.git('commit','-m','Private'); ref=self.git('rev-parse','HEAD');self.git('switch','main')
        with self.assertRaisesRegex(ValueError,'not in'): h.detail(self.repo,ref)
        with self.assertRaises(ValueError): h.file_detail(self.repo,self.first,'../secret')
        with self.assertRaises(ValueError): h.safe_path(self.repo,'assets/media/../../secret')
        self.write('_posts/a.md','one');a=self.commit('Post'); (self.repo/'_posts/a.md').unlink(); (self.repo/'_posts/a.md').symlink_to(self.repo/'silo.version.json')
        with self.assertRaisesRegex(ValueError,'Symbolic'): h.file_detail(self.repo,a,'_posts/a.md')


if __name__=='__main__': unittest.main()
