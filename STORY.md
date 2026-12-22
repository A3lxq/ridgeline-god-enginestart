# Case File 7: Three Correct Parts, One Wrong Car

Nobody at Tallow did anything you could call a mistake in isolation.
The keyless-entry team built real rolling-code signing, exactly to
spec, and never thought about what happens to a signed message after
it's used once (you've seen this before). The gateway team built a
bridge between comfort and safety buses that forwards a tidy-looking
range of diagnostic IDs, and never thought about what the receiving
side does with anything that arrives (you've seen this too). The
engine-control team built a legitimate field-service backdoor for
dealership reflashes, protected by a passcode that's only as secret
as the firmware image it's compiled into.

Each of those decisions, on its own, is a real engineering corner
that a lot of real teams cut in a lot of real vehicles. Put next to
each other, with no component owner responsible for the seams between
them, they chain into one path: a fob transmission you captured once
reaches an ECU it was never supposed to reach, and once it's there,
the ECU will hand you everything it knows, including how to turn
itself on.

**Account**: `tech` / `Tallow-Diag#1` (same taped-on credential, one
last time).
