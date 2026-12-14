"""regs: the fault register set."""

UNVALIDATED = ("  [!] EMM backup failed validation ($zero != 0 or EMM not ready): "
               "registers may be wrong.")


def cmd_regs(target, args):
    m = target.need_model()
    regs = m.registers()
    if regs is None:
        raise ValueError("regs: no EMM register backup in this dump")
    names = target.arch.gpr_names
    for i in range(0, len(names), 4):
        print("  " + "  ".join("%-4s 0x%08x" % (names[i + j], regs[names[i + j]])
              for j in range(4) if i + j < len(names)))
    print("  pc   0x%08x  cause 0x%08x  badvaddr 0x%08x"
          % (regs["pc"], regs["cause"], regs["badvaddr"]))
    print("  stat 0x%08x  errepc 0x%08x  badins 0x%08x"
          % (regs["status"], regs["errorepc"], regs["badinstr"]))
    if not m.fault_frame()[1]:
        print(UNVALIDATED)


COMMANDS = [
    ("regs", cmd_regs, "regs", 0),
]
