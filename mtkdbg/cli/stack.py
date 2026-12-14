"""context: the exception and its registers."""

from .infcmd import UNVALIDATED


def _print_regs(target, fr):
    names = target.arch.gpr_names
    for i in range(0, len(names), 4):
        print("  " + "  ".join("%-4s=%08x" % (names[i + j], fr.gprs[i + j])
              for j in range(4) if i + j < len(names)))

    def g(k):
        return fr.cp0.get(k, 0)
    print("  Status=%08x  Cause=%08x  EPC=%08x  ErrorEPC=%08x  BadVAddr=%08x"
          % (g("Status"), g("Cause"), g("EPC"), g("ErrorEPC"), g("BadVAddr")))
    print("  Count=%08x   BadInstr=%08x  BadInstrX=%08x"
          % (g("Count"), g("BadInstr"), g("BadInstrX")))


def cmd_context(target, args):
    if args:
        raise ValueError("context takes no arguments")
    fr, ok = target.need_model().fault_frame()
    if fr is None:
        raise ValueError("context: no EMM register backup in this dump")
    exc = target.arch.exccode(fr.cp0.get("Cause", 0))
    print("EXCEPTION  ExcCode=%d (%s)" % (exc, target.arch.exc_name(exc)))
    _print_regs(target, fr)
    if not ok:
        print(UNVALIDATED)


COMMANDS = [
    ("context", cmd_context, "context", 0),
]
