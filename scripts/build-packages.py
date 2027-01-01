#!/usr/bin/env python3
"""Package owned RetroLinux files, not Debian or user-owned files.
Every build emits a complete component set; clients compare content digests.
"""
import hashlib,json,os,shutil,subprocess,sys,tempfile
from pathlib import Path
root=Path(sys.argv[1]);dest=Path(sys.argv[2]);dest.mkdir(parents=True,exist_ok=True)
version=os.environ.get('RETROLINUX_PACKAGE_VERSION','0.1.13.5')
revision=root/'usr/local/share/retrolinux/version'
revision.parent.mkdir(parents=True,exist_ok=True);revision.write_text(version+'\n')
groups={
 'interface':['usr/local/bin/retrolinux-menu'],
 'resources':['usr/local/share/retrolinux','usr/share/retrolinux'],
 'tools':['usr/local/bin','usr/local/libexec'],
 # Own cores and the unique Retro64 info; Debian's core metadata stays with apt.
 'cores':['usr/lib/retrolinux/cores','usr/share/libretro/info/retro64_fbconv_libretro.info'],
 'modern':['opt/retrolinux/modern']}
def hashfile(f,algorithm='sha256'):
    with f.open('rb') as s:return hashlib.file_digest(s,algorithm).hexdigest()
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
        # dpkg -V uses md5sums; manifest SHA-256 authenticates the complete
        # signed package, and these per-file sums verify installed contents.
        paths_to_verify=[q for q in sorted(base.rglob('*')) if q.is_file() and not q.is_relative_to(base/'DEBIAN')]
        (base/'DEBIAN/md5sums').write_text(''.join(hashfile(q,'md5')+'  '+str(q.relative_to(base))+'\n' for q in paths_to_verify))
        target=dest/(package+'_'+version+'_amd64.deb')
        subprocess.run(['dpkg-deb','--root-owner-group','-Zzstd','--build',str(base),str(target)],check=True)
    manifest['components'].append({'name':name,'package':package,'file':target.name,'sha256':hashfile(target),'content':content,'size':target.stat().st_size})
(dest/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
