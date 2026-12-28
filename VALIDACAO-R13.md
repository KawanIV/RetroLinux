# Validação R13 — 28/12/2026

Executados neste ambiente Debian 13: 34 suítes Python (159 casos: 158 aprovados, 1 ignorado), sete testes de shell e o teste do relay em Node.js: 42 suítes com status 0. Os testes Python foram executados com /usr/bin/python3, que possui Cairo. As mudanças subsequentes de filtros foram retestadas.

- GCC: módulo nativo C compilado com -Wall -Wextra -Werror.
- ABI: fixture sintético com 125 chamadas reais; contadores, FPS, áudio, exportação ZIP e JSON, filtros do Apps Script e preservação do resultado verificados.
- ASan/UBSan no coletor: 100.000 chamadas e callbacks encaminhados, aprovado com detect_leaks=0. LeakSanitizer não executa neste ambiente; a configuração padrão do CI inclui vazamentos.
- Assinatura OpenPGP: teste com GPG/gpgv incluído; não executado localmente (gpgv ausente; agente GPG restrito). Comparação incremental de conteúdo, rejeição de downgrade e adulteração SHA256 testadas sem instalação privilegiada.
- Compilação SDL/menu: bloqueada por SDL.h ausente. Portanto stress e sanitizers do menu, SDL renderizado e boot em QEMU não foram verificados aqui. Docker, QEMU e RetroArch executável não estavam disponíveis. Não foi criada a ISO.
- Teste com RetroArch real + fixture e stress estão no workflow ampliado, ainda não executado neste ambiente. Uso de ROMs reais, FPS em hardware antigo, versão instalada e atualização de ponta a ponta precisam ser validados pelo usuário. Nenhuma alegação de ganho de FPS em N64 é feita.

Amostra real do fixture sintético (não é o desempenho de um jogo):

```json
{"active_seconds": 1.479, "audio_frames": 500, "audio_short_writes": 125, "audio_underruns_status": "unavailable", "console": "NES", "dropped_frames_status": "unavailable", "duplicate_callbacks": 41, "emulation_speed_pct": 138.64, "fps_status": "available", "fps_windows": 1, "frame_budget_misses": 7, "frame_intervals": 123, "frame_max_ms": 24.358, "frame_min_ms": 11.118, "game_fps": 83.185, "game_fps_1pct_low": 40.0, "game_fps_max": 82.53, "game_fps_min": 82.53, "game_frame_ms": 12.021, "internal_height": 16, "internal_width": 16, "long_gaps": 1, "metric_source": "libretro_run", "render_context": "software", "run_frames": 125, "target_fps": 60.0, "video_callbacks": 125}
```

## Suítes executadas
- test-achievements.py: OK
- test-app-wrapper.py: OK
- test-avatar16.py: OK
- test-avatars.py: OK
- test-clock.py: OK
- test-emblems.py: OK
- test-emulators.py: OK
- test-hardware.py: OK
- test-import.py: OK
- test-input-hotfix.py: OK
- test-media-keys.py: OK
- test-native-integration.py: OK
- test-network-signal.py: OK
- test-profile-stats.py: OK
- test-profiles.py: OK
- test-r07.py: OK
- test-r10_1.py: OK
- test-r10_3.py: OK
- test-r11.py: OK
- test-r11_2.py: OK
- test-r11_3.py: OK
- test-r11_3_surfaces.py: OK
- test-r11_4.py: OK
- test-r11_5.py: OK
- test-r12.py: OK
- test-r12_2.py: OK
- test-r12_4.py: OK
- test-r12_5.py: OK
- test-r12_6.py: OK
- test-r12_7.py: OK
- test-r13.py: OK
- test-remote.py: OK
- test-resume.py: OK
- test-webapps.py: OK
- test-live-login.sh: OK
- test-session-start.sh: OK
- test-theme.sh: OK
- test-live-image.sh: OK
- test-squashfs.sh: OK
- test-watchdog.sh: OK
- test-r11_1.sh: OK
- test-report-relay.js: OK
