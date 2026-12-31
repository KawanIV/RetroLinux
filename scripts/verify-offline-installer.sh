#!/usr/bin/env bash
# Verify the actual SquashFS after live-build's APT cache/index cleanup.
# Extract only the small GRUB bundle and dpkg status, never the whole OS.
set -euo pipefail
image=${1:?Caminho de filesystem.squashfs obrigatório}
project=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
helper="$project/config/includes.chroot/usr/local/libexec/retrolinux-grub-offline"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
unsquashfs -no-progress -no-xattrs -d "$tmp/root" "$image" \
    var/lib/dpkg/status usr/share/retrolinux-installer/grub \
    etc/calamares/settings.conf etc/calamares/modules/packages.conf etc/calamares/modules/bootloader.conf
settings="$tmp/root/etc/calamares/settings.conf"
grep -qx '  - bootloader' "$settings"
grep -qx '  - retrolinux-bootloader-config' "$settings"
grep -qx '  - retrolinux-apt-refresh' "$settings"
if grep -qx '  - bootloader-config' "$settings"; then echo 'Job online ainda presente'; exit 1; fi
grep -qx "efiBootloaderId: debian" "$tmp/root/etc/calamares/modules/bootloader.conf"
for mode in bios uefi; do
    echo "Validando transação APT offline do GRUB ($mode) no SquashFS final..."
    bash "$helper" check "$mode" "$tmp/root"
done
echo "OK: os dois conjuntos GRUB estão íntegros e resolvem dependências sem rede no sistema final."
