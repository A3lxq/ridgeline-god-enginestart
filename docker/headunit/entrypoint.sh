#!/bin/bash
set -e

: "${CTF_SECRET:?CTF_SECRET must be set}"
export CTF_SECRET

TECH_PASSWORD="Tallow-Diag#1"  # fixed/narrative -- same credential, same laptop (see STORY.md)

echo "[*] Bringing up vcan0 (comfort/body bus)..."
ip link add vcan0 type vcan
ip link set up vcan0

echo "[*] Starting bus simulator..."
nohup python3 /opt/bus_sim.py >/var/log/bus_sim.log 2>&1 &

echo "[*] Provisioning low-privilege diagnostic account..."
if ! id tech &>/dev/null; then
    useradd -m -s /bin/bash tech
fi
echo "tech:${TECH_PASSWORD}" | chpasswd
usermod -aG dialout tech || true

mkdir -p /run/sshd
ssh-keygen -A

cat <<'EOF' > /home/tech/README.txt
Diagnostic laptop -- connected to vehicle comfort/body CAN bus (vcan0).
This head unit also bridges some traffic to a separate gateway ECU you
cannot reach directly.
EOF
chown tech:tech /home/tech/README.txt

service ssh start
exec tail -f /var/log/bus_sim.log
