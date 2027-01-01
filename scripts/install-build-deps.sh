#!/usr/bin/env bash
set -euo pipefail
if [[ $(id -u) != 0 ]]; then echo "Execute com sudo."; exit 1; fi
. /etc/os-release
[[ "$ID" == debian && "$VERSION_CODENAME" == trixie && $(dpkg --print-architecture) == amd64 ]] || { echo "Use Debian 13 (trixie) amd64."; exit 1; }
apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y live-build debootstrap xorriso squashfs-tools   isolinux syslinux-common grub-pc-bin grub-efi-amd64-bin mtools   g++ make pkg-config libsdl2-dev libsdl2-ttf-dev libsdl2-image-dev curl unzip ca-certificates python3 python3-cairo libarchive13t64 fonts-dejavu-core rsync kmod xz-utils file gnupg gpgv
# Retro64 is built from its pinned source in the same Debian 13 builder.
DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends git nasm yasm binutils libgl-dev libegl-dev libgles-dev libx11-dev libxext-dev libpng-dev zlib1g-dev libzstd-dev libfreetype6-dev libxxhash-dev libvulkan-dev
