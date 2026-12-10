import io
import tempfile
import unittest
from pathlib import Path
from soundtrack import upload,remove,tracks,slug,MAX_TRACKS,MAX_BYTES

class File(io.BytesIO):
    def __init__(self,name,data=b'ID3'+b'\x00'*32):
        super().__init__(data); self.name=name;self.size=len(data)

class SoundtrackTests(unittest.TestCase):
    def test_limit_and_removal(self):
        with tempfile.TemporaryDirectory() as t:
            repo=Path(t)
            self.assertEqual(tracks(repo),[])
            for i in range(MAX_TRACKS):upload(repo,File(f'Track {i}.mp3'))
            self.assertEqual(len(tracks(repo)),5)
            with self.assertRaises(ValueError):upload(repo,File('extra.mp3'))
            remove(repo,'track-0.mp3');upload(repo,File('extra.mp3'))
            self.assertEqual(len(tracks(repo)),5)
    def test_invalid_and_duplicate(self):
        with tempfile.TemporaryDirectory() as t:
            repo=Path(t)
            for name in ('../bad.mp3','x.wav','CON.mp3'):
                with self.assertRaises(ValueError):upload(repo,File(name))
            with self.assertRaises(ValueError):upload(repo,File('fake.mp3',b'not mp3'))
            upload(repo,File('First.mp3'))
            with self.assertRaises(ValueError):upload(repo,File('FIRST.mp3'))
            with self.assertRaises(ValueError):remove(repo,'../first.mp3')
            self.assertEqual(len(tracks(repo)),1)
    def test_symlink(self):
        with tempfile.TemporaryDirectory() as t:
            repo=Path(t);root=repo/'assets/media';root.mkdir(parents=True)
            (root/'soundtrack').symlink_to(repo,target_is_directory=True)
            with self.assertRaises(ValueError):tracks(repo)
