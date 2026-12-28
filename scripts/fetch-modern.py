#!/usr/bin/env python3
"""Resolve official GitHub release assets, validate publisher SHA256, keep build manifest."""
import hashlib,json,os,re,subprocess,sys,zipfile
from pathlib import Path
dest=Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=True)
specs=[
 ("pcsx2","PCSX2/pcsx2",r"(?i)linux.*(?:x64|x86_64).*\.appimage$|(?i:linux.*\.appimage$)","pcsx2.AppImage"),
 ("rpcs3","RPCS3/rpcs3-binaries-linux",r"(?i)linux64.*\.appimage$|(?i:linux.*\.appimage$)","rpcs3.AppImage"),
 ("xenia","xenia-project/release-builds-windows",r"^xenia_master\.zip$","xenia.zip")]
def curl(url,path):
    subprocess.run(["curl","--fail","--location","--proto","=https","--retry","3","--connect-timeout","20","--max-time","900",url,"-o",str(path)],check=True)
manifest=[]
for name,repo,pattern,filename in specs:
    meta=dest/(name+".release.json")
    prepared = Path(__file__).resolve().parent / ".release-metadata" / (name + ".json")
    if prepared.is_file():
        meta.write_bytes(prepared.read_bytes())
    else:
        curl("https://api.github.com/repos/"+repo+"/releases/latest",meta)
    data=json.loads(meta.read_text());assets=[a for a in data.get("assets",[]) if re.search(pattern,a["name"]) and "aarch64" not in a["name"].lower() and "arm64" not in a["name"].lower()]
    if not assets:raise SystemExit("Nenhum artefato oficial AMD64 encontrado: "+repo)
    assets.sort(key=lambda a:("avx2" in a["name"].lower(),"arm" in a["name"].lower(),a["name"]));a=assets[0];url=a["browser_download_url"];digest=a.get("digest") or ""
    if not url.startswith("https://github.com/"+repo+"/releases/download/") or not re.fullmatch(r"sha256:[0-9a-f]{64}",digest):raise SystemExit("Artefato sem SHA256 do provedor: "+repo)
    tmp=dest/(filename+".part");curl(url,tmp)
    with tmp.open("rb") as f:got=hashlib.file_digest(f,"sha256").hexdigest()
    if got!=digest[7:]:raise SystemExit("SHA256 inválido: "+name)
    out=dest/filename;os.replace(tmp,out)
    if name=="xenia":
        with zipfile.ZipFile(out) as z:
            member=next((i for i in z.infolist() if Path(i.filename).name.lower()=="xenia.exe"),None)
            if not member:raise SystemExit("xenia.exe ausente")
            # retain original verified archive with resources/licenses
            if z.testzip():raise SystemExit("ZIP inválido")
    else:
        with out.open("rb") as f:
            if f.read(4)!=b"\x7fELF":raise SystemExit("AppImage inválida")
        out.chmod(0o755)
    manifest.append({"name":name,"repo":repo,"tag":data["tag_name"],"asset":a["name"],"sha256":got,"url":url})
    meta.unlink()
(dest/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
