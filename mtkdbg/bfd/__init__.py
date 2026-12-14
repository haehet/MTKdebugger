"""Dump file formats: MUXZ container and EDBGINFO core image."""

from . import mdmp, muxz


def open_dump(path):
    """Read a dump file; return (MdmpImage, container_info)."""
    with open(path, "rb") as f:
        data = f.read()
    info = {}
    was_muxz = muxz.is_muxz(data)
    if was_muxz:
        info = muxz.header_info(data)
        data = muxz.decompress(data)
    if not mdmp.is_mdmp(data):
        if was_muxz:
            raise ValueError("MUXZ container does not hold an EDBGINFO MDMP image "
                             "(probably an ordinary MD log, not an exception dump)")
        raise ValueError("unrecognized dump: not a MUXZ container nor an EDBGINFO image")
    return mdmp.MdmpImage(data), info
