import copy
import io
import json
import tempfile
import unittest
from pathlib import Path
from space_studio import defaults, read, result, save, upload, remove_media, link, validate, ROOT

class Upload(io.BytesIO):
    def __init__(self,name,data):
        super().__init__(data); self.name=name; self.size=len(data)

class SpaceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.repo=Path(self.temp.name)
        self.data=defaults()
    def tearDown(self): self.temp.cleanup()
    def post(self,**changes):
        p={'id':'fixture-post','channel':'statements','kind':'statement','title':'','body':'A bilingual thought.','lang':'en','tags':['engineering'],'date':'2026-12-02T10:00:00Z','pinned':True,'media':[],'url':'','link_title':'','link_description':''}
        p.update(changes);return p
    def write(self): return save(self.repo,self.data,result(self.repo)['revision'])
    def test_clean_defaults(self):
        self.assertEqual(read(self.repo),self.data)
        factory=Path(__file__).resolve().parents[1]/'assets/js/space-defaults.json'
        self.assertEqual(json.loads(factory.read_text()),self.data)
        self.assertEqual(result(self.repo)['files'],[])
        self.assertFalse((self.repo/ROOT).exists())
    def test_create_edit_pin_delete_and_conflict(self):
        revision=result(self.repo)['revision'];self.data['posts']=[self.post()]
        res=save(self.repo,self.data,revision)
        self.assertEqual(res['catalog']['posts'][0]['pinned'],True)
        self.data['posts'][0].update(body='تغییر',lang='fa',pinned=False)
        with self.assertRaises(ValueError):save(self.repo,self.data,revision)
        self.write();self.assertEqual(read(self.repo)['posts'][0]['body'],'تغییر')
        self.data['posts']=[];self.write();self.assertEqual(read(self.repo)['posts'],[])
    def test_media_and_format(self):
        image=upload(self.repo,Upload('photo.png',b'\x89PNG\r\n\x1a\nfixture'))['uploaded']
        video=upload(self.repo,Upload('movie.mp4',b'\0\0\0\x18ftypisom'))['uploaded']
        audio=upload(self.repo,Upload('voice.mp3',b'ID3fixture'))['uploaded']
        self.data['channels'].append(dict(id='photography',category='engineering',en='Custom image channel',fa='تصویر',kind='image',visible=True))
        self.data['posts']=[self.post(channel='photography',kind='image',media=[image])]
        self.write()
        with self.assertRaises(ValueError):remove_media(self.repo,image)
        self.data['posts'][0]['media'].append(video)
        with self.assertRaises(ValueError):self.write()
        self.data['posts'][0].update(channel='perspectives',kind='mixed',media=[image,video,audio],url='/library/')
        self.write();self.assertEqual(len(result(self.repo)['files']),3)
        self.data['posts']=[];self.write();remove_media(self.repo,video)
        self.assertEqual(len(result(self.repo)['files']),2)
    def test_channel_integrity(self):
        self.data['posts']=[self.post()]
        self.data['channels'][0]['kind']='image'
        with self.assertRaises(ValueError):self.write()
        self.data['channels'][0]['kind']='statement'
        self.data['categories']=self.data['categories'][1:]
        with self.assertRaises(ValueError):self.write()
        self.data=defaults();self.data['channels'].append(copy.deepcopy(self.data['channels'][0]))
        with self.assertRaises(ValueError):self.write()
    def test_reference_safety(self):
        for v in ['javascript:alert(1)','//example.com/a','/.silo/secret','/_drafts/a','/desk-preview/foo/','/assets/silo-desk-preview/a.png','/a/../b','/a/%2e%2e/b','https://user:pass@example.com/','http://example.com/']:
            with self.assertRaises(ValueError,msg=v):link(v)
        for v in ['/library/','/space/#post-abc','/assets/media/report.pdf','https://example.com/path']:
            self.assertEqual(link(v),v)
        self.data['posts']=[self.post(channel='references',kind='link',body='',url='/library/')];self.write()
    def test_invalid_media_and_atomicity(self):
        for name,data in [('bad.svg',b'<svg/>'),('bad.png',b'not image'),('bad.mp3',b'not audio')]:
            with self.assertRaises(ValueError):upload(self.repo,Upload(name,data))
        self.data['posts']=[self.post()];self.write();before=(self.repo/ROOT/'catalog.json').read_bytes()
        self.data['posts'][0]['body']='x'*501
        with self.assertRaises(ValueError):self.write()
        self.assertEqual(before,(self.repo/ROOT/'catalog.json').read_bytes())
        with self.assertRaises(ValueError):remove_media(self.repo,'../catalog.json')
    def test_symlink_rejected(self):
        (self.repo/'assets/media').mkdir(parents=True)
        (self.repo/ROOT).symlink_to(self.repo,target_is_directory=True)
        with self.assertRaises(ValueError):result(self.repo)
    def test_visibility_and_structure_roundtrip(self):
        self.data['categories'][0]['visible']=False;self.data['channels'][0]['visible']=False
        self.data['posts']=[self.post()];self.write()
        self.assertFalse(read(self.repo)['channels'][0]['visible'])
        self.assertEqual(len(read(self.repo)['posts']),1) # presentation is not deletion or access control

if __name__=='__main__':unittest.main()
