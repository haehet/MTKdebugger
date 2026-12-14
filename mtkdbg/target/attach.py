"""Attach mode: watch a device over adb and open each new crash dump."""

import argparse
import fnmatch
import os
import re
import shutil
import subprocess
import sys
import time

from .. import config


def _base(conf):
    b = [conf.get("attach", "adb")]
    s = conf.get("attach", "serial").strip()
    if s:
        b += ["-s", s]
    return b


def _adb(conf, *args):
    try:
        return subprocess.run(_base(conf) + list(args),
                              capture_output=True, text=True)
    except FileNotFoundError:
        return None


def _ls(conf, path):
    """List entry names in a device directory, or (None, err)."""
    r = _adb(conf, "shell", "ls", "-1", path)
    if r is None:
        return None, "adb not found"
    if r.returncode != 0:
        return None, (r.stderr or r.stdout).strip()
    return [x.strip() for x in r.stdout.splitlines() if x.strip()], None


_DATE = re.compile(r"\d{4}-\d{2}-\d{2}$")


def _ls_sizes(conf, folder):
    """Return {filename: size} for a device folder, or (None, err)."""
    r = _adb(conf, "shell", "ls", "-l", folder)
    if r is None:
        return None, "adb not found"
    if r.returncode != 0:
        return None, (r.stderr or r.stdout).strip()
    sizes = {}
    for line in r.stdout.splitlines():
        parts = line.split()
        di = next((i for i, p in enumerate(parts) if _DATE.match(p)), None)
        if di is None or di < 1 or di + 2 >= len(parts):
            continue
        try:
            sizes[" ".join(parts[di + 2:])] = int(parts[di - 1])
        except ValueError:
            continue
    return sizes, None


def _pull(conf, remote_folder, names, out_dir):
    local = os.path.join(out_dir, os.path.basename(remote_folder.rstrip("/")))
    os.makedirs(local, exist_ok=True)
    pulled = []
    for b in names:
        dst = os.path.join(local, b)
        r = _adb(conf, "pull", remote_folder.rstrip("/") + "/" + b, dst)
        if r and r.returncode == 0 and os.path.isfile(dst):
            pulled.append(dst)
            print("[attach] pulled %s (%d bytes)" % (b, os.path.getsize(dst)),
                  file=sys.stderr)
        else:
            print("[attach] pull failed: %s" % b, file=sys.stderr)
    return pulled


def run(argv, conf, profiles, loader):
    """loader(local_bin_path) -> opens the dump in the debugger (blocking)."""
    ap = argparse.ArgumentParser(prog="mtk-debugger attach",
                                 description="Watch a device via adb and load new dumps.")
    ap.add_argument("--config")
    ap.add_argument("--adb")
    ap.add_argument("--serial")
    ap.add_argument("--watch-dir")
    ap.add_argument("--out-dir")
    ap.add_argument("--interval", type=float)
    ap.add_argument("--profile")
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--keep", dest="keep", action="store_true", default=None,
                    help="keep pulled dumps")
    ap.add_argument("--no-keep", dest="keep", action="store_false",
                    help="auto-delete each dump after its session")
    a = ap.parse_args(argv)
    if a.config:
        conf = config.load(a.config)
    for opt, sec, key in (("adb", "attach", "adb"), ("serial", "attach", "serial"),
                          ("watch_dir", "attach", "watch_dir"),
                          ("out_dir", "attach", "out_dir"),
                          ("profile", "general", "profile")):
        v = getattr(a, opt)
        if v is not None:
            conf.set(sec, key, str(v))
    if a.interval is not None:
        conf.set("attach", "interval", str(a.interval))

    watch = conf.get("attach", "watch_dir")
    out_dir = conf.get("attach", "out_dir")
    glob = conf.get("attach", "bin_glob")
    load_which = conf.get("attach", "load")
    interval = conf.getfloat("attach", "interval")
    settle = conf.getfloat("attach", "settle")
    timeout = conf.getfloat("attach", "timeout")
    min_size = conf.getint("attach", "min_size")
    ready = re.compile(conf.get("attach", "ready_regex"))
    once = a.once or conf.getboolean("attach", "once")
    keep = a.keep if a.keep is not None else conf.getboolean("attach", "keep")

    st = _adb(conf, "get-state")
    if st is None:
        print("error: adb not found (set [attach] adb, or --adb <path>)", file=sys.stderr)
        return 2
    if st.returncode != 0:
        print("error: no device (%s); try 'adb devices'"
              % (st.stderr.strip() or st.stdout.strip()), file=sys.stderr)
        return 2
    base, err = _ls(conf, watch)
    if base is None:
        print("error: cannot list %s: %s" % (watch, err), file=sys.stderr)
        return 2

    seen = set(base)
    pending = {}
    print("[attach] watching %s (%d existing entries). Waiting for a crash; "
          "Ctrl-C to stop." % (watch, len(seen)), file=sys.stderr)
    try:
        while True:
            time.sleep(interval)
            cur, err = _ls(conf, watch)
            if cur is None:
                print("[attach] list failed: %s" % err, file=sys.stderr)
                continue
            for n in cur:
                if n in seen:
                    continue
                seen.add(n)
                if ready.search(n):
                    pending[n] = {"t0": time.time(), "sizes": {}}
                    print("[attach] crash folder: %s" % n, file=sys.stderr)
                else:
                    print("[attach] new folder %s (not finalized yet; waiting for "
                          "the renamed crash folder)" % n, file=sys.stderr)
            for folder in list(pending):
                info = pending[folder]
                if time.time() - info["t0"] < settle:
                    continue
                remote = watch.rstrip("/") + "/" + folder
                sizes, serr = _ls_sizes(conf, remote)
                if sizes is None:
                    low = (serr or "").lower()
                    if "no such" in low or "not found" in low:
                        del pending[folder]
                        continue
                else:
                    cand = {n: s for n, s in sizes.items()
                            if fnmatch.fnmatch(n, glob) and s >= min_size}
                    stable = [n for n in cand if info["sizes"].get(n) == cand[n]]
                    info["sizes"] = cand
                    if stable:
                        stable.sort(key=lambda n: cand[n],
                                    reverse=(load_which == "largest"))
                        pulled = _pull(conf, remote, stable, out_dir)
                        del pending[folder]
                        if pulled:
                            print("[attach] loading %s" % pulled[0], file=sys.stderr)
                            loader(pulled[0])
                            if not keep:
                                d = os.path.dirname(pulled[0])
                                try:
                                    shutil.rmtree(d)
                                    print("[attach] deleted %s (keep=false)" % d, file=sys.stderr)
                                except OSError as e:
                                    print("[attach] could not delete %s: %s" % (d, e), file=sys.stderr)
                            if once:
                                return 0
                            print("[attach] resuming watch...", file=sys.stderr)
                        continue
                if time.time() - info["t0"] > timeout:
                    print("[attach] %s: no stable bin after %.0fs, giving up"
                          % (folder, timeout), file=sys.stderr)
                    del pending[folder]
    except KeyboardInterrupt:
        print("\n[attach] stopped.", file=sys.stderr)
        return 0
