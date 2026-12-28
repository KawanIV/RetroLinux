"""Event-driven, local game importer. Downloads are never executed or deleted.
Only explicitly supported cartridge/disc formats are published to Jogos.
All extracted data is written by us to a private staging directory.
"""
import ctypes as C
import hashlib, json, os, re, shutil, stat, tempfile, time, uuid, subprocess
from pathlib import Path, PurePosixPath
import retrolinux_profiles as p
import retrolinux_log as diag

CONSOLES={'NES':'Nintendo NES','MegaDrive':'Mega Drive','SNES':'Super Nintendo','PS1':'PlayStation','MasterSystem':'Master System','N64':'Nintendo 64','Saturn':'Saturn','PS2':'PlayStation 2','PS3':'PlayStation 3','Xbox360':'Xbox 360'}
EXTENSIONS={
 'NES':{'.nes','.fds'},'MegaDrive':{'.md','.gen','.smd','.bin'},'SNES':{'.sfc','.smc'},
 'PS1':{'.cue','.chd','.pbp','.m3u','.iso'},'MasterSystem':{'.sms','.sg'},
 'N64':{'.n64','.z64','.v64'},'Saturn':{'.cue','.chd','.iso','.m3u','.ccd'},
 'PS2':{'.iso','.chd','.cso','.bin'},'PS3':{'.self','.elf','.iso','.bin'},'Xbox360':{'.iso','.xex'}}
FORMATS=set.union(*EXTENSIONS.values());COMPANIONS={'.img','.sub','.wav','.raw','.ape','.flac'}
ARCHIVES={'.zip','.rar','.7z'}
MAX_ENTRIES=4096;MAX_BYTES=32*1024**3;RESERVE=128*1024**2

BIOS_SIZES={
 'scph5500.bin':{524288},'scph5501.bin':{524288},'scph5502.bin':{524288},
 'scph1001.bin':{524288},'scph7502.bin':{524288},'psxonpsp660.bin':{524288},
 'saturn_bios.bin':{524288},'sega_101.bin':{524288},'mpr-17933.bin':{524288},
 'bios_cd_u.bin':{131072},'bios_cd_e.bin':{131072},'bios_cd_j.bin':{131072},
 'disksys.rom':{8192},'gba_bios.bin':{16384},'sega_100.bin':{524288},
}
BIOS_EXTS={'.rom','.rom0','.rom1','.rom2','.erom','.pup','.bios'}
def bios_name(path):
    name=path.name.casefold()
    return name in BIOS_SIZES or bool(re.fullmatch(r'scph[0-9]{5}\.bin',name)) or name=='ps3updat.pup'
def bios_candidate(path):
    name=path.name.casefold();n=path.stat().st_size
    if name in BIOS_SIZES:return n in BIOS_SIZES[name]
    if re.fullmatch(r'scph[0-9]{5}\.bin',name):return n in (4194304,524288)
    if name=='ps3updat.pup':
        with path.open('rb') as stream:return stream.read(8)==b'SCEUF\x00\x00\x00' and 16*1024**2<=n<=512*1024**2
    return False
def publish_bios(src):
    target=root()/'BIOS';target.mkdir(parents=True,exist_ok=True)
    if target.is_symlink() or root().is_symlink():raise ValueError('Pasta BIOS inválida.')
    name=src.name
    canonical={n.casefold():n for n in ('bios_CD_U.bin','bios_CD_E.bin','bios_CD_J.bin','PS3UPDAT.PUP')}
    if name.casefold() in canonical:name=canonical[name.casefold()]
    elif name.casefold() in BIOS_SIZES:name=name.casefold()
    dest=target/name
    if dest.is_symlink():raise ValueError('Destino BIOS inválido.')
    if dest.exists():
        if file_hash(src)==file_hash(dest):return 'BIOS já disponível.',False
        raise ValueError('Já existe outra BIOS com esse nome; arquivo original preservado.')
    os.link(src,dest)
    return 'BIOS importada para a pasta compartilhada.',True
