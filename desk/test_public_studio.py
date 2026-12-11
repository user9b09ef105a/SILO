import copy
import json
import tempfile
import unittest
from pathlib import Path
from public_studio import defaults, validate, read, save

class PublicStudioTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.repo=Path(self.temp.name)
        self.cfg=defaults()
    def tearDown(self): self.temp.cleanup()
    def test_names_and_klaus_legacy_roundtrip(self):
        legacy=copy.deepcopy(self.cfg); legacy.pop('names'); legacy.pop('klaus')
        migrated=validate(self.repo,legacy)
        self.assertTrue(migrated['klaus']); self.assertEqual(migrated['names']['space']['en'],'')
        migrated['names']['space']={'en':'Field Notes','fa':'یادداشت‌ها'}; migrated['klaus']=False
        self.assertEqual(save(self.repo,migrated),read(self.repo))
        self.assertEqual(read(self.repo)['names']['space']['en'],'Field Notes')
        self.assertFalse(read(self.repo)['klaus'])
        migrated['names']['space']['en']='x'*81
        with self.assertRaises(ValueError): validate(self.repo,migrated)

    def test_static_defaults(self):
        self.assertTrue(read(self.repo)['master'])
        self.assertTrue(all(v['enabled'] for v in self.cfg['features'].values()))
    def test_toolkit_discovery_controls(self):
        for k in ('cube','farm','retro'):
            self.assertTrue(self.cfg['tools'][k])
            self.cfg['tools'][k]=False
        self.assertEqual(save(self.repo,self.cfg),read(self.repo))
        for k in ('cube','farm','retro'):
            self.assertFalse(read(self.repo)['tools'][k])
        for k in ('cube','farm','retro'):
            del self.cfg['tools'][k]
        self.assertTrue(all(validate(self.repo,self.cfg)['tools'][k] for k in ('cube','farm','retro')))
        self.cfg['tools']['unknown']=True
        with self.assertRaises(ValueError): validate(self.repo,self.cfg)
    def test_retired_controls_and_category_migration(self):
        self.cfg['tools'].update(converter=True,occasions=True)
        self.cfg['names']['converter']={'en':'Old','fa':'Old'}
        cat=next(f for f in self.cfg['forms']['proposal'] if f['id']=='category')
        cat['options'].append({'en':'Strategy','fa':'راهبرد'})
        result=save(self.repo,self.cfg)
        self.assertNotIn('converter',result['tools']); self.assertNotIn('occasions',result['tools'])
        self.assertNotIn('converter',result['names']); self.assertTrue(result['tools']['strategy'])
        self.assertNotIn('Strategy',[o['en'] for f in result['forms']['proposal'] if f['id']=='category' for o in f['options']])
    def test_connect_migration(self):
        for k in ('cooperate','solutions','terminal','space'):
            del self.cfg['features'][k];del self.cfg['panels'][k]
        v=validate(self.repo,self.cfg)
        for k in ('cooperate','solutions','terminal','space'):
            self.assertTrue(v['features'][k]['enabled'])
        v['features']['terminal']['enabled']=False
        self.assertFalse(save(self.repo,v)['features']['terminal']['enabled'])
    def test_roundtrip(self):
        self.cfg['master']=True; self.cfg['features']['graph']['enabled']=True
        self.assertEqual(save(self.repo,self.cfg),read(self.repo))
    def test_schedule(self):
        self.cfg['features']['graph'].update(starts='2026-12-01T12:00:00Z',ends='2026-12-01T11:00:00Z')
        with self.assertRaises(ValueError): validate(self.repo,self.cfg)
    def test_schema_rejects_secrets(self):
        self.cfg['token']='private'
        with self.assertRaises(ValueError): validate(self.repo,self.cfg)
    def test_strict_booleans(self):
        self.cfg['master']='true'
        with self.assertRaises(ValueError): validate(self.repo,self.cfg)
    def test_external_banner_rejected(self):
        self.cfg['panels']['graph'].update(mode='custom',image='https://example.com/image.png')
        with self.assertRaises(ValueError): validate(self.repo,self.cfg)
    def test_local_banner(self):
        path=self.repo/'assets/media/test.png';path.parent.mkdir(parents=True);path.write_bytes(b'\x89PNG\r\n\x1a\n')
        self.cfg['panels']['graph'].update(mode='custom',image='/assets/media/test.png')
        self.assertEqual(validate(self.repo,self.cfg)['panels']['graph']['image'],'/assets/media/test.png')
    def test_graph_dedup(self):
        self.cfg['graph']['links']=[{'a':'/a/','b':'/b/'},{'a':'/b/','b':'/a/'}]
        self.assertEqual(len(validate(self.repo,self.cfg)['graph']['links']),1)
    def test_removed_live_schema_rejected(self):
        self.cfg['records']={'rooms':[]}
        with self.assertRaises(ValueError): validate(self.repo,self.cfg)
    def test_save_is_atomic_on_invalid_config(self):
        save(self.repo,self.cfg); prior=(self.repo/'_data/public_access.json').read_bytes()
        self.cfg['features']['graph']['enabled']='yes'
        with self.assertRaises(ValueError): save(self.repo,self.cfg)
        self.assertEqual(prior,(self.repo/'_data/public_access.json').read_bytes())
    def test_invalid_banner_upload(self):
        class Upload:
            name='x.png';size=3
            def read(self,n):return b'bad'
        with self.assertRaises(ValueError):save(self.repo,self.cfg,{'banner_graph':Upload()})
        self.assertFalse((self.repo/'_data/public_access.json').exists())
    def test_valid_banner_upload(self):
        class Upload:
            name='x.png';size=8
            def read(self,n):return b'\x89PNG\r\n\x1a\n'
        result=save(self.repo,self.cfg,{'banner_graph':Upload()}); banner=result['panels']['graph']
        self.assertEqual(banner['mode'],'custom')
        self.assertTrue((self.repo/banner['image'].lstrip('/')).is_file())
        self.assertEqual(result,read(self.repo))

    def test_form_customization_and_legacy_migration(self):
        legacy=copy.deepcopy(self.cfg);del legacy['forms'];del legacy['audio_icon']
        self.assertEqual(validate(self.repo,legacy),self.cfg)
        self.cfg['forms']['proposal']=[{'id':'priority','en':'Priority','fa':'اولویت','type':'select','required':True,'max':100,'options':[{'en':'Normal','fa':'عادی'},{'en':'Urgent','fa':'فوری'}]}]
        self.cfg['audio_icon']='waveform'
        self.assertEqual(save(self.repo,self.cfg),read(self.repo))
        for change in ({'type':'html'},{'id':'<script>'},{'required':'yes'},{'options':[]},{'max':10001}):
            bad=copy.deepcopy(self.cfg);bad['forms']['proposal'][0].update(change)
            with self.assertRaises(ValueError):validate(self.repo,bad)
        bad=copy.deepcopy(self.cfg);bad['forms']['proposal']*=2
        with self.assertRaises(ValueError):validate(self.repo,bad)
        bad=copy.deepcopy(self.cfg);bad['audio_icon']='javascript:alert(1)'
        with self.assertRaises(ValueError):validate(self.repo,bad)
    def test_default_form_sources_match(self):
        root=Path(__file__).resolve().parents[1]
        self.assertEqual(json.loads((root/'assets/js/correspondence-defaults.json').read_text()), self.cfg['forms'])

if __name__=='__main__':unittest.main()
