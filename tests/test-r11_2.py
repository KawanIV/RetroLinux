import os, pathlib, subprocess, tempfile, unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
BIN=ROOT/'config/includes.chroot/usr/local/bin'
class Revision(unittest.TestCase):
 def test_viewport_area_and_input(self):
  # Compile the real geometry code in isolation: requires no SDL development headers.
  s=(ROOT/'src/main.cpp').read_text()
  # Keep the geometry-only fixture independent from SDL surface operations.
  geom=(s[s.index('bool contains('):s.index('bool presentScaledDamage(')]
        +s[s.index('bool logicalPoint('):s.index('const SDL_Color ink')])
  code='''#include <cstdint>
#include <cassert>
#include <array>
struct SDL_Rect{int x,y,w,h;};
'''+geom+'''
int main(){
 for(auto d:{std::array<int,2>{2560,1080},std::array<int,2>{1920,1080},std::array<int,2>{1024,768},std::array<int,2>{1366,768},std::array<int,2>{1080,1920}}){
  int w=d[0],h=d[1];long long area=0;assert(presentLayout(w,h,[&](SDL_Rect src,SDL_Rect q){
    assert(src.x>=0&&src.y>=0&&src.x+src.w<=1280&&src.y+src.h<=720);
    assert(q.x>=0&&q.y>=0&&q.x+q.w<=w&&q.y+q.h<=h);
    area+=1LL*q.w*q.h;return true;
  }));assert(area==1LL*w*h);
  auto q=viewport(w,h);int x=q.x+q.w/2,y=q.y+q.h/2;assert(logicalPoint(w,h,x,y));assert(x>=639&&x<=640&&y>=359&&y<=360);
 }
}
'''
  with tempfile.TemporaryDirectory() as t:
   p=pathlib.Path(t)/'geometry.cpp';p.write_text(code);out=p.with_suffix('')
   subprocess.run(['g++','-std=c++17',str(p),'-o',str(out)],check=True);subprocess.run([str(out)],check=True)
 def test_theme_scope(self):
  with tempfile.TemporaryDirectory() as t:
   home=pathlib.Path(t);env={**os.environ,'HOME':t};env.pop('GTK_THEME',None);env.pop('RETROLINUX_FORCE_CLASSIC',None)
   run=lambda:subprocess.check_output([str(BIN/'retrolinux-themed'),'sh','-c','printf %s "${GTK_THEME:-native}"'],env=env,text=True)
   self.assertEqual(run(),'RetroLinux')
   f=home/'.config/retrolinux/theme';f.parent.mkdir(parents=True);f.write_text('classic\n')
   self.assertEqual(run(),'native')
 def test_openbox_theme_session_only(self):
  with tempfile.TemporaryDirectory() as t:
   home=pathlib.Path(t);env={**os.environ,'HOME':t};env.pop('RETROLINUX_FORCE_CLASSIC',None)
   rc=home/'.config/openbox/rc.xml';rc.parent.mkdir(parents=True)
   original='<openbox_config xmlns="http://openbox.org/3.4/rc"><theme><name>ClassicTheme</name></theme><keyboard><keybind key="A-F4"/></keyboard></openbox_config>'
   rc.write_text(original);out=home/'session.xml'
   run=lambda:subprocess.run([str(BIN/'retrolinux-window-theme'),str(out)],env=env,check=True)
   run();self.assertIn('<name>RetroLinux</name>',out.read_text());self.assertIn('A-F4',out.read_text());self.assertEqual(rc.read_text(),original)
   f=home/'.config/retrolinux/theme';f.parent.mkdir(parents=True);f.write_text('classic\n')
   run();self.assertIn('<name>ClassicTheme</name>',out.read_text());self.assertEqual(rc.read_text(),original)
 def test_boot_and_animation_contract(self):
  s=(ROOT/'src/main.cpp').read_text();d=(ROOT/'src/dashboard.hpp').read_text();session=(BIN/'retrolinux-session').read_text()
  self.assertIn('RETROLINUX_LOADING_READY',s);self.assertIn('retrolinux-loading',session)
  self.assertIn('beginTileMotion()',d);self.assertIn('pendingLaunch',s);self.assertIn('frameCostMs',d)
if __name__=='__main__':unittest.main()
