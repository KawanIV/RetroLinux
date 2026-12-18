#!/usr/bin/env bash
set -euo pipefail
cd /opt/retrolinux
mkdir -p dist
# O live-build precisa de montagens e criação de dispositivos dentro do container.
# Todo o trabalho e a ISO ficam no filesystem interno do container.
exec > >(tee "dist/docker-build.log") 2>&1
probe=$(mktemp -d)
if ! mount -t tmpfs -o size=1m tmpfs "$probe"; then
  rmdir "$probe"
  echo "Docker bloqueou montagens Linux. Use Docker Desktop em modo Linux ou uma VM Debian 13."
  exit 1
fi
umount "$probe"
rmdir "$probe"
echo "Iniciando geracao do RetroLinux..."
bash build.sh
