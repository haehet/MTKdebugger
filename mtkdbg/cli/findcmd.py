"""find: search dump memory for a value or byte string."""

import re

_SIZE = {"b": 1, "h": 2, "w": 4, "g": 8}
_HEX = re.compile(r"0[xX][0-9a-fA-F]+$")
_MAX = 50
_SCAN_CAP = 5000


def _addr_of(img, off, n):
    a = img.offset_to_addr(off)
    if a is None or img.offset_to_addr(off + n - 1) != a + n - 1:
        return None
    return a


def _string(text):
    return text.encode("latin-1"), '"%s"' % text


def _needle(target, rest, size):
    """A single token that is $reg or 0x... is a value; anything else is text
    (quotes are optional, and force text for a 0x-looking string)."""
    tok, joined = rest[0], " ".join(rest)
    if len(joined) >= 2 and joined[0] in "\"'" and joined[-1] == joined[0]:
        return _string(joined[1:-1])
    if len(rest) == 1 and (tok.startswith("$") or _HEX.match(tok)):
        val = target.resolve(tok) if tok.startswith("$") else int(tok, 16)
        try:
            return val.to_bytes(size, "little"), "0x%0*x" % (size * 2, val)
        except OverflowError:
            raise ValueError("find: 0x%x does not fit in %d byte(s); pick a larger size"
                             % (val, size))
    return _string(joined)


def cmd_find(target, args):
    size, rest = 4, []
    for a in args:
        if a.startswith("/") and a[1:] in _SIZE:
            size = _SIZE[a[1:]]
        else:
            rest.append(a)
    if not rest:
        raise ValueError('find: need a value or "string"')
    needle, what = _needle(target, rest, size)
    if not needle:
        raise ValueError("find: empty search value")
    img = target.image
    shown, total, off = [], 0, img.data.find(needle)
    while off != -1 and total < _SCAN_CAP:
        a = _addr_of(img, off, len(needle))
        if a is not None:
            total += 1
            if len(shown) < _MAX:
                shown.append(a)
        off = img.data.find(needle, off + 1)
    for a in shown:
        print("0x%08x" % a)
    if total == 0:
        print("find: %s not found" % what)
    elif total >= _SCAN_CAP:
        print("(%d+ matches; showing first %d)" % (_SCAN_CAP, len(shown)))
    elif total > len(shown):
        print("(%d matches; showing first %d)" % (total, len(shown)))
    else:
        print("(%d match%s)" % (total, "" if total == 1 else "es"))


COMMANDS = [
    ("find", cmd_find, 'find [/b|/h|/w|/g] <value|"string">', 1),
]
