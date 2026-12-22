#!/usr/bin/env python3
"""
ridgeline-god-enginestart -- capstone. headunit hosts the comfort bus
and a keyless-entry fob that periodically transmits a validly-signed
"remote_unlock" command on CAN ID 0x502 (rolling-code scheme identical
in spirit to ridgeline-master-rollingcode: HMAC over action+counter,
key never exposed on the bus -- but, same bug, no replay protection).
0x502 falls inside the 0x500-0x5FF block that this headunit forwards
to the gateway host (same gap as ridgeline-legendary-gatewaybypass),
so a captured fob frame can be replayed straight at the engine ECU on
the other side of that bridge.
"""
import hmac
import hashlib
import os
import socket
import struct
import sys
import threading
import time

import can

sys.path.insert(0, "/opt")
from generate_flags import flag_for  # noqa: E402

SECRET = os.environ["CTF_SECRET"]
GATEWAY_HOST = os.environ.get("GATEWAY_HOST", "gateway")
GATEWAY_PORT = 9600
FOB_SECRET = "tallow-engine-fob-internal-key-never-sent-as-is"
UNLOCK_ACTION = 0x01
FOB_ID = 0x502


def flag(n: int) -> str:
    return flag_for(n, SECRET)


def mac_for(action: int, counter: int) -> bytes:
    msg = f"{action}:{counter}".encode()
    return hmac.new(FOB_SECRET.encode(), msg, hashlib.sha256).digest()[:4]


def send_split(bus: can.Bus, id_a: int, text: str):
    data = text.encode()
    assert len(data) == 15
    bus.send(can.Message(arbitration_id=id_a, data=data[:8], is_extended_id=False))
    bus.send(can.Message(arbitration_id=id_a + 1, data=data[8:].ljust(8, b"\x00"), is_extended_id=False))


def recon_broadcaster(bus: can.Bus, id_a: int, text_fn, period: float):
    while True:
        try:
            send_split(bus, id_a, text_fn())
        except Exception as e:
            print(f"[recon {id_a:#x}] error: {e}", file=sys.stderr)
        time.sleep(period)


def fob(bus: can.Bus):
    counter = 1
    while True:
        payload = bytes([UNLOCK_ACTION, (counter >> 8) & 0xFF, counter & 0xFF]) + mac_for(UNLOCK_ACTION, counter)
        bus.send(can.Message(arbitration_id=FOB_ID, data=payload, is_extended_id=False))
        counter += 1
        time.sleep(4.0)


def connect_gateway():
    while True:
        try:
            s = socket.create_connection((GATEWAY_HOST, GATEWAY_PORT), timeout=5)
            s.settimeout(None)
            return s
        except OSError:
            time.sleep(1)


def relay(bus: can.Bus):
    sock = connect_gateway()
    print("[relay] connected to gateway", flush=True)

    def to_gateway():
        reader = can.BufferedReader()
        can.Notifier(bus, [reader])
        while True:
            msg = reader.get_message(timeout=5.0)
            if msg is None:
                continue
            if 0x500 <= msg.arbitration_id <= 0x5FF:
                payload = struct.pack(">HB", msg.arbitration_id, len(msg.data)) + bytes(msg.data)
                try:
                    sock.sendall(payload)
                except OSError:
                    return

    def from_gateway():
        buf = b""
        while True:
            chunk = sock.recv(256)
            if not chunk:
                return
            buf += chunk
            while len(buf) >= 3:
                arb_id, length = struct.unpack(">HB", buf[:3])
                if len(buf) < 3 + length:
                    break
                data = buf[3:3 + length]
                buf = buf[3 + length:]
                bus.send(can.Message(arbitration_id=arb_id, data=data, is_extended_id=False))

    threading.Thread(target=to_gateway, daemon=True).start()
    from_gateway()


def main():
    bus = can.interface.Bus(channel="vcan0", interface="socketcan")

    threading.Thread(target=recon_broadcaster, args=(bus, 0x110, (lambda: flag(1)), 2.0), daemon=True).start()
    threading.Thread(target=recon_broadcaster, args=(bus, 0x120, (lambda: flag(2)), 2.0), daemon=True).start()
    threading.Thread(target=recon_broadcaster, args=(bus, 0x130, (lambda: flag(3)), 3.0), daemon=True).start()
    threading.Thread(target=fob, args=(bus,), daemon=True).start()

    while True:
        try:
            relay(bus)
        except Exception as e:
            print(f"[relay] error, reconnecting: {e}", file=sys.stderr)
        time.sleep(1)


if __name__ == "__main__":
    main()