def root():return Path.home()/'RetroLinux'
def state():return p.base()/'importer'
def stage_root():return root()/'.import-stage'
def downloads():return root()/'Downloads'
def notice(text,changed=False):
    if changed:p.atomic(p.base()/'import-revision',uuid.uuid4().hex)
    p.atomic(p.base()/'import-notice',('1' if changed else '0')+'\n'+text.replace('\n',' ')[:200]+'\n'+uuid.uuid4().hex)
def pending_flag():
    items=pending()
    flag=p.base()/'import-pending'
    if items:p.atomic(flag,items[0]['id'])
    else:flag.unlink(missing_ok=True)
def pending(include_deferred=False):
    result=[]
    for f in sorted((state()/'pending').glob('*.json')):
        try:
            item=json.loads(f.read_text())
            if re.fullmatch('[a-f0-9]{32}',item['id']) and (include_deferred or not item.get('deferred')):result.append(item)
        except (OSError,ValueError,KeyError):continue
    return result
def job_file(id):
    if not re.fullmatch('[a-f0-9]{32}',id):raise ValueError('Importação inválida.')
    return state()/'pending'/(id+'.json')
def save_job(item):
    p.atomic(job_file(item['id']),json.dumps(item,ensure_ascii=False));pending_flag()
def clean_relative(name):
    if not name or len(name)>1000 or '\\' in name or any(ord(c)<32 for c in name):raise ValueError('Nome de arquivo perigoso.')
    q=PurePosixPath(name)
    if q.is_absolute() or '..' in q.parts or ':' in name or not q.parts or len(q.parts)>20:raise ValueError('Caminho inseguro no arquivo.')
    if any(len(x.encode())>240 or x.startswith('.') for x in q.parts):raise ValueError('Nome de arquivo não permitido.')
    return Path(*q.parts)
def free_space(path,need):
    if need<0 or need>MAX_BYTES or shutil.disk_usage(path).free<need+RESERVE:raise OSError('Espaço insuficiente para importar com segurança.')
