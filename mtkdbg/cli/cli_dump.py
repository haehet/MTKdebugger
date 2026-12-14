"""dump: write a memory range to a file."""


def cmd_dump(target, args):
    a = [x for x in args if x not in ("binary", "memory", "value")]
    if len(a) < 3:
        raise ValueError("dump: need <file> <start> <end>")
    out, start, end = a[0], target.resolve(a[1]), target.resolve(a[2])
    if end <= start:
        raise ValueError("dump: end (0x%x) must be > start (0x%x)" % (end, start))
    with open(out, "wb") as f:
        f.write(target.image.read(start, end - start))
    print("dumped 0x%x bytes [0x%08x, 0x%08x) -> %s" % (end - start, start, end, out))


COMMANDS = [
    ("dump", cmd_dump, "dump [binary] [memory] <file> <start> <end>  (addr or $reg)", 3),
]
