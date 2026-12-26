import os,sys,tempfile,unittest,zipfile,stat,runpy,subprocess
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
BIN=ROOT/'config/includes.chroot/usr/local/bin'
sys.path.insert(0,str(BIN))
import retrolinux_import as imp
import retrolinux_profiles as p
class Import(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.env=patch.dict(os.environ,{'HOME':self.tmp.name});self.env.start();self.addCleanup(self.env.stop)
        self.d=imp.downloads();self.d.mkdir(parents=True)
    def rom(self,name,content):
        f=self.d/name;f.write_bytes(content);return f
    def test_nes_and_duplicate(self):
        f=self.rom('Teste.nes',b'NES\x1a'+bytes(128))
        result=imp.prepare(f)
        self.assertIn('Jogo importado',result[0])
        self.assertTrue(f.is_file())
        self.assertEqual((imp.root()/'Jogos/NES/Teste.nes').read_bytes(),f.read_bytes())
        other=self.rom('Outro nome.nes',f.read_bytes())
        self.assertIn('já existe',imp.prepare(other)[0])
        self.assertEqual(len(list((imp.root()/'Jogos/NES').glob('*.nes'))),1)
    def test_ambiguous_and_defer(self):
        f=self.rom('Disco.iso',bytes(128))
        imp.prepare(f);job=imp.pending()[0]
        self.assertIn('PS1',job['choices'])
        self.assertIn('PS2',job['choices'])
        imp.resolve(job['id'],defer=True)
        self.assertEqual(imp.pending(),[])
        self.assertEqual(len(imp.pending(True)),1)
        imp.resolve(job['id'],'PS2')
        self.assertTrue((imp.root()/'Jogos/PS2/Disco.iso').exists())
        self.assertTrue(f.exists())
    def test_archive_group_and_security(self):
        f=self.d/'Discos.zip'
        with zipfile.ZipFile(f,'w') as z:
            z.writestr('Game Disc 1.cue','FILE "Game Disc 1.bin" BINARY\n')
            z.writestr('Game Disc 1.bin',b'1'*128)
            z.writestr('Game Disc 2.cue','FILE "Game Disc 2.bin" BINARY\n')
            z.writestr('Game Disc 2.bin',b'2'*128)
        imp.prepare(f);job=imp.pending()[0]
        self.assertTrue(job['primary'].endswith('.m3u'))
        self.assertEqual(len(job['files']),5)
        imp.resolve(job['id'],'PS1')
        folder=next((imp.root()/'Jogos/PS1').iterdir())
        self.assertTrue((folder/'.retrolinux-entry').read_text().endswith('.m3u'))
        self.assertEqual(len(list(folder.glob('*.bin'))),2)
        f=self.d/'unsafe.zip'
        with zipfile.ZipFile(f,'w') as z:z.writestr('../escape.nes',b'NES\x1a')
        with self.assertRaises(ValueError):imp.prepare(f)
        self.assertFalse((imp.root()/'escape.nes').exists())
        f=self.d/'links.zip'
        with zipfile.ZipFile(f,'w') as z:
            i=zipfile.ZipInfo('link.nes');i.create_system=3;i.external_attr=(stat.S_IFLNK|0o777)<<16;z.writestr(i,'/etc/passwd')
        with self.assertRaises(ValueError):imp.prepare(f)
    def test_missing_disc_and_cancel(self):
        f=self.rom('Missing.cue',b'FILE "missing.bin" BINARY\n')
        with self.assertRaises(ValueError):imp.prepare(f)
        g=self.rom('Ambiguous.bin',bytes(64));imp.prepare(g)
        item=imp.pending()[0];imp.resolve(item['id'])
        self.assertTrue(g.exists());self.assertFalse(imp.pending(True))
    def test_archive_single_and_picker(self):
        f=self.d/'Games.zip'
        with zipfile.ZipFile(f,'w') as z:
            z.writestr('S/N64.z64',b'\x80\x37\x12\x40'+bytes(64))
            z.writestr('README.txt','Example only')
        imp.prepare(f);self.assertTrue((imp.root()/'Jogos/N64/N64.z64').is_file())
        f=self.rom('Disc.iso',bytes(256))
        imp.prepare(f);item=imp.pending()[0]
        panel=runpy.run_path(str(BIN/'retrolinux-import-panel'))
        out=Path(self.tmp.name)/'preview.png';panel['export'](out,item,2);self.assertGreater(out.stat().st_size,1000)
    def test_auto_setting(self):
        env=os.environ.copy()
        out=subprocess.check_output([str(BIN/'retrolinux-native'),'list','retrolinux-art'],env=env,text=True)
        self.assertIn('auto-import',out)
        subprocess.run([str(BIN/'retrolinux-native'),'act','retrolinux-art','auto-import'],input='false',text=True,check=True,stdout=subprocess.DEVNULL,env=env)
        self.assertEqual(p.read(p.base()/'auto-import'),'false')
if __name__=='__main__':unittest.main()