def file_hash(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def possible(path):return [k for k,v in EXTENSIONS.items() if path.suffix.lower() in v and not (k=='PS3' and path.suffix.lower()=='.bin' and path.name.lower()!='eboot.bin')]
def classify(path):
    ext=path.suffix.lower();choices=possible(path)
    if not choices:return None
    with path.open('rb') as f:head=f.read(96*1024)
    if head[:4] in (b'NES\x1a',b'FDS\x1a') and 'NES' in choices:return 'NES'
    if head[:4] in (b'\x80\x37\x12\x40',b'\x37\x80\x40\x12',b'\x40\x12\x37\x80') and 'N64' in choices:return 'N64'
    if head[0x100:0x104]==b'SEGA' and 'MegaDrive' in choices:return 'MegaDrive'
    if head.startswith(b'SEGA SEGASATURN') and 'Saturn' in choices:return 'Saturn'
    if head.startswith(b'XEX2') and 'Xbox360' in choices:return 'Xbox360'
    # Strongly dedicated extensions; require real headers for NES/N64 when possible.
    if len(choices)==1 and ext not in ('.nes','.fds','.n64','.z64','.v64','.xex','.self','.elf'):
        return choices[0]
    # Local DAT cache only: no network or title guessing during import.
    if path.stat().st_size<=64*1024**2 and ext not in ('.cue','.m3u','.iso','.chd','.ccd'):
        try:
            import runpy
            art=runpy.run_path(str(Path(__file__).with_name('retrolinux-art')),run_name='import_dat')
            hits=[]
            for console in choices:
                dat=p.base()/'art-catalog'/(console+'.dat')
                if dat.is_file() and dat.stat().st_size<=16*1024**2:
                    if art['match_dat'](dat.read_bytes(),art['crc_values'](path,console)):hits.append(console)
            if len(hits)==1:return hits[0]
        except (OSError,ValueError):pass
    return None

# libarchive streaming read; never ask an extractor to write archive paths.
def extract(archive,dest):
    a=C.CDLL('libarchive.so.13')
    for name in ('archive_read_new','archive_entry_pathname','archive_entry_symlink','archive_entry_hardlink'):
        getattr(a,name).restype=C.c_void_p if name=='archive_read_new' else C.c_char_p
    for name in ('archive_read_support_filter_all','archive_read_support_format_all','archive_read_free','archive_read_data_skip'):
        getattr(a,name).argtypes=[C.c_void_p]
    a.archive_read_open_filename.argtypes=[C.c_void_p,C.c_char_p,C.c_size_t]
    a.archive_read_next_header.argtypes=[C.c_void_p,C.POINTER(C.c_void_p)]
    a.archive_read_data.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t];a.archive_read_data.restype=C.c_ssize_t
    for name in ('archive_entry_pathname','archive_entry_symlink','archive_entry_hardlink','archive_entry_filetype','archive_entry_size'):
        getattr(a,name).argtypes=[C.c_void_p]
    a.archive_entry_size.restype=C.c_int64
    a.archive_entry_filetype.restype=C.c_uint
    h=a.archive_read_new()
    if not h:raise OSError('Não foi possível abrir o extrator.')
    files=[];seen=set();total=0;count=0
    try:
        a.archive_read_support_filter_all(h);a.archive_read_support_format_all(h)
        if a.archive_read_open_filename(h,os.fsencode(archive),64*1024)!=0:raise ValueError('Compactado inválido ou não suportado.')
        entry=C.c_void_p();buf=C.create_string_buffer(256*1024)
        while True:
            code=a.archive_read_next_header(h,C.byref(entry))
            if code==1:break
            if code!=0:raise ValueError('Compactado corrompido, protegido ou não suportado.')
            count+=1
            if count>MAX_ENTRIES:raise ValueError('Muitos arquivos no compactado.')
            raw=a.archive_entry_pathname(entry)
            if not raw:raise ValueError('Caminho inválido.')
            q=clean_relative(os.fsdecode(raw).rstrip('/'))
            kind=a.archive_entry_filetype(entry);size=a.archive_entry_size(entry)
            if a.archive_entry_symlink(entry) or a.archive_entry_hardlink(entry) or kind not in (stat.S_IFREG,stat.S_IFDIR):raise ValueError('Links e arquivos especiais não são permitidos.')
            if kind==stat.S_IFDIR:continue
            if str(q).casefold() in seen or size<0:raise ValueError('Arquivo duplicado ou tamanho inválido no compactado.')
            seen.add(str(q).casefold());total+=size
            if total>MAX_BYTES or total>max(64*1024**2,archive.stat().st_size*1000):raise ValueError('Limite de expansão do compactado excedido.')
            if q.suffix.lower() not in FORMATS|COMPANIONS|BIOS_EXTS:
                if a.archive_read_data_skip(h)!=0:raise ValueError('Compactado inválido.')
                continue
            free_space(dest,size)
            out=dest/q;out.parent.mkdir(parents=True,exist_ok=True)
            read=0
            with out.open('xb') as f:
                while True:
                    n=a.archive_read_data(h,buf,len(buf))
                    if n==0:break
                    if n<0 or read+n>size:raise ValueError('Extração inválida ou arquivo protegido.')
                    f.write(buf.raw[:n]);read+=n
            if read!=size:raise ValueError('Arquivo incompleto no compactado.')
            files.append(out)
        return files
    finally:a.archive_read_free(h)

def references(path,base,depth=0):
    if depth>3:raise ValueError('Playlist aninhada demais.')
    ext=path.suffix.lower()
    if ext=='.ccd':
        img=path.with_suffix('.img');sub=path.with_suffix('.sub')
        if not img.is_file():raise ValueError('Disco CCD sem IMG correspondente.')
        return [img]+([sub] if sub.is_file() else [])
    if ext not in ('.cue','.m3u'):return []
    if path.stat().st_size>1024*1024:raise ValueError('Descrição de disco muito grande.')
    lines=path.read_text(errors='replace').splitlines();items=[]
    for line in lines:
        if ext=='.cue':
            m=re.match(r'^\s*FILE\s+(?:"([^"]+)"|(\S+))\s+\S+',line,re.I)
            if not m:
                if re.match(r'^\s*FILE\b',line,re.I):raise ValueError('Descrição CUE inválida.')
                continue
            name=m.group(1) or m.group(2)
        else:
            name=line.strip()
            if not name or name.startswith('#'):continue
        target=path.parent/clean_relative(name)
        if not target.is_file() or target.is_symlink() or not target.resolve().is_relative_to(base.resolve()) or target.suffix.lower() not in FORMATS|COMPANIONS:
            raise ValueError('Disco incompleto: '+name[:100])
        if target==path:raise ValueError('Referência circular.')
        items.append(target);items.extend(references(target,base,depth+1))
    if not items:raise ValueError('Descrição de disco sem arquivos.')
    return list(dict.fromkeys(items))

