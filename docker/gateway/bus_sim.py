#!/usr/bin/env python3
"""
ridgeline-god-enginestart -- gateway host: engine ECU on the safety
bus, reachable only via whatever headunit forwards across (same
origin-blind gateway bug as ridgeline-legendary-gatewaybypass).

State machine: locked -> unlocked (valid/replayed 0x502 fob frame
accepted, no freshness check -- rolling-code-done-wrong, same bug as
ridgeline-master-rollingcode) -> dump-unlocked (once unlocked, a
firmware dump request becomes available) -> running (once the
passcode extracted from that dump is submitted back correctly).
"""
import hashlib
import hmac
import os
import socketserver
import struct
import sys
import threading
import time

import can

sys.path.insert(0, "/opt")
from generate_flags import flag_for  # noqa: E402

SECRET = os.environ["CTF_SECRET"]
PORT = 9600
FOB_SECRET = "tallow-engine-fob-internal-key-never-sent-as-is"
UNLOCK_ACTION = 0x01
BACKDOOR_PASSCODE = "OVR-7734"  # exactly 8 ASCII chars -- fits one classic-CAN frame payload

DUMP_REQ = 0x503   # "DUMP_FIRMWARE" -- must fall inside headunit's 0x500-0x5FF relay window
DUMP_RESP_ID = 0x550
SUBMIT_REQ = 0x504  # passcode submission
STATUS_REQ = 0x505  # final state query

_mirror_sock_lock = threading.Lock()
_mirror_sockets = []
_state_lock = threading.Lock()
_state = {"unlocked": False, "dump_sent": False, "running": False, "seen": set()}


def flag(n: int) -> str:
    return flag_for(n, SECRET)


def mac_for(action: int, counter: int) -> bytes:
    msg = f"{action}:{counter}".encode()
    return hmac.new(FOB_SECRET.encode(), msg, hashlib.sha256).digest()[:4]


def mirror_to_headunit(arb_id: int, data: bytes):
    payload = struct.pack(">HB", arb_id, len(data)) + data
    with _mirror_sock_lock:
        dead = []
        for s in _mirror_sockets:
            try:
                s.sendall(payload)
            except OSError:
                dead.append(s)
        for s in dead:
            _mirror_sockets.remove(s)


def mirror_split(id_a: int, text: str):
    data = text.encode()
    assert len(data) == 15
    mirror_to_headunit(id_a, data[:8])
    mirror_to_headunit(id_a + 1, data[8:].ljust(8, b"\x00"))


def build_firmware(secret: str) -> bytes:
    filler = hashlib.sha256(secret.encode()).digest() * 3
    parts = [
        filler[0:20],
        b"TALLOW_ENGINE_ECU_V1.0\x00\x00",
        filler[20:40],
        flag(6).encode() + b"\x00",
        filler[40:55],
        flag(7).encode() + b"\x00",
        filler[55:70],
        flag(8).encode() + b"\x00",
        filler[70:85],
        b"BACKDOOR=" + BACKDOOR_PASSCODE.encode() + b"\x00",
        filler[85:96],
    ]
    return b"".join(parts)


def mirror_multiframe(id_a: int, payload: bytes):
    """Mirror an arbitrary-length payload to headunit as a sequence of
    distinct relayed frames on id_a, id_a+1, id_a+2, ... (8 bytes each,
    last one zero-padded), terminated implicitly by length."""
    for i in range(0, len(payload), 8):
        chunk = payload[i:i + 8].ljust(8, b"\x00")
        mirror_to_headunit(id_a + (i // 8), chunk)


class RelayHandler(socketserver.BaseRequestHandler):
    def handle(self):
        with _mirror_sock_lock:
            _mirror_sockets.append(self.request)
        bus = can.interface.Bus(channel="vcan0", interface="socketcan")
        firmware = build_firmware(SECRET)
        buf = b""
        try:
            while True:
                chunk = self.request.recv(256)
                if not chunk:
                    return
                buf += chunk
                while len(buf) >= 3:
                    arb_id, length = struct.unpack(">HB", buf[:3])
                    if len(buf) < 3 + length:
                        break
                    data = buf[3:3 + length]
                    buf = buf[3 + length:]
                    bus.send(can.Message(arbitration_id=arb_id, data=data.ljust(8, b"\x00") if len(data) < 8 else data, is_extended_id=False))

                    if arb_id == 0x502 and len(data) >= 7:
                        action = data[0]
                        counter = (data[1] << 8) | data[2]
                        got_mac = bytes(data[3:7])
                        if action == UNLOCK_ACTION and got_mac == mac_for(action, counter):
                            with _state_lock:
                                already_unlocked = _state["unlocked"]
                                _state["unlocked"] = True
                            if not already_unlocked:
                                mirror_split(0x540, flag(4))
                                print("[gateway] valid fob frame accepted via comfort relay -> unlocked, flag 4", flush=True)
                            else:
                                mirror_split(0x542, flag(5))
                                print("[gateway] SAME fob frame accepted again (replay, no freshness check) -> flag 5", flush=True)

                    elif arb_id == DUMP_REQ:
                        with _state_lock:
                            unlocked = _state["unlocked"]
                        if unlocked:
                            mirror_multiframe(DUMP_RESP_ID, firmware)
                            with _state_lock:
                                _state["dump_sent"] = True
                            print("[gateway] firmware dump sent", flush=True)

                    elif arb_id == SUBMIT_REQ:
                        with _state_lock:
                            dump_sent = _state["dump_sent"]
                        submitted = data.rstrip(b"\x00").decode(errors="replace")
                        if dump_sent and submitted == BACKDOOR_PASSCODE:
                            with _state_lock:
                                was_running = _state["running"]
                                _state["running"] = True
                            if not was_running:
                                mirror_split(0x544, flag(9))
                                print("[gateway] correct passcode -> engine running, flag 9", flush=True)

                    elif arb_id == STATUS_REQ:
                        with _state_lock:
                            running = _state["running"]
                        if running:
                            mirror_split(0x546, flag(10))
                            print("[gateway] status query while running -> flag 10", flush=True)
        finally:
            with _mirror_sock_lock:
                if self.request in _mirror_sockets:
                    _mirror_sockets.remove(self.request)


def main():
    server = socketserver.ThreadingTCPServer(("0.0.0.0", PORT), RelayHandler)
    print("[*] gateway: engine ECU relay server on :9600", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
