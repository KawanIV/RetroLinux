#!/usr/bin/env python3
"""Package owned RetroLinux files, not Debian or user-owned files.
Every build emits a complete component set; clients compare content digests.
"""
import hashlib,json,os,shutil,subprocess,sys,tempfile
from pathlib import Path
root=Path(sys.argv[1]);dest=Path(sys.argv[2]);dest.mkdir(parents=True,exist_ok=True)
version=os.environ.get('RETROLINUX_PACKAGE_VERSION','0.1.12.1')
groups={
 'interface':['usr/local/bin/retrolinux-menu'],
 'resources':['usr/local/share/retrolinux','usr/share/retrolinux'],
 'tools':['usr/local/bin','usr/local/libexec'],
 # Only own cores; Debian libretro-info is deliberately left with apt.
 'cores':['usr/lib/retrolinux/cores'],
 'modern':['opt/retrolinux/modern']}
def hashfile(f):
    with f.open('rb') as s:return hashlib.file_digest(s,'sha256').hexdigest()
manifest={'schema':1,'version':version,'components':[]}
for name,paths in groups.items():
    files=[]
    for rel in paths:
        q=root/rel
        for f in ([q] if q.is_file() else sorted(q.rglob('*')) if q.exists() else []):
            if not f.is_file() or f.is_symlink() or '__pycache__' in f.parts or f.suffix=='.pyc':continue
            r=f.relative_to(root)
            if name=='tools' and str(r)=='usr/local/bin/retrolinux-menu':continue
            files.append((f,r))
    if not files:raise SystemExit('Componente ausente: '+name)
    digest=hashlib.sha256()
    for f,r in files:digest.update((str(r)+'\0'+hashfile(f)+'\n').encode())
    content=digest.hexdigest()
    package='retrolinux-'+name
    with tempfile.TemporaryDirectory() as temp:
        base=Path(temp)
        for f,r in files:
            q=base/r;q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,q)
        marker=base/'usr/local/share/retrolinux/components'/name
        marker.parent.mkdir(parents=True,exist_ok=True);marker.write_text(content+'\n')
        control=base/'DEBIAN/control';control.parent.mkdir()
        control.write_text(f'Package: {package}\nVersion: {version}\nArchitecture: amd64\nMaintainer: RetroLinux Project\nDescription: RetroLinux {name}\n')
        target=dest/(package+'_'+version+'_amd64.deb')
        subprocess.run(['dpkg-deb','--root-owner-group','-Zzstd','--build',str(base),str(target)],check=True)
    manifest['components'].append({'name':name,'package':package,'file':target.name,'sha256':hashfile(target),'content':content,'size':target.stat().st_size})
(dest/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