def stage_file(source,dest):
    files=[source]+references(source,source.parent)
    copied=[]
    for f in files:
        q=clean_relative(str(f.relative_to(source.parent)))
        if f.is_symlink() or not f.is_file():raise ValueError('Arquivo inválido.')
        free_space(dest,f.stat().st_size);out=dest/q;out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,out);copied.append(out)
    return copied

def group_files(files,base):
    # Explicit playlists first, then CUE/CCD + dependent tracks. Loose BINs remain ambiguous.
    remaining=set(files);groups=[]
    for f in sorted(files,key=lambda q:({'.m3u':0,'.cue':1,'.ccd':2}.get(q.suffix.lower(),3),str(q))):
        if f not in remaining or f.suffix.lower() not in FORMATS:continue
        deps=references(f,base)
        members=list(dict.fromkeys([f]+deps))
        remaining.difference_update(members)
        guesses=[classify(q) for q in members if q.suffix.lower() in FORMATS and q.suffix.lower() not in ('.cue','.m3u','.ccd')]
        guess=classify(f);known={q for q in guesses if q}
        # A CUE track with Saturn signature is trustworthy; otherwise ask PS1/Saturn.
        if not guess and f.suffix.lower() in ('.cue','.ccd','.m3u'):
            for q in members:
                if q.suffix.lower() in ('.bin','.img','.iso'):
                    with q.open('rb') as stream:header=stream.read(64)
                    if b'SEGA SEGASATURN' in header:known.add('Saturn')
        if not guess and len(known)==1 and next(iter(known)) in possible(f):guess=next(iter(known))
        groups.append((f,members,guess))
    # Multiple numbered discs in same folder as independent entries become a group
    # only if the names and numbering form a contiguous set, with no duplicates.
    by={}
    for i,(f,members,guess) in enumerate(groups):
        m=re.match(r'^(.*?)[\s._-]*[\[(]?(?:disc|disk|cd)\s*(\d+)[\])]?$',f.stem,re.I)
        if m and f.suffix.lower() in ('.cue','.chd','.iso'):by.setdefault((f.parent,m.group(1).strip().casefold()),[]).append((int(m.group(2)),i,m.group(1).strip()))
    used=set();out=[]
    for vals in by.values():
        vals.sort()
        if len(vals)<2 or [v[0] for v in vals]!=list(range(1,len(vals)+1)):continue
        pairs=[groups[v[1]] for v in vals];known={q[2] for q in pairs if q[2]}
        if len(known)>1 or known and next(iter(known)) not in ('PS1','Saturn'):continue
        f=pairs[0][0].parent/(vals[0][2]+'.m3u')
        if f.exists():continue
        f.write_text(''.join(q[0].name+'\n' for q in pairs))
        out.append((f,[f]+list(dict.fromkeys(x for q in pairs for x in q[1])),next(iter(known)) if known else None))
        used.update(v[1] for v in vals)
    return out+[q for i,q in enumerate(groups) if i not in used]
