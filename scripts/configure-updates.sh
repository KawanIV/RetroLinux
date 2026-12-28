#!/usr/bin/env bash
# Configure an installed R12.7 or later. Public key only.
set -euo pipefail
if [[ $# != 4 || $EUID != 0 ]]; then
  echo "Uso: sudo bash $0 DONO/REPO development|beta|stable CHAVE_PUBLICA.asc FINGERPRINT" >&2
  exit 2
fi
repo=$1; channel=$2; public=$3; expected=${4^^}
[[ "$repo" =~ ^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$ && "$channel" =~ ^(development|beta|stable)$ && "$expected" =~ ^[A-F0-9]{40}$ ]] || exit 2
test -f "$public"
export GNUPGHOME=$(mktemp -d)
trap 'rm -rf "$GNUPGHOME"' EXIT
chmod 700 "$GNUPGHOME"
# Refuse keys with other primary fingerprints, including extra secret keys.
gpg --batch --with-colons --show-keys "$public" > "$GNUPGHOME/keys"
actual=$(awk -F: '$1=="pub"{want=1;n++} $1=="fpr"&&want{print $10;want=0} END{if(n!=1)exit 1}' "$GNUPGHOME/keys")
[[ "$actual" == "$expected" ]] || { echo "Fingerprint diferente; configuração cancelada." >&2; exit 1; }
gpg --batch --import "$public"
[[ -z "$(gpg --batch --list-secret-keys --with-colons | grep '^sec:' || true)" ]] || { echo "Use apenas a chave pública." >&2; exit 1; }
gpg --batch --export "$expected" > "$GNUPGHOME/update-key.gpg"
test -s "$GNUPGHOME/update-key.gpg"
printf '{"repository":"%s","channel":"%s"}\n' "$repo" "$channel" > "$GNUPGHOME/update.json"
install -d -o root -g root -m 755 /etc/retrolinux
install -o root -g root -m 644 "$GNUPGHOME/update-key.gpg" /etc/retrolinux/update-key.gpg.new
install -o root -g root -m 644 "$GNUPGHOME/update.json" /etc/retrolinux/update.json.new
mv -T /etc/retrolinux/update-key.gpg.new /etc/retrolinux/update-key.gpg
mv -T /etc/retrolinux/update.json.new /etc/retrolinux/update.json
echo "Atualizações configuradas: $repo/$channel (ainda não foi instalada nenhuma atualização)."
