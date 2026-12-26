#!/usr/bin/env python3
"""Copy only user-supplied test ROMs, never download internet content."""
import pathlib,sys,shutil
src=pathlib.Path(sys.argv[1]);dst=sys.argv[2];files=[]
for console,exts in {'NES':{'.nes'},'N64':{'.n64','.z64','.v64'}}.items():
    folder=src/console
    selected=[f for f in folder.iterdir() if f.is_file() and not f.is_symlink() and f.suffix.lower() in exts and 0<f.stat().st_size<=128*1024**2] if folder.is_dir() and not folder.is_symlink() else []
    for f in selected:
        if len(f.name)>200 or any(ord(i)<32 for i in f.name):raise SystemExit('Nome inválido')
        files.append((console,f))
if not files:raise SystemExit('Nenhuma ROM de teste válida nas pastas NES ou N64.')
if dst=='--validate':print('ROMs privadas locais validadas por extensão e tamanho.');sys.exit()
for console,f in files:
    q=pathlib.Path(dst)/console/f.name;q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,q)
print('ISO privada de testes: não distribuir.')
