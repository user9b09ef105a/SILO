import json, tempfile, subprocess, unittest, zipfile
from pathlib import Path
from lifecycle import snapshot,verify,prepare,compare,exposure,valid,REQUIRED
class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name);self.repo=self.root/'repo';self.repo.mkdir()
        for p in REQUIRED:
            f=self.repo/p;f.parent.mkdir(parents=True,exist_ok=True);f.write_text('{}')
        (self.repo/'silo.version.json').write_text('{"version":"1.54.0"}')
        (self.repo/'.gitignore').write_text('_drafts/*\n.silo/\n')
        for p,data in [('_posts/a.md','old'),('assets/media/a.png','image'),('assets/media/b.png','unused'),('README.md','/assets/media/a.png')]:
            f=self.repo/p;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(data)
        self.git('init','-q');self.git('config','user.email','fixture@example.com');self.git('config','user.name','Fixture');self.git('config','commit.gpgsign','false');self.git('add','.');self.git('commit','-qm','initial')
        (self.repo/'_drafts').mkdir();(self.repo/'_drafts/private.md').write_text('private')
    def git(self,*a):subprocess.check_call(['git','-C',str(self.repo),*a],stdout=subprocess.DEVNULL)
    def test_roundtrip(self):
        a=self.root/'a.zip';m=snapshot(self.repo,a,True);self.assertEqual(m,verify(a));d=self.root/'restored';prepare(a,d);self.assertEqual((d/'_drafts/private.md').read_text(),'private');self.assertFalse((d/'.git').exists());self.assertEqual((d/'_posts/a.md').read_text(),'old')
        b=self.root/'baseline';prepare(a,b,baseline=True,exclude=['assets/media/b.png']);self.assertFalse((b/'_drafts/private.md').exists());self.assertFalse((b/'assets/media/b.png').exists());self.assertFalse((b/'.git').exists());self.assertFalse((b/'.silo').exists())
        with self.assertRaises(FileExistsError):prepare(a,b)
    def test_selective_and_compare(self):
        a=self.root/'a.zip';snapshot(self.repo,a);(self.repo/'_data/profile.json').write_text('{"name":"New"}');(self.repo/'_posts/a.md').write_text('new')
        with self.assertRaises(ValueError):snapshot(self.repo,self.root/'dirty.zip')
        b=self.root/'b.zip';snapshot(self.repo,b,include_local=True);self.assertEqual(compare(a,b)['changed'],['_data/profile.json','_posts/a.md']);d=self.root/'selective';prepare(b,d,['profile'],a);self.assertEqual((d/'_posts/a.md').read_text(),'old');self.assertEqual(json.loads((d/'_data/profile.json').read_text())['name'],'New')
        with self.assertRaises(ValueError):prepare(b,self.root/'incomplete',['profile'])
        (self.repo/'README.md').write_text('uncommitted source')
        with self.assertRaises(ValueError):snapshot(self.repo,self.root/'bad.zip',include_local=True)
    def test_bad_zip_and_paths(self):
        a=self.root/'a.zip';snapshot(self.repo,a);b=self.root/'bad.zip'
        with zipfile.ZipFile(a) as src,zipfile.ZipFile(b,'w') as dst:
            for i in src.infolist():dst.writestr(i.filename,b'bad' if i.filename=='files/_posts/a.md' else src.read(i))
        with self.assertRaises(ValueError):verify(b)
        with zipfile.ZipFile(a) as src,zipfile.ZipFile(self.root/'extra.zip','w') as dst:
            for i in src.infolist():dst.writestr(i.filename,src.read(i))
            dst.writestr('../escape','bad')
        with self.assertRaises(ValueError):verify(self.root/'extra.zip')
        for p in ['../bad','a/../../b','C:/x','a\\x','.git/config','a/.env','a/CON.txt','a/abc.','a/foo?bar','a/id_ed25519','a/x.pem']:
            with self.assertRaises(ValueError):valid(p)
    def test_exposure(self):
        e=exposure(self.repo);self.assertEqual(e['possible_unused'],['assets/media/b.png'])
    def test_no_drafts_default(self):
        a=self.root/'a.zip';m=snapshot(self.repo,a);self.assertFalse(any(e['group']=='drafts' for e in m['files']))
        with self.assertRaises(ValueError):snapshot(self.repo,self.repo/'state.zip')
    def test_missing_required_exclusion(self):
        a=self.root/'a.zip';snapshot(self.repo,a)
        with self.assertRaises(ValueError):prepare(a,self.root/'bad',exclude=['_data/profile.json'])
if __name__=='__main__':unittest.main()
