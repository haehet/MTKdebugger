"""Program settings: built-in defaults overlaid by mtk-debugger.conf."""

import configparser
import os

DEFAULTS = {
    "general": {
        "profile": "",
    },
    "attach": {
        "adb": "adb",
        "serial": "",
        "watch_dir": "/data/debuglogger/mdlog1",
        "interval": "3",
        "settle": "3",
        "timeout": "120",
        "out_dir": "dumps",
        "keep": "true",
        "bin_glob": "*.bin",
        "ready_regex": r"^MDLog1_\d+_\d+_\d+_",
        "min_size": "4096",
        "load": "largest",
        "on_load": "",
        "once": "false",
    },
}


def load(path=None):
    cp = configparser.ConfigParser(inline_comment_prefixes=("#", ";"),
                                   interpolation=None)
    for sec, kv in DEFAULTS.items():
        cp[sec] = dict(kv)
    if path and os.path.isfile(path):
        try:
            cp.read(path)
        except Exception:
            pass
    return cp


def default_path(tool_dir):
    return os.path.join(tool_dir, "mtk-debugger.conf")
