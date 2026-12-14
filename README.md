<p align="center">
  <img src="cover.png" alt="MTKdebugger" width="480">
</p>

Crash dump debugger for MediaTek modem. Opens crash dumps that emdlogger
writes on a modem exception, recovers memory and fault registers using a
per-firmware profile, and provides a GDB-style interactive shell.

For a detailed analysis of the dump format and register recovery internals, see
the [writeup](https://haehet.github.io/posts/mtkdebugger-reverse-engineering-mediatek-baseband-crash-dumps/).

> [!NOTE]
> This tool was built for personal research and only tested on the
> MT6855 chipset. It may not work as-is on other chipsets or firmware builds.
> If you want to use it elsewhere, expect to adapt the profiles and possibly
> the parser to match your target.

## Usage

```
python3 mtk-debugger.py <dump>                  # interactive shell
python3 mtk-debugger.py <dump> context          # one-shot command
python3 mtk-debugger.py <dump> x/8xw '$sp'     # quote $reg for the OS shell
python3 mtk-debugger.py -q <dump>               # suppress profile + banner
python3 mtk-debugger.py --profile <name> <dump> # force a profile
python3 mtk-debugger.py --list-profiles
python3 mtk-debugger.py attach [options]        # watch a device (see below)
```

`<dump>` is a MUXZ container (`.muxz`, or the `.bin` files of an EE session
folder) or an already-decoded EDBGINFO image. `-q` must precede the dump path.

## Commands

| Command | Description |
|---|---|
| `context` | exception code and fault registers |
| `regs` | full fault register set |
| `info` | image, container and profile summary |
| `regions` | memory chunks in the dump |
| `x/[count][fmt][size] <addr>` | examine memory (`x d u c s`, size `b h w g`) |
| `tele [addr] [count]` | pointer-chain telescope; default from fault `$sp` |
| `find [/size] <value\|text>` | search the whole dump |
| `dump <file> <start> <end>` | write a memory range to a file |
| `map <out.json>` | export chunk map as JSON |

Addresses: hex (`0x29042820`), register (`$sp`, `$epc`, `$ra`), or register
with offset (`$sp+0x10`, `$fp-8`).

`regs`, `context`, `$reg` operands and `tele` without an address require a
firmware profile. Without one the dump still opens and every other command works.

## Attach mode

```
python3 mtk-debugger.py attach [--watch-dir DIR] [--out-dir DIR]
                               [--adb PATH] [--serial SN] [--once]
```

Polls a device directory over `adb`, waits for emdlogger to finish writing a
crash dump, pulls it locally, and opens it in the shell. Quit the shell to
resume watching.

Configuration lives in `mtk-debugger.conf` (INI); CLI flags override it.

| Key | Default | Description |
|---|---|---|
| `watch_dir` | `/data/debuglogger/mdlog1` | device folder to watch |
| `interval` | `3` | poll period (seconds) |
| `out_dir` | `dumps` | local folder for pulled dumps |
| `keep` | `true` | keep pulled dumps after session |
| `load` | `largest` | which file to open: `largest` or `first` |
| `on_load` | *(empty)* | command to auto-run, e.g. `context` |
| `once` | `false` | exit after first dump |

## Profiles

A profile (`profiles/*.json`) tells the debugger where to find the EMM register
backup in a specific firmware build.

```json
{
  "name": "moly-nr15-mt6855",
  "arch": "nanomips",
  "detect": {"modem_version": "^MOLY\\.NR15\\.", "chip": "MT6855"},
  "emm_backup": {"buf_ptr": "0x28b6058c"}
}
```

| Field | Required | Description |
|---|---|---|
| `name` | yes | unique identifier for this profile |
| `arch` | no | ISA from `arch/`; default `nanomips` |
| `detect.modem_version` | no | regex matched against the MUXZ header's modem version string |
| `detect.chip` | no | exact chip name from the MUXZ header |
| `emm_backup.buf_ptr` | yes | address of the global holding the EMM buffer pointer |
| `emm_backup.gpr_off` | no | offset of the 32-GPR block in the EMM buffer; default `0x738` |
| `emm_backup.cp0` | no | CP0 register offsets; defaults in `osabi/moly.py` |

Auto-detection matches `detect` against the MUXZ header and validates the EMM
backup. `--profile` forces a profile without validation.

### Adding a profile for a new build

At minimum you need `buf_ptr` — the address of the global that holds the EMM
backup buffer pointer (`EMM_GetBufInfo` argument 0). If the buffer layout
changed, `gpr_off` and `cp0` may also need updating. These offsets differ per
build and must be reverse-engineered from the modem image; refer to the writeup
linked at the top for the approach.
