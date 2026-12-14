"""Command registry and dispatch."""

import sys

from . import cli_dump, findcmd, infcmd, info, printcmd, stack

COMMANDS = {}
USAGE = {}


def _register(*modules):
    for mod in modules:
        for name, fn, usage, min_args in mod.COMMANDS:
            COMMANDS[name] = fn
            USAGE[name] = (usage, min_args)


_register(info, printcmd, cli_dump, findcmd, infcmd, stack)


def split_cmdline(parts):
    """Normalise an attached size/format spec so 'x/4xw' and 'find/b' work."""
    if not parts:
        return None, []
    head = parts[0]
    for cmd in ("x", "find"):
        if head == cmd:
            return cmd, parts[1:]
        if head.startswith(cmd + "/"):
            return cmd, [head[len(cmd):]] + parts[1:]
    return head, parts[1:]


def run_command(target, name, args, interactive=False):
    out = sys.stdout if interactive else sys.stderr
    if name not in COMMANDS:
        print("unknown command %r; one of: %s"
              % (name, ", ".join(sorted(COMMANDS))), file=out)
        return 2
    usage, min_args = USAGE[name]
    if len(args) < min_args:
        print("usage: %s" % usage, file=out)
        return 2
    try:
        COMMANDS[name](target, args)
    except (ValueError, OSError, IndexError) as e:
        print("error: %s" % e, file=out)
        return 2
    return 0


def run_batch(target, tokens):
    name, args = split_cmdline(tokens)
    return run_command(target, name, args)
