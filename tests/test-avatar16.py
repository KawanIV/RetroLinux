import os,sys,subprocess,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"config/includes.chroot/usr/local/bin"))
import retrolinux_avatar16 as art
class Avatar16(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();p=Path(cls.temp.name)
        (p/"test.cpp").write_text('''#include "avatar16.hpp"
#include <iostream>
int main(int argc,char** args){if(argc!=avatar16::field_count+2)return 2;avatar16::Values a{};for(int i=0;i<avatar16::field_count;i++)a[i]=std::stoi(args[i+2]);for(auto px:avatar16::pixels(a)){std::cout.put(char(px));std::cout.put(char(px>>8));std::cout.put(char(px>>16));std::cout.put(char(px>>24));}}''')
        cls.bin=str(p/"test")
        subprocess.run(["g++","-std=c++17","-O2","-I",str(ROOT/"src"),str(p/"test.cpp"),"-o",cls.bin],check=True)
    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()
    def test_native_art_and_option_variation(self):
        self.assertEqual(len(art.COUNTS),31)
        with patch.dict(os.environ,{"RETROLINUX_AVATAR_RENDERER":self.bin}):
            default=[0]*31;im=art.bgra(default)
            self.assertEqual(len(im),64*64*4);self.assertEqual(im[3],0)
            self.assertGreater(sum(v==255 for v in im[3::4]),500)
            # All these controls must really change the artwork, not be decorative.
            for field in (0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,30):
                variants=set()
                for value in range(art.COUNTS[field]):
                    a=default.copy();a[field]=value;variants.add(art.bgra(a))
                self.assertGreater(len(variants),1,msg=str(art.FIELDS[field]))
            a=default.copy();a[28]=1;b=a.copy();b[29]=2
            self.assertNotEqual(art.bgra(a),art.bgra(b))
            self.assertEqual(art.bgra(a)[3],255)
    def test_persistence_and_migration(self):
        with tempfile.TemporaryDirectory() as h,patch.dict(os.environ,{"HOME":h}):
            import retrolinux_profiles as p
            f=p.profile()
            p.atomic(f/"avatar-v2","1 2 3 7 4 2 1 0 1 1 3 2")
            before=art.values();self.assertEqual(before[0],1);self.assertEqual(before[3],3);self.assertEqual(before[12],6)
            before[30]=1;p.atomic(f/"avatar-v3"," ".join(map(str,before)))
            self.assertEqual(art.values(),before)
            self.assertEqual(len(art.sanitized([999]*31)),31)
if __name__=="__main__":unittest.main()