def bios_hint(console):
    base=root()/'BIOS'
    # Use installed libretro metadata for the selected core when available.
    if console in ('NES','MegaDrive','SNES','PS1','MasterSystem','N64','Saturn'):
        try:
            import runpy
            m=runpy.run_path(str(Path(__file__).with_name('retrolinux-emulators')),run_name='import_bios')
            core=m['read_choices'](m['config_path']())[console]
            info=m['INFO_DIR']/(core+'_libretro.info')
            if info.is_file() and info.stat().st_size<256*1024:
                cfg=dict(re.findall(r'(?m)^\s*(\w+)\s*=\s*"([^"\n]*)"',info.read_text()))
                count=min(64,int(cfg.get('firmware_count','0')))
                required=[]
                for i in range(count):
                    name=cfg.get(f'firmware{i}_path','')
                    if name and cfg.get(f'firmware{i}_opt','false')!='true':
                        try:
                            q=base/clean_relative(name)
                            if not q.is_file():required.append(name)
                        except ValueError:pass
                if required:return 'BIOS ausente: '+', '.join(required[:2])
                if count:return 'BIOS obrigatórias conferidas por nome; valide no emulador.'
        except (OSError,ValueError,KeyError):pass
    patterns={'PS1':['scph*.bin'],'Saturn':['sega_101.bin','mpr-17933.bin','saturn_bios.bin'],'PS2':['scph*.bin','*.rom1'],'PS3':['PS3UPDAT.PUP']}
    if console not in patterns:return ''
    if any(list(base.glob(x)) for x in patterns[console]):return 'Possível BIOS/firmware presente; confirme no emulador.'
    return 'Confira BIOS/firmware nas configurações; alguns núcleos exigem arquivos próprios.'
def duplicate(src,console):
    dest=root()/'Jogos'/console
    try:
        size=src.stat().st_size;hash_=None
        for f in dest.rglob('*'):
            if f.is_symlink() or not f.is_file() or f.suffix.lower()!=src.suffix.lower() or f.stat().st_size!=size:continue
            if hash_ is None:hash_=file_hash(src)
            if file_hash(f)==hash_:return True
    except OSError:pass
    return False
