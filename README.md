# Ridgeline -- Engine Start

![banner](banner.jpeg)

**Difficulty: God tier.** Capstone, seventh box of **Ridgeline**.
Same two-host shape as the gatewaybypass box (`headunit` front door,
comfort bus; `gateway` safety bus, no front door) but now chains
three techniques end to end:

1. **Rolling-code replay** ([`ridgeline-master-rollingcode`](../ridgeline-master-rollingcode) technique) —
   a keyless-entry fob periodically sends a validly-signed
   `remote_unlock` frame on `0x502`. Capture one; it stays valid
   forever.
2. **Gateway filtering gap** ([`ridgeline-legendary-gatewaybypass`](../ridgeline-legendary-gatewaybypass) technique) —
   `0x502` falls inside the comfort-to-safety forwarding block, so a
   replayed fob frame reaches the engine ECU on the other host.
3. **Firmware-dump backdoor** ([`ridgeline-expert-firmwaredump`](../ridgeline-expert-firmwaredump) technique) —
   once unlocked, request a firmware dump (`0x50`), extract a
   hardcoded backdoor passcode via static analysis, submit it back
   (`0x51`) to actually start the engine.

> "Three different teams built three different parts of this. Each
> one's part works exactly as specified." — see [`STORY.md`](STORY.md).

## Running it

```bash
docker network create rl-god-net
docker build -t ctf-boxes/ridgeline-god-enginestart-gateway:latest -f docker/gateway/Dockerfile .
docker build -t ctf-boxes/ridgeline-god-enginestart-headunit:latest -f docker/headunit/Dockerfile .
docker run -d --network rl-god-net --network-alias gateway --cap-add=NET_ADMIN \
    -e CTF_SECRET=<any-string> ctf-boxes/ridgeline-god-enginestart-gateway:latest
docker run -d --network rl-god-net --cap-add=NET_ADMIN -e CTF_SECRET=<any-string> \
    -e GATEWAY_HOST=gateway -p 2222:22 ctf-boxes/ridgeline-god-enginestart-headunit:latest
```

SSH into `headunit` as `tech` (password: `Tallow-Diag#1`). Sniff
`0x502` for a captured fob frame and `cansend` it back (flag 4, then
flag 5 if you send the same captured frame a second time — it's
still valid). Then `cansend vcan0 503#00...` to request the firmware
dump (flags 6-8 embedded in the dump, found via `strings`-style
analysis), extract the `BACKDOOR=` passcode, and `cansend` it on
`0x504` as ASCII bytes (flag 9). Finally query `0x505` for status
(flag 10) to confirm the engine is genuinely running.

## More

- [`STORY.md`](STORY.md) — the in-universe case file
