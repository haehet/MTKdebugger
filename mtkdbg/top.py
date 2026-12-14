"""Interactive shell."""

import cmd as cmdlib
import subprocess

from . import cli


class MtkShell(cmdlib.Cmd):
    prompt = "mtk> "

    def __init__(self, target, path, quiet=False):
        cmdlib.Cmd.__init__(self)
        self.target = target
        self.intro = "" if quiet else (
            "mtk-debugger -- %s (%d chunks, %d bytes; profile %s)\n"
            "Type a command (e.g. 'context'), 'help', or 'q'."
            % (path, len(target.image.chunks), len(target.image.data),
               target.model.p.name if target.model else "none"))

    def default(self, line):
        name, args = cli.split_cmdline(line.split())
        if name:
            cli.run_command(self.target, name, args, interactive=True)

    def completenames(self, text, *ignored):
        names = list(cli.COMMANDS) + ["help", "quit", "exit", "q", "shell"]
        return sorted(n for n in names if n.startswith(text))

    def do_help(self, arg):
        arg = arg.strip()
        if arg in cli.USAGE:
            print("usage: " + cli.USAGE[arg][0])
        else:
            print("commands: " + ", ".join(sorted(cli.COMMANDS)))
            print("  help <command>            usage for one command")
            print("  !<cmd>                    run a shell command (e.g. !ls)")
            print("  q | quit | exit | Ctrl-D  leave")

    def do_quit(self, arg):
        return True
    do_exit = do_quit
    do_q = do_quit

    def do_shell(self, arg):
        if not arg.strip():
            print("usage: !<shell command>   e.g.  !ls")
            return
        try:
            subprocess.run(arg, shell=True)
        except Exception as e:
            print("shell error: %s" % e)

    def do_EOF(self, arg):
        print()
        return True

    def emptyline(self):
        return

    def cmdloop(self, intro=None):
        first = self.intro if intro is None else intro
        while True:
            try:
                return cmdlib.Cmd.cmdloop(self, first)
            except KeyboardInterrupt:
                print("^C")
                first = ""
