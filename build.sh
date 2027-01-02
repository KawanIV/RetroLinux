#!/usr/bin/env bash
set -euo pipefail
project=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
cd "$project"
if [[ $(id -u) != 0 ]]; then echo "Execute: sudo ./build.sh"; exit 1; fi
. /etc/os-release
[[ "$ID" == debian && "$VERSION_CODENAME" == trixie && $(dpkg --print-architecture) == amd64 ]] || { echo "Use Debian 13 amd64 para compilar."; exit 1; }
for command in lb g++ pkg-config xorriso mksquashfs unsquashfs curl unzip python3; do command -v "$command" >/dev/null || { echo "Falta $command. Rode scripts/install-build-deps.sh."; exit 1; }; done
# live-build demanda montagens reais. Nunca opere dentro da unidade C: montada.
case "$project" in /mnt/[a-z]/*) echo "Copie o projeto primeiro para o filesystem Linux (~/RetroLinux)."; exit 1;; esac
probe=$(mktemp -d)
if ! mount -t tmpfs -o size=1m tmpfs "$probe"; then rmdir "$probe"; echo "Este ambiente não permite montagem. Use uma VM Debian."; exit 1; fi
umount "$probe"; rmdir "$probe"
if [[ ${RETROLINUX_PGO:-1} == 1 ]]; then make pgo || { echo "PGO indisponível; compilando baseline"; make clean; make; }; else make; fi
make retrolinux-libretro-meter.so
mkdir -p "$project/dist"
make test 2>&1 | tee "$project/dist/quality-tests.log"
python3 scripts/quality-report.py "$project/dist/quality-report.json"
work="$project/.build"
if [[ -e "$work" ]]; then
  echo "Já existe uma área de compilação: $work. Use scripts/clean-build.sh antes de recompilar."
  exit 1
fi
mkdir -p "$work/config" "$project/dist"
make preview
cd "$work"
compression=${RETROLINUX_COMPRESSION:-zstd}
case "$compression" in zstd|xz|lz4) ;; *) echo "Compressão inválida: $compression"; exit 1;; esac
echo "Compressão SquashFS: $compression"
lb config --chroot-squashfs-compression-type "$compression" --mode debian --distribution trixie --architecture amd64 \
  --binary-image iso-hybrid --bootloaders "syslinux grub-efi" \
  --archive-areas "main contrib non-free non-free-firmware" \
  --apt-recommends false --apt-indices false --debian-installer none \
  --bootappend-live "boot=live components username=retro hostname=retrolinux locales=pt_BR.UTF-8 keyboard-layouts=br persistence quiet splash loglevel=3 systemd.show_status=false live-config.nocomponents=sudo" \
  --iso-application "RetroLinux" --iso-publisher "RetroLinux Project" --iso-volume "RETROLINUX"
cp -a "$project/config/." config/
chmod +x config/hooks/live/*.hook.chroot config/includes.chroot/usr/local/bin/* config/includes.chroot/usr/local/libexec/*
install -D -m 755 "$project/retrolinux-menu" config/includes.chroot/usr/local/bin/retrolinux-menu
install -D -m 755 "$project/retrolinux-libretro-meter.so" config/includes.chroot/usr/local/libexec/retrolinux-libretro-meter.so
RETROLINUX_RETRO64_SOURCES_DIR="$project/dist/sources" bash "$project/scripts/fetch-cores.sh" config/includes.chroot/usr/lib/retrolinux/cores
bash "$project/scripts/fetch-autoconfig.sh" config/includes.chroot/usr/share/libretro/autoconfig
python3 "$project/scripts/fetch-modern.py" config/includes.chroot/opt/retrolinux/modern
python3 "$project/scripts/build-packages.py" config/includes.chroot "$project/dist/packages"
mkdir -p config/packages.chroot
cp "$project/dist/packages/"*.deb config/packages.chroot/
iso_name=RetroLinux-0.1-R13.6-amd64.iso
if [[ ${RETROLINUX_PRIVATE_TEST_ROMS:-0} == 1 ]]; then
  [[ -z "${GITHUB_ACTIONS:-}" ]] || { echo "ROMs privadas não são permitidas no CI."; exit 1; }
  python3 "$project/scripts/private-test-roms.py" /tmp/retrolinux-private-roms config/includes.chroot/usr/share/retrolinux-private-test-roms
  iso_name=RetroLinux-0.1-R13.6-PRIVATE-TEST-amd64.iso
fi
lb build 2>&1 | tee "$project/dist/build.log"
# Validate the actual compressed tree used in the binary image, after all cleanup hooks.
bash "$project/scripts/verify-live-image.sh" "$work/binary/live/filesystem.squashfs" 2>&1 | tee "$project/dist/live-check.txt"
bash "$project/scripts/verify-offline-installer.sh" "$work/binary/live/filesystem.squashfs" 2>&1 | tee "$project/dist/installer-check.txt"
if [[ ${RETROLINUX_PRIVATE_TEST_ROMS:-0} == 1 ]]; then
  python3 "$project/scripts/check-private-roms.py" "$work/binary/live/filesystem.squashfs" "$work/config/includes.chroot/usr/share/retrolinux-private-test-roms" | tee "$project/dist/private-roms-check.txt"
fi
shopt -s nullglob
isos=("$work"/*.iso)
(( ${#isos[@]} == 1 )) || { echo "Não foi encontrada exatamente uma ISO."; exit 1; }
cp "${isos[0]}" "$project/dist/$iso_name"
# Check that both requested boot entries are actually present.
xorriso -indev "$project/dist/$iso_name" -report_el_torito plain 2>&1 | tee "$project/dist/boot-report.txt"
grep -Eq 'El Torito boot img.*BIOS' "$project/dist/boot-report.txt"
grep -Eq 'El Torito boot img.*UEFI' "$project/dist/boot-report.txt"
(cd "$project/dist" && sha256sum "$iso_name" > "$iso_name.sha256")
echo "ISO gerada em $project/dist/"