def publish(item,console):
    if console not in CONSOLES:raise ValueError('Console inválido.')
    if not re.fullmatch('[a-f0-9]{32}',item['stage']):raise ValueError('Área temporária inválida.')
    base=stage_root()/item['stage'];primary=base/clean_relative(item['primary'])
    members=[base/clean_relative(f) for f in item['files']]
    if console not in possible(primary):raise ValueError('Formato não suportado por este console.')
    if primary not in members or any(not f.is_file() or f.is_symlink() or not f.resolve().is_relative_to(base.resolve()) for f in members):raise ValueError('Arquivos temporários indisponíveis.')
    target=root()/'Jogos'/console;target.mkdir(parents=True,exist_ok=True)
    if target.is_symlink() or (root()/'Jogos').is_symlink():raise ValueError('Pasta de destino inválida.')
    if len(members)==1 and duplicate(primary,console):return 'Jogo já existe na biblioteca.',False,None
    # Compare complete disc groups rather than just the small descriptor.
    if len(members)>1:
        for folder in target.iterdir():
            if folder.is_symlink() or not folder.is_dir():continue
            q=folder/primary.relative_to(base)
            if not q.is_file():continue
            if all((folder/f.relative_to(base)).is_file() and file_hash(folder/f.relative_to(base))==file_hash(f) for f in members):
                return 'Conjunto de discos já existe.',False,None
    if len(members)==1:
        dest=target/primary.name
        if dest.exists():dest=target/(primary.stem+'-'+item['id'][:8]+primary.suffix)
        # hard link is atomic, no overwrite; original download stays unchanged.
        os.link(primary,dest)
    else:
        folder=target/(primary.stem+'-'+item['id'][:8]);tmp=Path(tempfile.mkdtemp(dir=stage_root(),prefix='publish-'))
        try:
            for f in members:
                q=tmp/f.relative_to(base);q.parent.mkdir(parents=True,exist_ok=True);os.link(f,q)
            if folder.exists():raise ValueError('Destino já existe.')
            p.atomic(tmp/'.retrolinux-entry',str(primary.relative_to(base)))
            os.rename(tmp,folder);dest=folder/primary.relative_to(base)
        finally:
            if tmp.exists():shutil.rmtree(tmp)
    hint=bios_hint(console)
    diag.log('interface','jogo_importado',True,console=console,game=dest.name)
    if p.read(p.base()/'art-auto','false')=='true':
        try:subprocess.Popen(['retrolinux-art','--one',console,str(dest)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
        except OSError:pass
    return 'Jogo importado: '+dest.stem+(' • '+hint if hint else ''),True,dest
def cleanup_stage(stage):
    if any(x['stage']==stage for x in pending(True)):return
    if re.fullmatch('[a-f0-9]{32}',stage):shutil.rmtree(stage_root()/stage,ignore_errors=True)
def prepare(source):
    source=Path(source)
    if source.is_symlink() or not source.is_file() or source.suffix.lower() not in FORMATS|ARCHIVES|BIOS_EXTS:return []
    if len(pending(True))>=32:raise ValueError('Há importações pendentes; conclua ou cancele antes de importar.')
    stage_root().mkdir(mode=0o700,parents=True,exist_ok=True)
    stage=uuid.uuid4().hex;base=stage_root()/stage;base.mkdir(mode=0o700)
    results=[]
    try:
        before=source.stat()
        files=extract(source,base) if source.suffix.lower() in ARCHIVES else stage_file(source,base)
        after=source.stat()
        if (before.st_size,before.st_mtime_ns,before.st_ino)!=(after.st_size,after.st_mtime_ns,after.st_ino):raise ValueError('Download ainda está sendo alterado.')
        if not files:return []
        # First preserve disc dependencies: never divert a CUE/BIN track to BIOS.
        protected=set()
        for f in files:
            if f.suffix.lower() in ('.cue','.m3u','.ccd'):protected.update(references(f,base))
        remaining=[]
        for f in files:
            if f not in protected and bios_name(f):
                if not bios_candidate(f):
                    results.append('BIOS com tamanho ou cabeçalho incompatível; download preservado.');continue
                msg,changed=publish_bios(f);results.append(msg);notice(msg,changed)
            else:remaining.append(f)
        groups=group_files(remaining,base)
        groups.extend((f,[f],None) for f in remaining if f.suffix.lower() in BIOS_EXTS and f not in protected)
        if not groups:return results
        if len(groups)>128 or sum(1 for _,_,g in groups if not g)+len(pending(True))>32:raise ValueError('Muitos jogos ou escolhas pendentes em um único arquivo.')
        for primary,members,guess in groups:
            item={'id':uuid.uuid4().hex,'stage':stage,'primary':str(primary.relative_to(base)),'files':[str(f.relative_to(base)) for f in members],'source':source.name,'size':sum(f.stat().st_size for f in members),'choices':possible(primary)}
            if guess:
                msg,changed,_=publish(item,guess);results.append(msg);notice(msg,changed)
            else:save_job(item);results.append('Escolha o console para '+primary.name)
        pending_flag()
        return results
    finally:cleanup_stage(stage)
def resolve(id,console=None,defer=False):
    f=job_file(id);item=json.loads(f.read_text())
    if defer:item['deferred']=True;save_job(item);return 'Importação adiada.'
    if console=='BIOS':
        if len(item['files'])!=1:raise ValueError('BIOS precisa ser um arquivo independente.')
        src=stage_root()/item['stage']/clean_relative(item['primary'])
        if src.is_symlink() or not src.is_file() or not src.resolve().is_relative_to(stage_root().resolve()):raise ValueError('Arquivo inválido.')
        msg,changed=publish_bios(src);notice(msg,changed)
    elif console:
        msg,changed,_=publish(item,console);notice(msg,changed)
    else:msg='Importação cancelada. Download preservado.'
    f.unlink();pending_flag();cleanup_stage(item['stage']);return msg

def prune_stages():
    active={x['stage'] for x in pending(True)}
    for folder in stage_root().glob('*'):
        if folder.name in active or folder.is_symlink() or not folder.is_dir():continue
        if (re.fullmatch('[a-f0-9]{32}',folder.name) or folder.name.startswith('publish-')) and time.time()-folder.stat().st_mtime>86400:
            shutil.rmtree(folder,ignore_errors=True)
