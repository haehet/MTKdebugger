"""Firmware ABI: per-build profiles and their auto-detection."""

import json
import os
import re
import sys

from ..arch import get_arch
from .moly import EMM_CP0, EMM_GPR_OFF, ExceptionModel
from .regset import Regset


def _int(x):
    return x if isinstance(x, int) else int(x, 0)


class Profile(object):
    def __init__(self, d, path=None):
        self.path = path
        self.name = d.get("name") or (os.path.splitext(os.path.basename(path))[0]
                                      if path else "?")
        self.description = d.get("description", "")
        self.arch = d.get("arch", "nanomips")
        get_arch(self.arch)
        self.detect = d.get("detect", {})
        emm = d.get("emm_backup") or {}
        if "buf_ptr" not in emm:
            raise ValueError("emm_backup.buf_ptr is required")
        self.emm_buf_ptr = _int(emm["buf_ptr"])
        gpr_off = _int(emm["gpr_off"]) if "gpr_off" in emm else EMM_GPR_OFF
        cp0 = [(_int(o), n) for o, n in emm["cp0"]] if "cp0" in emm else EMM_CP0
        self.emm = Regset(gpr_off, cp0)


def load_profiles(directory):
    profs = []
    if not os.path.isdir(directory):
        return profs
    for fn in sorted(os.listdir(directory)):
        if fn.endswith(".json"):
            p = os.path.join(directory, fn)
            try:
                with open(p, "r") as f:
                    profs.append(Profile(json.load(f), p))
            except Exception as e:
                print("warning: bad profile %s: %s" % (fn, e), file=sys.stderr)
    return profs


def find(profiles, name):
    for p in profiles:
        if p.name == name:
            return p
    return None


def validates(profile, image):
    return ExceptionModel(image, profile, get_arch(profile.arch)).fault_frame()[1]


def _header_match(profile, info):
    d, why = profile.detect, []
    if d.get("modem_version"):
        if not re.search(d["modem_version"], info.get("modem_version", "")):
            return None
        why.append("modem_version~=/%s/" % d["modem_version"])
    if d.get("chip"):
        if d["chip"] != info.get("chip", ""):
            return None
        why.append("chip==%s" % d["chip"])
    return why or None


def sniff(profiles, container_info, image):
    """Pick the profile whose EMM backup validates on this image; header matches go first.
    Return (Profile or None, reason)."""
    info = container_info or {}
    rejected = []
    for p in profiles:
        why = _header_match(p, info)
        if why:
            if validates(p, image):
                return p, "matched " + ", ".join(why)
            rejected.append(p.name)
    for p in profiles:
        if p.name not in rejected and validates(p, image):
            return p, "EMM backup validated against image"
    if rejected:
        return None, ("no profile matched (%s matched the header but its EMM backup "
                      "did not validate)" % ", ".join(rejected))
    return None, "no profile matched"
