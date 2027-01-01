#!/usr/bin/env bash
# Verify the actual SquashFS after live-build's APT cache/index cleanup.
# Extract only the small GRUB bundle and dpkg status, never the whole OS.
set -euo pipefail
image=${1:?Caminho de filesystem.squashfs obrigatório}
project=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
libexec=usr/local/libexec
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
unsquashfs -no-progress -no-xattrs -d "$tmp/root" "$image" \
    var/lib/dpkg/status usr/share/retrolinux-installer/grub \
    etc/calamares/settings.conf etc/calamares/modules/packages.conf etc/calamares/modules/bootloader.conf \
    "$libexec/retrolinux-grub-offline" "$libexec/retrolinux-bootloader-config" "$libexec/retrolinux-install-root" "$libexec/retrolinux-live-cleanup"
# Execute exactly the helper in the final image, not a potentially newer
# source file in the builder. Detect an outdated payload before releasing.
for name in retrolinux-grub-offline retrolinux-bootloader-config retrolinux-install-root retrolinux-live-cleanup; do
    cmp "$project/config/includes.chroot/$libexec/$name" "$tmp/root/$libexec/$name" || {
        echo "ERRO: auxiliar do instalador no SquashFS não corresponde ao código: $name" >&2
        exit 1
    }
done
helper="$tmp/root/$libexec/retrolinux-grub-offline"
settings="$tmp/root/etc/calamares/settings.conf"
grep -qx '  - bootloader' "$settings"
grep -qx '  - retrolinux-bootloader-config' "$settings"
grep -qx '  - retrolinux-apt-refresh' "$settings"
# One custom job, after unpackfs and after the offline configuration helper.
awk '
    /^  - unpackfs$/ { unpack=NR }
    /^  - retrolinux-apt-refresh$/ { refresh=NR }
    /^  - retrolinux-bootloader-config$/ { boot=NR; ++count }
    /^  - retrolinux-live-cleanup$/ { cleanup=NR; ++clean_count }
    END { exit !(count==1 && clean_count==1 && unpack>0 && refresh>unpack && boot>refresh && cleanup>boot) }
' "$settings"
if grep -Eq '^  - (bootloader-config|packages)$' "$settings"; then echo 'Job online ainda presente'; exit 1; fi
# Packages module must not refresh repositories or upgrade the system.
if [[ -f "$tmp/root/etc/calamares/modules/packages.conf" ]]; then
    grep -qx 'update_db: false' "$tmp/root/etc/calamares/modules/packages.conf"
    grep -qx 'update_system: false' "$tmp/root/etc/calamares/modules/packages.conf"
fi
grep -qx "efiBootloaderId: debian" "$tmp/root/etc/calamares/modules/bootloader.conf"
for mode in bios uefi; do
    echo "Validando transação APT offline do GRUB ($mode) no SquashFS final..."
    bash "$helper" check "$mode" "$tmp/root"
done
echo "OK: os dois conjuntos GRUB estão íntegros e resolvem dependências sem rede no sistema final."

echo "Validando a limpeza Live sem repositórios no SquashFS final..."
bash "$tmp/root/$libexec/retrolinux-live-cleanup" check "$tmp/root"
