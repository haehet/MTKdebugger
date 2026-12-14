"""Address expressions: hex literals and $reg[+/-offset]."""


def parse_address(token, registers):
    t = token.strip()
    if not t.startswith("$"):
        return int(t, 16)
    name, off = t[1:], 0
    for sep in ("+", "-"):
        p = name.find(sep)
        if p >= 0:
            off = int(name[p + 1:], 0) * (1 if sep == "+" else -1)
            name = name[:p]
            break
    regs = registers()
    if not regs or name not in regs:
        raise ValueError("$%s: %s" % (name, "no fault context" if not regs
                                      else "unknown register"))
    return (regs[name] + off) & 0xffffffff
