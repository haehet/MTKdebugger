"""Little-endian integer helpers."""


def u16(d, o):
    return d[o] | (d[o + 1] << 8)


def u24(d, o):
    return d[o] | (d[o + 1] << 8) | (d[o + 2] << 16)


def u32(d, o):
    return d[o] | (d[o + 1] << 8) | (d[o + 2] << 16) | (d[o + 3] << 24)
