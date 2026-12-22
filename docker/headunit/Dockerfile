FROM debian:12-slim

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
        python3 \
        python3-can \
        can-utils \
        iproute2 \
        openssh-server \
        sudo \
    && rm -rf /var/lib/apt/lists/*

COPY docker/generate_flags.py /opt/generate_flags.py
COPY docker/headunit/bus_sim.py /opt/bus_sim.py
COPY docker/headunit/entrypoint.sh /opt/entrypoint.sh
RUN chmod +x /opt/entrypoint.sh

EXPOSE 22

ENTRYPOINT ["/opt/entrypoint.sh"]
