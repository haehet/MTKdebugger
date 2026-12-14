"""MOLY exception model: fault registers from the EMM register backup."""

EMM_READY = (0x39, 0x80)
EMM_GPR_OFF = 0x738
EMM_CP0 = [(0x7e4, "Status"), (0x850, "Cause"), (0x854, "EPC"), (0x858, "ErrorEPC"),
           (0x840, "BadVAddr"), (0x868, "Count"), (0x890, "VPEControl"),
           (0x85c, "BadInstr"), (0x860, "BadInstrX")]


class ExceptionModel(object):
    def __init__(self, image, profile, arch):
        self.img = image
        self.p = profile
        self.arch = arch
        self._regs = None

    def backup_frame(self):
        buf = self.img.read_u32(self.p.emm_buf_ptr)
        if not buf or self.img.addr_to_offset(buf + self.p.emm.gpr_off) is None:
            return None
        return self.p.emm.supply(self.img, buf, self.arch.gpr_count)

    def _validated(self, fr):
        off, value = EMM_READY
        return fr.gprs[0] == 0 and self.img.read(self.p.emm_buf_ptr + off, 1)[0] == value

    def fault_frame(self):
        """(Frame or None, validated)."""
        fr = self.backup_frame()
        return fr, (fr is not None and self._validated(fr))

    def registers(self):
        if self._regs is None:
            self._regs = {}
            fr = self.fault_frame()[0]
            if fr is not None:
                self._regs = dict(zip(self.arch.gpr_names, fr.gprs))
                for alias, name in self.arch.user_regs.items():
                    self._regs[alias] = fr.cp0.get(name, 0)
        return self._regs or None
