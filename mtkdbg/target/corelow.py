"""Core-dump target: a loaded image plus its register context."""

from .. import arch as archmod, osabi
from ..bfd import open_dump
from ..expr import parse_address
from ..osabi.moly import ExceptionModel


class CoreTarget(object):
    def __init__(self, image, arch, model=None, info=None):
        self.image = image
        self.arch = arch
        self.model = model
        self.info = info or {}

    def need_model(self):
        if self.model is None:
            raise ValueError("no firmware profile loaded "
                             "(pass --profile, or see --list-profiles)")
        return self.model

    def registers(self):
        return self.need_model().registers()

    def resolve(self, token):
        return parse_address(token, self.registers)


def core_open(path, profiles, wanted=None):
    """Return (CoreTarget, Profile or None, reason)."""
    image, info = open_dump(path)
    if wanted:
        prof = osabi.find(profiles, wanted)
        if not prof:
            raise ValueError("no such profile %r (have: %s)"
                             % (wanted, ", ".join(p.name for p in profiles) or "none"))
        reason = "forced"
    else:
        prof, reason = osabi.sniff(profiles, info, image)
    if not prof:
        return CoreTarget(image, archmod.get_arch("nanomips"), None, info), None, reason
    a = archmod.get_arch(prof.arch)
    return CoreTarget(image, a, ExceptionModel(image, prof, a), info), prof, reason
