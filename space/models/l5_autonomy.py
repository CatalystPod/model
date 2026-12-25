"""CP-L5 reference logic: command acceptance and update recovery, for review of the state rules.

A paper model with a fault-injection check. It is not flight software. The keyed hash stands in for
whatever authentication the mission selects. Rules C1..C6 and U1..U6 are defined in space/L5.md.
"""
from dataclasses import dataclass, field, replace
import hashlib
import hmac
import math


@dataclass(frozen=True)
class Command:
    asset: str              # the one unit this command is for
    counter: int
    not_before: float
    expires: float
    zone: str               # "payload" or "flight"
    body: str
    tag: bytes = b""

    def message(self):
        return repr((self.asset, self.counter, self.not_before, self.expires, self.zone, self.body)).encode()


def sign(cmd, key):
    return replace(cmd, tag=hmac.new(key, cmd.message(), hashlib.sha256).digest())


@dataclass
class Receiver:
    """Payload-side command gate. It holds no authority over the flight zone.

    `nv` is non-volatile memory and survives a reset. `clock_error_s` must be a true bound on the
    on-board time error. If it is not, C4 and C5 give no protection.
    """
    key: bytes
    asset: str
    nv: dict
    clock_error_s: float = 1.0
    log: list = field(default_factory=list)

    def accept(self, cmd, now):
        def out(reason):
            self.log.append((now, cmd.counter, reason))
            return reason
        good = hmac.new(self.key, cmd.message(), hashlib.sha256).digest()
        if not hmac.compare_digest(good, cmd.tag):
            return out("reject: authentication")            # C1
        if cmd.asset != self.asset or cmd.zone != "payload":
            return out("reject: address")                   # C2
        if cmd.counter <= self.nv.get("counter", 0):
            return out("reject: replay")                    # C3
        if not all(map(math.isfinite, (now, self.clock_error_s, cmd.not_before, cmd.expires))) \
                or self.clock_error_s < 0:
            return out("reject: time invalid")              # fail closed when time is unknown
        if now + self.clock_error_s > cmd.expires:
            return out("reject: stale")                     # C4, time error counts against the command
        if now - self.clock_error_s < cmd.not_before:
            return out("reject: early")                     # C5
        self.nv["counter"] = cmd.counter                    # C6, stored before execution
        return out("accept")


GOOD, BAD, HANGS = "good", "corrupt", "hangs"


@dataclass
class Store:
    """Non-volatile state. The recovery image is immutable and held elsewhere."""
    slots: dict = field(default_factory=lambda: {"A": (1, GOOD), "B": (1, GOOD)})
    active: str = "A"
    trial: str = ""
    tries: int = 0
    floor: int = 1


class PowerCut(Exception):
    pass


UPDATE_STEPS = 4


def other(slot):
    return "B" if slot == "A" else "A"


def update(st, version, quality, cut=None):
    """Write the inactive slot, verify, then arm a trial boot. `cut` stops before that step."""
    slot = other(st.active)

    def disarm():
        st.trial = ""                           # U1 an earlier pending trial cannot run the new content

    def erase():
        st.slots[slot] = (0, BAD)

    def write():
        st.slots[slot] = (version, quality)

    def arm():
        v, q = st.slots[slot]
        if q == BAD or v < st.floor:            # U1 digest, U2 rollback floor
            return
        st.tries = 0
        st.trial = slot                         # U3 single atomic write arms the trial

    for i, step in enumerate((disarm, erase, write, arm)):
        if cut == i:
            raise PowerCut
        step()


def boot(st, max_tries=2):
    """One power-up through to a stable image. Returns the running slot, or "recovery"."""
    while st.trial:
        v, q = st.slots[st.trial]
        if q == BAD or v < st.floor or st.tries >= max_tries:
            st.trial = ""                       # U4 fall back; digest and version are checked again here
            break
        st.tries += 1                           # counted before the attempt
        if q == GOOD:                           # U5 commit only after the health check
            st.floor = max(st.floor, st.slots[st.active][0])    # floor is the retained image's version
            st.active, st.trial = st.trial, ""
            break
        # a hang ends in an independent watchdog reset and the loop runs again
    for slot in (st.active, other(st.active)):  # U6 active, then the retained image, then recovery
        v, q = st.slots[slot]
        if q == GOOD and v >= st.floor:
            st.active = slot
            return slot
    return "recovery"
