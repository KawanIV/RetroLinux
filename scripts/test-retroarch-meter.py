#!/usr/bin/env python3
"""Optional real RetroArch integration (CI has Xvfb); only generated fixture."""
import os, subprocess, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'config/includes.chroot/usr/local/bin'))
import retrolinux_frame_meter as fm
with tempfile.TemporaryDirectory(prefix='rl-ra-fixture-') as h:
    root=Path(h);core=root/'fixture_libretro.so';shim=root/'meter.so'
    for source,target in ((ROOT/'tests/fixtures/r13_core.c',core),(ROOT/'src/libretro_meter.c',shim)):
        subprocess.run(['cc','-std=c11','-O2','-fPIC','-shared',str(source),'-ldl','-o',str(target)],check=True)
    game=root/'test.fixture';game.write_bytes(b'Original synthetic fixture')
    cfg=root/'retroarch.cfg'
    cfg.write_text('video_driver = "gl"\naudio_driver = "null"\naudio_enable = "false"\nvideo_fullscreen = "false"\nvideo_vsync = "false"\nconfig_save_on_exit = "false"\nmenu_enable_widgets = "false"\ncheevos_enable = "false"\n')
    env={**os.environ,'HOME':h,'XDG_CONFIG_HOME':str(root/'config')}
    meter=fm.FrameMeter('NES',shim)
    args=meter.prepare(['retroarch','--config',str(cfg),'-L',str(core),'--max-frames','125',str(game)],env)
    try:
        r=subprocess.run(['xvfb-run','-a',*args],env=env,timeout=90,capture_output=True,text=True)
        if r.returncode:raise RuntimeError(r.stderr[-5000:])
        result=meter.snapshot()
        assert result and result['run_frames']>=100 and result['video_callbacks']>=100,result
        assert result['fps_status']=='available',result
        print('Real RetroArch fixture:',result)
    finally:meter.close()
