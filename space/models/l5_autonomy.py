"""CP-L5 reference logic: command acceptance and update recovery, for review of the state rules.

A paper model with a fault-injection check. It is not flight software. The keyed hash stands in for
whatever authentication the mission selects. Rules C1..C6 and U1..U6 are defined in space/L5.md.
"""
from dataclasses import dataclass, field
import hashlib
import hmac


@dataclass(frozen=True)
class Command:
    counter: int
    not_before: float
    expires: float
    zone: str               # "payload" or "flight"
    body: str
    tag: bytes = b""

    def message(self):
        return repr((self.counter, self.not_before, self.expires, self.zone, self.body)).encode()


def sign(cmd, key):
    return Command(cmd.counter, cmd.not_before, cmd.expires, cmd.zone, cmd.body,
                   hmac.new(key, cmd.message(), hashlib.sha256).digest())


@dataclass
class Receiver:
    """Payload-side command gate. It holds no authority over the flight zone."""
    key: bytes
    last_counter: int = 0
    clock_error_s: float = 1.0          # present bound on on-board time error
    log: list = field(default_factory=list)

    def accept(self, cmd, now):
        def out(reason):
            self.log.append((now, cmd.counter, reason))
            return reason
        good = hmac.new(self.key, cmd.message(), hashlib.sha256).digest()
        if not hmac.compare_digest(good, cmd.tag):
            return out("reject: authentication")            # C1
        if cmd.zone != "payload":
            return out("reject: zone")                      # C2
        if cmd.counter <= self.last_counter:
            return out("reject: replay")                    # C3
        if now + self.clock_error_s > cmd.expires:
            return out("reject: stale")                     # C4, time error counts against the command
        if now - self.clock_error_s < cmd.not_before:
            return out("reject: early")                     # C5
        self.last_counter = cmd.counter                     # C6, stored before execution
        return out("accept")


GOOD, BAD, HANGS = "good", "corrupt", "hangs"


@dataclass
class Store:
    """Non-volatile state. The recovery image is immutable."""
    slots: dict = field(default_factory=lambda: {"A": (1, GOOD), "B": (1, GOOD)})
    active: str = "A"
    trial: str = ""
    tries: int = 0
    min_version: int = 1


class PowerCut(Exception):
    pass


def update(st, version, quality, cut=None):
    """Write the inactive slot, verify, then arm a trial boot. `cut` stops after that many steps."""
    other = "B" if st.active == "A" else "A"

    def erase():
        st.slots[other] = (0, BAD)

    def write():
        st.slots[other] = (version, quality)

    def arm():
        v, q = st.slots[other]
        if q == BAD or v < st.min_version:      # U1 digest, U2 anti-rollback
            return
        st.tries = 0
        st.trial = other                        # U3 single atomic write arms the trial

    for i, step in enumerate((erase, write, arm)):
        if cut == i:
            raise PowerCut
        step()


def boot(st, max_tries=2):
    """One power-up through to a stable image. Returns the running image."""
    while st.trial:
        if st.tries >= max_tries:
            st.trial = ""                       # U4 fall back to the active slot
            break
        st.tries += 1                           # counted before the attempt
        v, q = st.slots[st.trial]
        if q == GOOD:                           # health check passed
            st.active, st.trial = st.trial, ""  # U5 commit only after health check
            st.min_version = max(st.min_version, v - 1)
            break
        # a hang ends in an independent watchdog reset and the loop runs again
    v, q = st.slots[st.active]
    return st.active if q == GOOD else "recovery"   # U6
