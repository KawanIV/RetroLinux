FROM debian:13-slim
ENV DEBIAN_FRONTEND=noninteractive
WORKDIR /opt/retrolinux
COPY scripts/install-build-deps.sh /tmp/install-build-deps.sh
RUN bash /tmp/install-build-deps.sh && rm -rf /var/lib/apt/lists/*
COPY Makefile build.sh ./
COPY config/ config/
COPY scripts/ scripts/
COPY src/ src/
COPY tests/ tests/
RUN chmod +x build.sh scripts/*.sh tests/*.sh config/hooks/live/*.hook.chroot config/includes.chroot/usr/local/bin/* config/includes.chroot/usr/local/libexec/* && \
    for f in build.sh scripts/*.sh tests/*.sh; do bash -n "$f"; done
CMD ["bash", "scripts/docker-build.sh"]
