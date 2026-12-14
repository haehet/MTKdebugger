"""Architecture registry."""

from .nanomips import NanoMips

ARCHES = {a.name: a for a in (NanoMips(),)}


def get_arch(name):
    a = ARCHES.get(name)
    if a is None:
        raise ValueError("unknown arch %r (have: %s)" % (name, ", ".join(sorted(ARCHES))))
    return a
