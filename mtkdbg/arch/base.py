"""Architecture base class."""


class Arch(object):
    name = "?"
    gpr_names = []
    gpr_count = 32
    exccode_names = {}
    user_regs = {}

    def exccode(self, cause):
        raise NotImplementedError

    def exc_name(self, code):
        return self.exccode_names.get(code, "?")
