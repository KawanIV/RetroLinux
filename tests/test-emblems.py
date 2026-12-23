import unittest, tempfile, os, sys, json, struct, zlib
from pathlib import Path
from unittest.mock import patch
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'config/includes.chroot/usr/local/bin'))
import retrolinux_emblems as e
import retrolinux_profiles as p
class Emblems(unittest.TestCase):
    def test_atlas_and_names(self):
        raw=e.ATLAS.read_bytes()
        self.assertEqual(raw[:8],b'\x89PNG\r\n\x1a\n')
        self.assertEqual(struct.unpack('>II',raw[16:24]),(256,256))
        self.assertEqual(len(set(e.names())),64)
        self.assertEqual(len(e.names()),64)
    def test_safe_persistence(self):
        with tempfile.TemporaryDirectory() as h,patch.dict(os.environ,{'HOME':h}):
            old=p.profile()/'avatar-v3';p.atomic(old,'1 2 3')
            self.assertEqual(e.load(),0)
            for i in range(64):
                e.save('default',i);self.assertEqual(e.load(),i)
            for invalid in (-1,64,'1',None,True):
                with self.assertRaises(ValueError):e.save('default',invalid)
            self.assertEqual(e.load(),63)
            self.assertEqual(old.read_text(),'1 2 3')
            p.atomic(p.profile()/'emblem','corrompido')
            self.assertEqual(e.load(),0)
if __name__=='__main__':unittest.main()
