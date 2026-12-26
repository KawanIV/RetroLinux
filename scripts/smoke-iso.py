#!/usr/bin/env python3
"""Boot ISO in an isolated QEMU VM, inspect real framebuffer with OCR.
Never attach host disks; only a temporary monitor socket and optical image."""
import pathlib, socket, subprocess, tempfile, time, sys
iso=pathlib.Path(sys.argv[1]).resolve()
if not iso.is_file():raise SystemExit('ISO ausente')
with tempfile.TemporaryDirectory(prefix='retrolinux-smoke-') as tmp:
    t=pathlib.Path(tmp);sock=t/'monitor';shot=t/'screen.ppm'
    acceleration=['-enable-kvm','-cpu','host'] if pathlib.Path('/dev/kvm').exists() and __import__('os').access('/dev/kvm',__import__('os').R_OK|__import__('os').W_OK) else ['-accel','tcg','-cpu','max']
    cmd=['qemu-system-x86_64',*acceleration,'-m','2048','-smp','2','-display','none','-vga','std','-nic','none','-cdrom',str(iso),'-boot','d','-monitor','unix:'+str(sock)+',server=on,wait=off','-no-reboot']
    proc=subprocess.Popen(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    try:
        deadline=time.monotonic()+360
        while not sock.exists() and time.monotonic()<deadline and proc.poll() is None:time.sleep(1)
        if not sock.exists():raise RuntimeError('QEMU não iniciou')
        with socket.socket(socket.AF_UNIX) as mon:
            mon.settimeout(3);mon.connect(str(sock));mon.recv(65536)
            while time.monotonic()<deadline and proc.poll() is None:
                time.sleep(8);mon.sendall(('screendump '+str(shot)+'\n').encode());mon.recv(65536)
                if not shot.exists():continue
                result=subprocess.run(['tesseract',str(shot),'stdout','--psm','11'],capture_output=True,text=True,timeout=15).stdout.lower()
                print(result[:400].replace('\n',' '),flush=True)
                if ('retrolinux' in result or ('retro' in result and 'linux' in result)) and ('jogos' in result or 'emuladores' in result) and ('configura' in result or 'perfil' in result):
                    print('Dashboard detectado na ISO.');sys.exit(0)
            if shot.exists():
                import shutil
                shutil.copy2(shot,'smoke-last-frame.ppm')
            raise RuntimeError('Dashboard não detectado no prazo')
    finally:
        proc.terminate()
        try:proc.wait(timeout=10)
        except subprocess.TimeoutExpired:proc.kill();proc.wait()
