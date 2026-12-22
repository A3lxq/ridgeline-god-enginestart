#!/bin/bash
set -e

: "${CTF_SECRET:?CTF_SECRET must be set}"
export CTF_SECRET

echo "[*] Bringing up vcan0 (safety bus, local to this host only)..."
ip link add vcan0 type vcan
ip link set up vcan0

echo "[*] Starting gateway relay server..."
exec python3 /opt/bus_sim.py
