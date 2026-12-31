#!/usr/bin/env python3
"""Boot ISO in an isolated QEMU VM, inspect real framebuffer with OCR.
Never attach host disks; only a temporary monitor socket and optical image."""
import argparse, pathlib, socket, subprocess, tempfile, time, sys, shutil
parser=argparse.ArgumentParser()
parser.add_argument("iso",type=pathlib.Path)
parser.add_argument("--firmware",choices=["bios","uefi"],default="bios")
parser.add_argument("--memory",type=int,default=2048)
parser.add_argument("--cpus",type=int,default=2)
parser.add_argument("--timeout",type=int,default=360)
opts=parser.parse_args()
iso=opts.iso.resolve()
if not iso.is_file():raise SystemExit('ISO ausente')
with tempfile.TemporaryDirectory(prefix='retrolinux-smoke-') as tmp:
    t=pathlib.Path(tmp);sock=t/'monitor';shot=t/'screen.ppm'
    acceleration=['-enable-kvm','-cpu','host'] if pathlib.Path('/dev/kvm').exists() and __import__('os').access('/dev/kvm',__import__('os').R_OK|__import__('os').W_OK) else ['-accel','tcg','-cpu','max']
    firmware=[]
    if opts.firmware=='uefi':
        # Writable variable store is a private copy. Do not modify system OVMF.
        for code,variables in [('OVMF_CODE_4M.fd','OVMF_VARS_4M.fd'),('OVMF_CODE.fd','OVMF_VARS.fd')]:
            base=pathlib.Path('/usr/share/OVMF')
            if (base/code).is_file() and (base/variables).is_file():
                shutil.copyfile(base/variables,t/'vars.fd')
                firmware=['-drive',f'if=pflash,format=raw,readonly=on,file={base/code}',
                          '-drive',f'if=pflash,format=raw,file={t/"vars.fd"}']
                break
        if not firmware:raise RuntimeError('OVMF não encontrado; instale ovmf.')
    cmd=['qemu-system-x86_64',*acceleration,*firmware,'-m',str(opts.memory),'-smp',str(opts.cpus),'-display','none','-vga','std','-nic','none','-cdrom',str(iso),'-boot','d','-monitor','unix:'+str(sock)+',server=on,wait=off','-no-reboot']
    proc=subprocess.Popen(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    try:
        deadline=time.monotonic()+opts.timeout
        while not sock.exists() and time.monotonic()<deadline and proc.poll() is None:time.sleep(1)
        if not sock.exists():raise RuntimeError('QEMU não iniciou')
        with socket.socket(socket.AF_UNIX) as mon:
            mon.settimeout(3);mon.connect(str(sock));mon.recv(65536)
            boot_selected=False
            while time.monotonic()<deadline and proc.poll() is None:
                time.sleep(8);mon.sendall(('screendump '+str(shot)+'\n').encode());mon.recv(65536)
                if not shot.exists():continue
                result=subprocess.run(['tesseract',str(shot),'stdout','--psm','11'],capture_output=True,text=True,timeout=15).stdout.lower()
                print(result[:400].replace('\n',' '),flush=True)
                if not boot_selected and (('boot menu' in result and 'press enter' in result) or
                        (opts.firmware=='uefi' and ('grub' in result or 'live system' in result) and 'live' in result)):
                    mon.sendall(b"sendkey ret\n")
                    mon.recv(65536)
                    boot_selected=True
                    deadline=time.monotonic()+max(600,opts.timeout)
                    print("Menu Live detectado: Enter enviado ao QEMU.",flush=True)
                    continue
                if ('retrolinux' in result or ('retro' in result and 'linux' in result)) and ('jogos' in result or 'emuladores' in result) and ('configura' in result or 'perfil' in result):
                    print(f'Dashboard detectado na ISO ({opts.firmware}).');sys.exit(0)
            if shot.exists():
                shutil.copy2(shot,f'smoke-last-frame-{opts.firmware}.ppm')
            raise RuntimeError('Dashboard não detectado no prazo')
    finally:
        proc.terminate()
        try:proc.wait(timeout=10)
        except subprocess.TimeoutExpired:proc.kill();proc.wait()
