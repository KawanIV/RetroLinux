"""Both actual renderers share exactly the same original indexed artwork."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'config/includes.chroot/usr/local/bin'))
import retrolinux_avatar as art

class AvatarTest(unittest.TestCase):
    def test_palette_and_styles(self):
        default=art.rgb([0,0,0,0,0])
        self.assertEqual(len(default),48*48*3)
        for field,n in enumerate((6,6,6,6,4)):
            variants=set()
            for i in range(n):
                v=[0]*5;v[field]=i;variants.add(art.rgb(v))
            self.assertEqual(len(variants),n)
        self.assertEqual(art.rgb([-4]*5),default)
        self.assertEqual(art.rgb([8]*5),art.rgb([5,5,5,5,3]))
    def test_sdl_gtk_pixel_parity(self):
        cases=[[0]*5,[1]*5]+[[i,(i+2)%6,(i+3)%6,(i+4)%6,i%4] for i in range(6)]
        with tempfile.TemporaryDirectory() as tmp:
            cpp=Path(tmp)/'check.cpp';ex=Path(tmp)/'check'
            cpp.write_text('''#include "avatars.hpp"
#include <iostream>
int main(){std::array<int,5> v{};while(std::cin>>v[0]>>v[1]>>v[2]>>v[3]>>v[4]){
 for(auto p:rlavatar::pixels(v)){std::cout.put(char(p>>16));std::cout.put(char(p>>8));std::cout.put(char(p));}
}}
''')
            subprocess.run([os.environ.get('CXX','g++'),'-std=c++17','-I',str(ROOT/'src'),str(cpp),'-o',str(ex)],check=True)
            stdin=''.join(' '.join(map(str,v))+'\n' for v in cases)
            result=subprocess.run([str(ex)],input=stdin.encode(),capture_output=True,check=True)
            self.assertEqual(result.stdout,b''.join(art.rgb(v) for v in cases))

if __name__=='__main__': unittest.main()
