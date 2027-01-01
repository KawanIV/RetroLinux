#!/usr/bin/env bash
# Read-only verification of the filesystem packed into the final Live ISO.
set -euo pipefail
image=${1:?Caminho de filesystem.squashfs obrigatório}
[[ -s "$image" ]]
files=(usr/share/plymouth/themes/retrolinux/retrolinux.plymouth usr/share/plymouth/themes/retrolinux/retrolinux.script usr/share/plymouth/themes/retrolinux/logo.png usr/local/bin/retrolinux_surfaces.py usr/local/bin/retrolinux-app usr/local/bin/retrolinux-native usr/local/bin/retrolinux-webapp usr/bin/unsquashfs usr/bin/7z usr/lib/7zip/Codecs/Rar.so usr/bin/blueman-manager usr/local/bin/retrolinux-theme usr/local/bin/retrolinux-profiles usr/local/bin/retrolinux_profiles.py usr/local/bin/retrolinux-art usr/local/bin/retrolinux-install-menu usr/local/bin/retrolinux-supervisor usr/local/bin/retrolinux_log.py usr/local/bin/retrolinux_capture.py usr/local/bin/retrolinux-capture-x11 usr/local/bin/retrolinux-diagnostics usr/local/bin/retrolinux-performance usr/local/bin/retrolinux_performance.py usr/local/bin/retrolinux-benchmark usr/local/bin/retrolinux-personalizar usr/local/bin/retrolinux_ui.py usr/local/bin/retrolinux_avatar.py usr/local/bin/retrolinux_avatar16.py usr/local/bin/retrolinux-quick usr/share/retrolinux/inicio.html usr/share/retrolinux/logo.png usr/local/bin/retrolinux-loading usr/local/bin/retrolinux-display-setup usr/local/bin/retrolinux_webapps.py usr/local/bin/retrolinux-themed usr/share/themes/RetroLinux/gtk-3.0/gtk.css usr/share/themes/RetroLinux/gtk-2.0/gtkrc usr/share/themes/RetroLinux/openbox-3/themerc usr/local/bin/retrolinux-window-theme usr/local/bin/retrolinux-refresh-window-theme usr/bin/pcmanfm usr/bin/firefox-esr usr/bin/xarchiver)
files+=(opt/retrolinux/modern/pcsx2.AppImage opt/retrolinux/modern/rpcs3.AppImage opt/retrolinux/modern/xenia.zip opt/retrolinux/modern/manifest.json usr/local/bin/retrolinux-modern)
files+=(usr/share/retrolinux/emblems.png usr/share/retrolinux/emblems.json usr/local/bin/retrolinux_emblems.py usr/local/bin/retrolinux_stats.py)
files+=(etc/skel/.config/retrolinux/first-run-pending usr/local/bin/retrolinux_wizard.py usr/share/retrolinux/LICENSE usr/local/libexec/retrolinux-libretro-meter.so usr/local/bin/retrolinux_frame_meter.py usr/local/bin/retrolinux_browser_policy.py usr/local/share/retrolinux/version usr/local/bin/retrolinux_r12.py usr/local/bin/retrolinux-r12-panel usr/local/bin/retrolinux-pad-pointer usr/local/libexec/retrolinux-update usr/local/share/retrolinux/menu-music.mp3)
files+=(usr/local/bin/retrolinux-import usr/local/bin/retrolinux-import-panel usr/local/bin/retrolinux_import.py usr/local/bin/retrolinux-remote usr/local/bin/retrolinux_remote.py)
files+=(usr/local/bin/retrolinux-steam usr/local/bin/retrolinux-maintenance usr/local/libexec/retrolinux-maintenance usr/local/libexec/retrolinux-calibrate etc/systemd/system/retrolinux-calibrate.service)
files+=(usr/local/libexec/retrolinux-grub-offline usr/local/libexec/retrolinux-calamares-target usr/local/libexec/retrolinux-bootloader-config usr/local/libexec/retrolinux-install-root usr/local/libexec/retrolinux-live-cleanup usr/lib/calamares/modules/retrolinux-live-cleanup/module.desc usr/lib/calamares/modules/retrolinux-bootloader-config/module.desc usr/share/retrolinux-installer/grub/bios/SHA256SUMS usr/share/retrolinux-installer/grub/uefi/SHA256SUMS)
project=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
cores=$(python3 -B "$project/config/includes.chroot/usr/local/bin/retrolinux-emulators" --list-cores)
while IFS= read -r core; do
    files+=("usr/share/libretro/info/${core}_libretro.info" "usr/lib/retrolinux/cores/${core}_libretro.so")
done <<< "$cores"
listing=$(unsquashfs -l "$image" "${files[@]}")
printf '%s\n' "$listing"
for file in "${files[@]}"; do
    grep -Fxq "squashfs-root/$file" <<< "$listing" || {
        echo "ERRO: arquivo obrigatório ausente na imagem Live: $file" >&2
        exit 1
    }
done
echo 'OK: ferramentas do instalador, arquivos compactados, Bluetooth e metadados dos núcleos na imagem Live.'
