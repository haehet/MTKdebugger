"""Startup: arguments, opening a dump, batch or interactive mode, attach."""

import argparse
import os
import sys

from . import cli, config, osabi
from .target.corelow import core_open
from .top import MtkShell


def _tool_dir():
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _profiles_dir():
    return os.path.join(_tool_dir(), "profiles")


def open_and_run(path, profiles, conf, wanted=None, command=None, pre=None, quiet=False):
    try:
        target, prof, reason = core_open(
            path, profiles, wanted or (conf.get("general", "profile").strip() or None))
    except (ValueError, OSError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    if not quiet:
        print(("profile: %s (%s)" % (prof.name, reason)) if prof
              else ("profile: none (%s) -- memory commands only" % reason), file=sys.stderr)
    if command:
        return cli.run_batch(target, command)
    if pre:
        cli.run_batch(target, pre)
    MtkShell(target, path, quiet=quiet).cmdloop()
    return 0


def main(argv):
    conf = config.load(config.default_path(_tool_dir()))
    profiles = osabi.load_profiles(_profiles_dir())

    if argv and argv[0] == "attach":
        from .target import attach

        def loader(binpath):
            on = conf.get("attach", "on_load").strip()
            open_and_run(binpath, profiles, conf, pre=(on.split() if on else None))
        return attach.run(argv[1:], conf, profiles, loader)

    ap = argparse.ArgumentParser(
        prog="mtk-debugger",
        description="Profile-driven post-mortem debugger for MediaTek MD crash dumps.")
    ap.add_argument("dump", nargs="?", help="a .muxz/.bin container or a decoded EDBGINFO dump")
    ap.add_argument("command", nargs=argparse.REMAINDER,
                    help="one command to run and exit; omit for an interactive shell")
    ap.add_argument("--profile", help="force a firmware profile by name")
    ap.add_argument("-q", "--quiet", action="store_true",
                    help="suppress the profile line and startup banner")
    ap.add_argument("--list-profiles", action="store_true")
    a = ap.parse_args(argv)

    if a.list_profiles:
        if not profiles:
            print("(no profiles in %s)" % _profiles_dir())
        for p in profiles:
            print("%-24s %s" % (p.name, p.description))
        return 0
    if not a.dump:
        ap.print_help()
        print("\nmodes:\n"
              "  <dump> [command]    load a dump (interactive, or one-shot command)\n"
              "  attach [options]    watch a device via adb and load new dumps",
              file=sys.stderr)
        return 0
    return open_and_run(a.dump, profiles, conf, wanted=a.profile,
                        command=(a.command or None), quiet=a.quiet)
