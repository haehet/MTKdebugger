"""Register sets: where each register sits inside a saved block."""

from ..support import u32


class Frame(object):
    def __init__(self, addr, gprs, cp0):
        self.addr = addr
        self.gprs = gprs
        self.cp0 = cp0


class Regset(object):
    def __init__(self, gpr_off, cp0):
        self.gpr_off = gpr_off
        self.cp0 = list(cp0)        # [(offset, name)]

    def supply(self, image, base, gpr_count):
        raw = image.read(base + self.gpr_off, gpr_count * 4)
        gprs = [u32(raw, i * 4) for i in range(gpr_count)]
        cp0 = {name: image.read_u32(base + off) for off, name in self.cp0}
        return Frame(base, gprs, cp0)
