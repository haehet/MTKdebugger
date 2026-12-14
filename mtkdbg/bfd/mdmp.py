"""EDBGINFO core image: 0xCE chunk stream mapping modem addresses to file offsets."""

import bisect

from ..support import u16, u32

MAGIC = b"EDBGINFO"
MAXLEN = 0x8000000


def is_mdmp(data):
    return data[:8] == MAGIC


class MdmpImage(object):
    def __init__(self, data):
        if not is_mdmp(data):
            raise ValueError("not an EDBGINFO MDMP image")
        self.data = data
        self.version = u32(data, 8)
        self.flags = data[12:16]
        self.chunks = []        # (addr, length, file_off, mem_type, addr2)
        self._starts = []
        self._parse()

    def _hdr(self, p):
        d = self.data
        n = len(d)
        if p + 8 > n or d[p] != 0xCE:
            return None
        mt = d[p + 1]
        addr = u32(d, p + 2)
        flag = mt & 0x80
        lenpos = p + 10 if flag else p + 6
        if lenpos + 2 > n:
            return None
        l = u16(d, lenpos)
        if l == 0xFFFF:
            if lenpos + 6 > n:
                return None
            l = u32(d, lenpos + 2)
            data_off = lenpos + 6
        else:
            data_off = lenpos + 2
        return data_off, addr, l, (mt & 0x7F), (u32(d, p + 6) if flag else None)

    def _chain(self, p, need):
        n = len(self.data)
        c = 0
        q = p
        while c < need:
            h = self._hdr(q)
            if not h or h[2] == 0 or h[2] > MAXLEN or h[0] + h[2] > n:
                break
            q = h[0] + h[2]
            c += 1
        return c

    def _parse(self):
        d = self.data
        n = len(d)
        start = None
        for p in range(8, 0x1000):
            if d[p] == 0xCE and self._chain(p, 16) >= 16:
                start = p
                break
        if start is None:
            raise ValueError("no pack-header chunk stream found")
        self.header_size = start
        self.resyncs = 0
        p = start
        while p < n:
            h = self._hdr(p)
            if not h or h[2] == 0 or h[2] > MAXLEN or h[0] + h[2] > n:
                nxt = d.find(b"\xce", p + 1)
                ok = False
                while nxt != -1 and nxt < p + 0x200000:
                    if self._chain(nxt, 16) >= 16:
                        self.resyncs += 1
                        p = nxt
                        ok = True
                        break
                    nxt = d.find(b"\xce", nxt + 1)
                if not ok:
                    break
                continue
            data_off, addr, l, mt, a2 = h
            self.chunks.append((addr, l, data_off, mt, a2))
            p = data_off + l
        self.end = p
        self.chunks.sort()
        self._starts = [c[0] for c in self.chunks]

    def addr_to_offset(self, a):
        i = bisect.bisect_right(self._starts, a) - 1
        for j in range(max(0, i - 2), min(len(self.chunks), i + 3)):
            addr, l, off, mt, a2 = self.chunks[j]
            if addr <= a < addr + l:
                return off + (a - addr)
        return None

    def offset_to_addr(self, fo):
        for addr, l, off, mt, a2 in self.chunks:
            if off <= fo < off + l:
                return addr + (fo - off)
        return None

    def read(self, a, ln, fill=0):
        out = bytearray()
        fb = bytes([fill])
        while ln > 0:
            i = bisect.bisect_right(self._starts, a) - 1
            hit = None
            for j in range(max(0, i - 2), min(len(self.chunks), i + 3)):
                addr, l, off, mt, a2 = self.chunks[j]
                if addr <= a < addr + l:
                    hit = (addr, l, off)
                    break
            if hit:
                addr, l, off = hit
                take = min(ln, addr + l - a)
                out += self.data[off + (a - addr):off + (a - addr) + take]
                a += take
                ln -= take
            else:
                out += fb
                a += 1
                ln -= 1
        return bytes(out)

    def read_u32(self, a):
        return u32(self.read(a, 4), 0)

    def read_cstr(self, a, maxlen=48, minlen=4):
        raw = self.read(a, maxlen)
        out = []
        for b in raw:
            if b == 0:
                break
            if 32 <= b < 127:
                out.append(chr(b))
            else:
                return None
        s = "".join(out)
        return s if len(s) >= minlen else None

    def merged_regions(self):
        out = []
        for addr, l, off, mt, a2 in self.chunks:
            if out and addr == out[-1][1]:
                out[-1][1] = addr + l
            else:
                out.append([addr, addr + l])
        return out
