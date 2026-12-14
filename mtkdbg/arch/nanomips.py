"""nanoMIPS registers and exception codes."""

from .base import Arch


class NanoMips(Arch):
    name = "nanomips"
    # nanoMIPS ABI names (8 argument registers a0-a7), matching Ghidra's disassembly
    gpr_names = ["zero", "at", "t4", "t5", "a0", "a1", "a2", "a3",
                 "a4", "a5", "a6", "a7", "t0", "t1", "t2", "t3",
                 "s0", "s1", "s2", "s3", "s4", "s5", "s6", "s7",
                 "t8", "t9", "k0", "k1", "gp", "sp", "fp", "ra"]
    exccode_names = {0: "Int", 1: "Mod", 2: "TLBL", 3: "TLBS", 4: "AdEL",
                     5: "AdES", 6: "IBE", 7: "DBE", 8: "Sys", 9: "Bp", 10: "RI",
                     11: "CpU", 12: "Ov", 13: "Tr", 15: "FPE", 18: "C2E",
                     19: "TLBRI", 20: "TLBXI", 21: "MSADis", 23: "WATCH",
                     24: "MCheck", 25: "Thread", 26: "DSPDis",
                     29: "MPU", 30: "CacheErr"}  # 29 = MPUL/MPUS (I7200 MPU miss)
    user_regs = {"pc": "EPC", "epc": "EPC", "cause": "Cause", "badvaddr": "BadVAddr",
                 "status": "Status", "errorepc": "ErrorEPC", "badinstr": "BadInstr"}

    def exccode(self, cause):
        return (cause >> 2) & 0x1f
