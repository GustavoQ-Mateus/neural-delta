FROM opencfd/openfoam-run:2606@sha256:4229997e74defb81548222d511b8e3b95b98305e5df41b8e88b031813fe47eeb

ENV ND_BASE_IMAGE=opencfd/openfoam-run:2606@sha256:4229997e74defb81548222d511b8e3b95b98305e5df41b8e88b031813fe47eeb \
    PYTHONPATH=/opt/nd \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get install --no-install-recommends --yes python3=3.14.3-0ubuntu2 \
    && apt-get install --only-upgrade --no-install-recommends --yes \
        apt \
        apt-utils \
        libapt-pkg7.0 \
        libbrotli1 \
        libc-bin \
        libc-gconv-modules-extra \
        libc6 \
        libcurl4t64 \
        libssl3t64 \
        login.defs \
        openssl \
        openssl-provider-legacy \
        passwd \
    && rm -rf /var/lib/apt/lists/* /usr/bin/pebble \
    && useradd --uid 10001 --create-home --shell /bin/bash cfd \
    && install --directory --owner cfd --group cfd /work

COPY case /opt/nd/case
COPY nd_cfd /opt/nd/nd_cfd

USER cfd
WORKDIR /work

ENTRYPOINT ["/openfoam/run", "python3", "-m", "nd_cfd"]
