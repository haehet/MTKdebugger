"""MUXZ container: TLV header + Snappy-compressed blocks."""

from ..support import u16, u24

MAGIC = b"\x4d\x55\x5a\x1a"

TLV_NAMES = {
    0x00: "END", 0x01: "VERSION", 0x02: "MAX_BLOCK_SIZE", 0x03: "FILETIME",
    0x04: "SESSION_TIME", 0x05: "AP_MD_TIME", 0xA0: "CHIP", 0xA1: "MODEM_VERSION",
    0xA2: "MODEM_BUILD_DATE", 0xA3: "DB_GUID", 0xA4: "SIGN",
}


def is_muxz(data):
    return data[:4] == MAGIC


def _read_varint(buf, pos):
    result = shift = 0
    while True:
        b = buf[pos]
        pos += 1
        result |= (b & 0x7F) << shift
        if not (b & 0x80):
            return result, pos
        shift += 7


def snappy_decompress(data):
    """Decompress one raw Snappy block (pure Python, no dependencies)."""
    exp_len, pos = _read_varint(data, 0)
    out = bytearray()
    n = len(data)
    while pos < n:
        tag = data[pos]
        pos += 1
        et = tag & 0x03
        if et == 0:
            ln = tag >> 2
            if ln >= 60:
                nb = ln - 59
                ln = 0
                for i in range(nb):
                    ln |= data[pos + i] << (8 * i)
                pos += nb
            ln += 1
            out += data[pos:pos + ln]
            pos += ln
        else:
            if et == 1:
                length = ((tag >> 2) & 0x07) + 4
                off = (((tag >> 5) & 0x07) << 8) | data[pos]
                pos += 1
            elif et == 2:
                length = (tag >> 2) + 1
                off = data[pos] | (data[pos + 1] << 8)
                pos += 2
            else:
                length = (tag >> 2) + 1
                off = (data[pos] | (data[pos + 1] << 8)
                       | (data[pos + 2] << 16) | (data[pos + 3] << 24))
                pos += 4
            start = len(out) - off
            if off >= length:
                out += out[start:start + length]
            else:
                pat = bytes(out[start:])
                out += (pat * (length // off + 1))[:length]
    if exp_len != len(out):
        raise ValueError("snappy length mismatch %d/%d" % (exp_len, len(out)))
    return bytes(out)


def parse_tlvs(data):
    """Return (list_of_(type,len,value), data_block_start_offset)."""
    if data[:4] != MAGIC:
        raise ValueError("not a MUXZ container")
    pos = 4
    tlvs = []
    while True:
        t = data[pos]
        ln = u16(data, pos + 1)
        val = bytes(data[pos + 3:pos + 3 + ln])
        tlvs.append((t, ln, val))
        pos += 3 + ln
        if t == 0x00:
            break
    return tlvs, pos


def header_info(data):
    """Extract {chip, modem_version, modem_build_date} from the TLV header.
    Used for firmware auto-detection."""
    info = {}
    for t, ln, val in parse_tlvs(data)[0]:
        name = TLV_NAMES.get(t)
        if name in ("CHIP", "MODEM_VERSION", "MODEM_BUILD_DATE"):
            info[name.lower()] = val.split(b"\x00", 1)[0].decode("latin-1", "replace")
    return info


def decompress(data):
    """Decompress a MUXZ container to its raw payload bytes."""
    _, pos = parse_tlvs(data)
    out = bytearray()
    n = len(data)
    while pos + 6 <= n:
        raw = u24(data, pos)
        comp = u24(data, pos + 3)
        if raw == 0 and comp == 0:
            pos += 6
            continue
        if pos + 6 + comp > n:
            break
        out += snappy_decompress(data[pos + 6:pos + 6 + comp])
        pos += 6 + comp
    return bytes(out)
