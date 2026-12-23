"""Native webapp registration for RetroLinux (no Mint repository required)."""
import hashlib
import json
import os
from pathlib import Path
from urllib.parse import unquote, urlsplit
from retrolinux_profiles import atomic

BUILTINS = [("Jogos", "catalog", "webkit"), ("YouTube", "https://www.youtube.com", "firefox"),
            ("Netflix", "https://www.netflix.com", "firefox")]

def valid_url(url):
    try:
        return not any(ord(c)<32 for c in url) and urlsplit(url).scheme in ("http","https") and bool(urlsplit(url).hostname)
    except ValueError:
        return False

def root():
    return Path.home()/".local/share/retrolinux/webapps"

def app_id(engine, url, title):
    return hashlib.sha256(json.dumps([engine,url,title],ensure_ascii=False).encode()).hexdigest()[:24]

def app_dir(engine,url,title):
    return root()/app_id(engine,url,title)

def window_class(engine,url,title):
    return "rlwebapp-"+app_id(engine,url,title)

def write_changed(path,content):
    try:
        if path.read_text(encoding="utf-8")==content:return
    except (FileNotFoundError,UnicodeError):
        pass
    atomic(path,content)

def sync(tsv):
    """Register desktop launchers atomically; retain profile data on removal."""
    entries=list(BUILTINS)
    try:
        lines=Path(tsv).read_text().splitlines()
    except FileNotFoundError:
        lines=[]
    for line in lines[:9]:
        fields=line.split("\t")
        if len(fields)>=2:
            title,url=map(unquote,fields[:2])
            engine="firefox" if len(fields)>2 and fields[2]=="firefox" else "webkit"
            if title and valid_url(url):entries.append((title,url,engine))
    desktop=Path.home()/".local/share/applications"
    desktop.mkdir(parents=True,exist_ok=True)
    wanted=set()
    for name,url,engine in entries:
        ident=app_id(engine,url,name)
        clean="".join(c for c in name if ord(c)>=32 and ord(c)!=127).replace("\\","\\\\")
        path=desktop/("retrolinux-webapp-"+ident+".desktop")
        wanted.add(path)
        write_changed(app_dir(engine,url,name)/"app.json",json.dumps({"engine":engine,"url":url,"title":name},ensure_ascii=False))
        write_changed(path, "[Desktop Entry]\nType=Application\n"+
               "Name="+clean+"\nExec=retrolinux-webapp --launch-id "+ident+"\n"+
               "Icon=applications-internet\nTerminal=false\nCategories=Network;\n"+
               "StartupWMClass="+window_class(engine,url,name)+"\n")
    for path in desktop.glob("retrolinux-webapp-*.desktop"):
        if path not in wanted:path.unlink()

def registered(ident):
    if len(ident)!=24 or any(c not in "0123456789abcdef" for c in ident):raise ValueError("ID inválido")
    data=json.loads((root()/ident/"app.json").read_text())
    e,u,t=data["engine"],data["url"],data["title"]
    if app_id(e,u,t)!=ident:raise ValueError("ID incorreto")
    return e,u,t

def firefox_profile(url,title):
    profile=app_dir("firefox",url,title)/"firefox"
    profile.mkdir(mode=0o700,parents=True,exist_ok=True)
    downloads=Path.home()/"RetroLinux/Downloads";downloads.mkdir(parents=True,exist_ok=True)
    prefs={"toolkit.legacyUserProfileCustomizations.stylesheets":True,
           "browser.shell.checkDefaultBrowser":False,
           "browser.aboutwelcome.enabled":False,
           "browser.startup.homepage":url,
           "browser.startup.page":1,
           "browser.download.folderList":2,
           "browser.download.dir":str(downloads),
           "browser.download.useDownloadDir":True}
    write_changed(profile/"user.js","\n".join("user_pref("+json.dumps(k)+", "+json.dumps(v)+");" for k,v in prefs.items())+"\n")
    # Minimal UI; Ctrl+L/Alt+navigation remain Firefox shortcuts.
    write_changed(profile/"chrome/userChrome.css",
           "#nav-bar, #TabsToolbar, #PersonalToolbar, #toolbar-menubar { visibility: collapse !important; }\n")
    return profile
