FROM debian:12-slim

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
        python3 \
        python3-can \
        can-utils \
        iproute2 \
    && rm -rf /var/lib/apt/lists/*

COPY docker/generate_flags.py /opt/generate_flags.py
COPY docker/gateway/bus_sim.py /opt/bus_sim.py
COPY docker/gateway/entrypoint.sh /opt/entrypoint.sh
RUN chmod +x /opt/entrypoint.sh

EXPOSE 9600

ENTRYPOINT ["/opt/entrypoint.sh"]
