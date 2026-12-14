"""info, regions, map."""

import json


def cmd_info(target, args):
    m = target.image
    tot = sum(c[1] for c in m.chunks)
    lo = min(c[0] for c in m.chunks)
    hi = max(c[0] + c[1] for c in m.chunks)
    print("MDMP image  version %d  flags %s  header %d B"
          % (m.version, m.flags.hex(), m.header_size))
    print("  chunks %d (resyncs %d)  mapped %d B  %d merged regions"
          % (len(m.chunks), m.resyncs, tot, len(m.merged_regions())))
    print("  address span 0x%08x .. 0x%08x" % (lo, hi))
    if target.info:
        print("  container: " + ", ".join("%s=%s" % (k, v) for k, v in target.info.items()))
    print("  arch %s   profile %s" % (target.arch.name,
          target.model.p.name if target.model else "(none)"))


def cmd_regions(target, args):
    m = target.image
    limit = int(args[args.index("--limit") + 1]) if "--limit" in args else 10 ** 9
    if "--merged" in args:
        for r in m.merged_regions()[:limit]:
            print("0x%08x .. 0x%08x  (%d KB)" % (r[0], r[1], (r[1] - r[0]) // 1024))
    else:
        for addr, l, off, mt, a2 in m.chunks[:limit]:
            extra = "" if a2 is None else "  addr2=0x%08x" % a2
            print("0x%08x  len=0x%-8x  file=%-10d  mem_type=%d%s"
                  % (addr, l, off, mt, extra))


def cmd_map(target, args):
    if not args:
        raise ValueError("map: need an output path")
    m = target.image
    obj = {"version": m.version, "flags": m.flags.hex(), "header_size": m.header_size,
           "chunk_count": len(m.chunks),
           "chunks": [{"addr": a, "len": l, "file_off": o, "mem_type": mt, "addr2": a2}
                      for (a, l, o, mt, a2) in m.chunks]}
    with open(args[0], "w") as f:
        json.dump(obj, f, indent=1)
    print("wrote region map (%d chunks) -> %s" % (len(m.chunks), args[0]))


COMMANDS = [
    ("info", cmd_info, "info", 0),
    ("regions", cmd_regions, "regions [--merged] [--limit N]", 0),
    ("map", cmd_map, "map <out.json>", 1),
]
