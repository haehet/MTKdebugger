"""x: examine memory; tele: follow pointer chains."""


_XSIZE = {"b": 1, "h": 2, "w": 4, "g": 8}


def _parse_xspec(spec):
    digits = "".join(c for c in spec if c.isdigit())
    count = int(digits) if digits else 1
    fmt, size = "x", 4
    for ch in spec:
        if ch in _XSIZE:
            size = _XSIZE[ch]
        elif ch in "xducsat":
            fmt = ch
    return count, fmt, size


def cmd_x(target, args):
    spec, rest = None, []
    for a in args:
        if a.startswith("/"):
            spec = a[1:]
        else:
            rest.append(a)
    if spec is None and len(rest) >= 2:
        spec, rest = rest[0], rest[1:]
    count, fmt, size = _parse_xspec(spec) if spec else (1, "x", 4)
    if not rest:
        raise ValueError("x: need an address, e.g. 'x/16xw 0x29042820'")
    addr = target.resolve(rest[-1])
    img = target.image
    if fmt == "s":
        for _ in range(count):
            raw = img.read(addr, 256)
            n = raw.find(b"\x00")
            s = raw[:n] if n >= 0 else raw
            print("0x%08x:\t\"%s\"" % (addr, s.decode("latin-1")))
            addr += len(s) + (1 if n >= 0 else 0)
        return
    if fmt == "c":
        raw = img.read(addr, count)
        for i in range(count):
            ch = raw[i]
            print("0x%08x:\t0x%02x  %s" % (addr + i, ch, chr(ch) if 32 <= ch < 127 else "."))
        return
    per_line = {1: 8, 2: 8, 4: 4, 8: 2}[size]
    raw = img.read(addr, count * size)
    for i in range(0, count, per_line):
        cells = []
        for j in range(i, min(i + per_line, count)):
            v = int.from_bytes(raw[j * size:(j + 1) * size], "little")
            if fmt == "d" and v >= 1 << (size * 8 - 1):
                v -= 1 << (size * 8)
            cells.append("%d" % v if fmt in "du" else "%0*x" % (size * 2, v))
        print("0x%08x:\t%s" % (addr + i * size, "  ".join(cells)))


def _telescope(img, slot, limit=5):
    vals, seen, src, cyc = [], set(), slot, False
    for _ in range(limit):
        if img.addr_to_offset(src) is None:
            break
        v = img.read_u32(src)
        vals.append(v)
        if img.addr_to_offset(v) is None:
            break
        if v in seen:
            cyc = True
            break
        seen.add(v)
        src = v
    return vals, src, cyc


def cmd_tele(target, args):
    img = target.image
    if args:
        addr = target.resolve(args[0])
    else:
        regs = target.registers()
        addr = regs.get("sp", 0) if regs else 0
        if not addr:
            raise ValueError("tele: no fault $sp; give an address")
    count = int(args[1], 0) if len(args) >= 2 else 8
    prev, rep = None, 0
    for i in range(count):
        slot = addr + i * 4
        vals, src, cyc = _telescope(img, slot)
        s = img.read_cstr(src) if vals else None
        key = (tuple(vals), cyc, s)
        if key == prev:
            rep += 1
            continue
        if rep:
            print("        ... %d identical ..." % rep)
            rep = 0
        if not vals:
            body = "0x%08x (unmapped)" % slot
        else:
            body = " -> ".join(["0x%08x" % slot] + ["0x%08x" % v for v in vals])
            if cyc:
                body += " (cycle)"
            elif s:
                body += " ('%s')" % (s if len(s) <= 24 else s[:24] + "...")
        print("%02x:%04x| %s" % (i, i * 4, body))
        prev = key
    if rep:
        print("        ... %d identical ..." % rep)


COMMANDS = [
    ("x", cmd_x, "x/[count][fmt][size] <addr|$reg>  (fmt x d u c s; size b h w g)", 1),
    ("tele", cmd_tele, "tele [addr|$reg] [count]  (telescope; default fault $sp)", 0),
]
