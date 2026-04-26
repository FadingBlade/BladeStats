#!/usr/bin/env python3
"""
BladeStats — terminal system monitor. CPU, RAM, disk, network at a glance.

  stats             show full system overview (default)
  stats cpu         CPU usage + per-core breakdown
  stats ram         RAM and swap usage
  stats disk        disk usage for all mounted drives
  stats net         network I/O stats
  stats all         everything at once
  stats watch       live refresh (updates every 2s, Ctrl-C to stop)
  stats watch <n>   live refresh every n seconds
  stats update      update to latest version
  stats uninstall   remove BladeStats
  stats help        show all commands
"""

import sys, os, shutil, time, urllib.request
from pathlib import Path

VERSION   = "1.0.0"
RAW       = "https://raw.githubusercontent.com/FadingBlade/BladeStats/main/BladeStats.py"
INSTALL   = Path.home() / ".BladeStats"

# ── Colors ────────────────────────────────────────────────────────────────────

class C:
    RST  = "\033[0m";  BOLD = "\033[1m";  DIM  = "\033[2m"
    BRED = "\033[91m"; BGRN = "\033[92m"; BYEL = "\033[93m"
    BBLU = "\033[94m"; BMAG = "\033[95m"; BCYN = "\033[96m"; BWHT = "\033[97m"

if sys.platform == "win32":
    try:
        import ctypes
        ctypes.windll.kernel32.SetConsoleMode(
            ctypes.windll.kernel32.GetStdHandle(-11), 7)
    except Exception:
        for attr in [a for a in vars(C) if not a.startswith("_")]:
            setattr(C, attr, "")

# ── Helpers ───────────────────────────────────────────────────────────────────

def cols() -> int:
    return shutil.get_terminal_size((80, 24)).columns

def ruler(char="─"):
    return C.DIM + char * min(cols(), 72) + C.RST

def die(msg: str):
    print(f"\n  {C.BRED}✖ {msg}{C.RST}\n"); sys.exit(1)

def _find_self():
    script = os.path.abspath(__file__)
    return script, os.path.dirname(script)

def human(n: float, suffix="B") -> str:
    for unit in ("", "K", "M", "G", "T"):
        if abs(n) < 1024:
            return f"{n:.1f} {unit}{suffix}"
        n /= 1024
    return f"{n:.1f} P{suffix}"

def bar(pct: float, width: int = 30) -> str:
    pct   = max(0.0, min(100.0, pct))
    fill  = int(width * pct / 100)
    empty = width - fill
    if pct >= 85:   color = C.BRED
    elif pct >= 60: color = C.BYEL
    else:           color = C.BGRN
    return f"{color}{'█' * fill}{C.DIM}{'░' * empty}{C.RST}"

def pct_color(pct: float) -> str:
    if pct >= 85:   return C.BRED
    elif pct >= 60: return C.BYEL
    else:           return C.BGRN

def require_psutil():
    try:
        import psutil
        return psutil
    except ImportError:
        print(f"\n  {C.BYEL}psutil not found — installing...{C.RST}\n")
        import subprocess
        subprocess.check_call([sys.executable, "-m", "pip", "install",
                               "psutil", "--quiet", "--break-system-packages"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        import psutil
        return psutil

# ── Sections ──────────────────────────────────────────────────────────────────

def section_cpu(ps):
    overall = ps.cpu_percent(interval=0.3)
    freq    = ps.cpu_freq()
    count_l = ps.cpu_count(logical=True)
    count_p = ps.cpu_count(logical=False)
    cores   = ps.cpu_percent(interval=0, percpu=True)

    print(f"\n  {C.BOLD}{C.BCYN}CPU{C.RST}  {C.DIM}{count_p} cores  {count_l} threads"
          + (f"  {freq.current:.0f} MHz" if freq else "") + C.RST)
    print(f"  {ruler()}")

    oc = pct_color(overall)
    print(f"  {'Overall':<14} {bar(overall)}  {oc}{overall:>5.1f}%{C.RST}")

    # Per-core — two columns if wide enough
    two_col = cols() >= 90
    pairs   = list(enumerate(cores, 1))
    if two_col:
        half = (len(pairs) + 1) // 2
        left, right = pairs[:half], pairs[half:]
        for i in range(half):
            lc, lp = left[i]
            cc = pct_color(lp)
            line = f"  {f'Core {lc}':<14} {bar(lp, 20)}  {cc}{lp:>5.1f}%{C.RST}"
            if i < len(right):
                rc, rp = right[i]
                rc2 = pct_color(rp)
                line += f"    {f'Core {rc}':<14} {bar(rp, 20)}  {rc2}{rp:>5.1f}%{C.RST}"
            print(line)
    else:
        for idx, pct in pairs:
            cc = pct_color(pct)
            print(f"  {f'Core {idx}':<14} {bar(pct, 20)}  {cc}{pct:>5.1f}%{C.RST}")
    print()

def section_ram(ps):
    vm   = ps.virtual_memory()
    swap = ps.swap_memory()

    print(f"  {C.BOLD}{C.BCYN}RAM{C.RST}  {C.DIM}{human(vm.total)}{C.RST}")
    print(f"  {ruler()}")

    rc = pct_color(vm.percent)
    print(f"  {'Used':<14} {bar(vm.percent)}  {rc}{vm.percent:>5.1f}%{C.RST}"
          f"  {C.DIM}{human(vm.used)} / {human(vm.total)}{C.RST}")
    print(f"  {'Available':<14} {C.DIM}{human(vm.available)}{C.RST}")

    if swap.total > 0:
        sc = pct_color(swap.percent)
        print(f"  {'Swap':<14} {bar(swap.percent)}  {sc}{swap.percent:>5.1f}%{C.RST}"
              f"  {C.DIM}{human(swap.used)} / {human(swap.total)}{C.RST}")
    else:
        print(f"  {'Swap':<14} {C.DIM}not configured{C.RST}")
    print()

def section_disk(ps):
    print(f"  {C.BOLD}{C.BCYN}Disk{C.RST}")
    print(f"  {ruler()}")

    try:
        parts = ps.disk_partitions(all=False)
    except Exception:
        parts = ps.disk_partitions()

    shown = set()
    for p in parts:
        if p.mountpoint in shown:
            continue
        shown.add(p.mountpoint)
        try:
            usage = ps.disk_usage(p.mountpoint)
        except PermissionError:
            continue
        dc = pct_color(usage.percent)
        mount = p.mountpoint if len(p.mountpoint) <= 20 else "…" + p.mountpoint[-19:]
        print(f"  {mount:<22} {bar(usage.percent)}  "
              f"{dc}{usage.percent:>5.1f}%{C.RST}  "
              f"{C.DIM}{human(usage.used)} / {human(usage.total)}{C.RST}")
    print()

def section_net(ps):
    # Take two snapshots 0.5s apart for rate
    net1 = ps.net_io_counters()
    time.sleep(0.5)
    net2 = ps.net_io_counters()

    sent_rate = (net2.bytes_sent - net1.bytes_sent) * 2
    recv_rate = (net2.bytes_recv - net1.bytes_recv) * 2

    print(f"  {C.BOLD}{C.BCYN}Network{C.RST}")
    print(f"  {ruler()}")
    print(f"  {'↑ Sent':<14} {C.BGRN}{human(sent_rate, 'B/s'):>12}{C.RST}  "
          f"{C.DIM}total {human(net2.bytes_sent)}{C.RST}")
    print(f"  {'↓ Recv':<14} {C.BCYN}{human(recv_rate, 'B/s'):>12}{C.RST}  "
          f"{C.DIM}total {human(net2.bytes_recv)}{C.RST}")
    print(f"  {C.DIM}Packets sent {net2.packets_sent:,}  recv {net2.packets_recv:,}{C.RST}")
    print()

# ── Commands ──────────────────────────────────────────────────────────────────

def cmd_cpu(args):
    ps = require_psutil()
    section_cpu(ps)

def cmd_ram(args):
    ps = require_psutil()
    section_ram(ps)

def cmd_disk(args):
    ps = require_psutil()
    section_disk(ps)

def cmd_net(args):
    ps = require_psutil()
    section_net(ps)

def cmd_all(args):
    ps = require_psutil()
    print()
    print(f"  {C.BOLD}{C.BCYN}BladeStats{C.RST} {C.DIM}v{VERSION}{C.RST}")
    print(f"  {ruler('═')}")
    section_cpu(ps)
    section_ram(ps)
    section_disk(ps)
    section_net(ps)

def cmd_default(args):
    """Quick overview — one bar each."""
    ps  = require_psutil()
    cpu = ps.cpu_percent(interval=0.3)
    vm  = ps.virtual_memory()
    try:
        disk = ps.disk_usage("/")
    except Exception:
        parts = ps.disk_partitions(all=False)
        disk  = ps.disk_usage(parts[0].mountpoint) if parts else None

    print()
    print(f"  {C.BOLD}{C.BCYN}BladeStats{C.RST} {C.DIM}v{VERSION}{C.RST}")
    print(f"  {ruler()}")

    cc = pct_color(cpu)
    print(f"  {'CPU':<10} {bar(cpu)}  {cc}{cpu:>5.1f}%{C.RST}")

    rc = pct_color(vm.percent)
    print(f"  {'RAM':<10} {bar(vm.percent)}  {rc}{vm.percent:>5.1f}%{C.RST}"
          f"  {C.DIM}{human(vm.used)} / {human(vm.total)}{C.RST}")

    if disk:
        dc = pct_color(disk.percent)
        print(f"  {'Disk':<10} {bar(disk.percent)}  {dc}{disk.percent:>5.1f}%{C.RST}"
              f"  {C.DIM}{human(disk.used)} / {human(disk.total)}{C.RST}")

    print()
    print(f"  {C.DIM}run  stats all  for full breakdown  |  stats watch  for live view{C.RST}\n")

def cmd_watch(args):
    ps       = require_psutil()
    interval = 2
    if args:
        try: interval = float(args[0])
        except ValueError: pass

    try:
        while True:
            # Clear screen cross-platform
            os.system("cls" if sys.platform == "win32" else "clear")
            from datetime import datetime
            now = datetime.now().strftime("%H:%M:%S")
            print()
            print(f"  {C.BOLD}{C.BCYN}BladeStats{C.RST} {C.DIM}v{VERSION}  —  {now}  —  refreshing every {interval}s  (Ctrl-C to stop){C.RST}")
            print(f"  {ruler('═')}")
            section_cpu(ps)
            section_ram(ps)
            section_disk(ps)
            section_net(ps)
            time.sleep(interval)
    except KeyboardInterrupt:
        print(f"\n  {C.DIM}Stopped.{C.RST}\n")

def cmd_update(args):
    script, _ = _find_self()
    print(f"\n  {C.DIM}Checking for updates...{C.RST}", flush=True)
    try:
        with urllib.request.urlopen(RAW, timeout=8) as r:
            new_src = r.read()
        new_ver = VERSION
        for line in new_src.decode().splitlines():
            if line.strip().startswith("VERSION"):
                try: new_ver = line.split('"')[1]
                except IndexError: pass
                break
        if new_ver == VERSION:
            print(f"  {C.BGRN}✔ Already up to date{C.RST}  (v{VERSION})\n"); return
        with open(script, "wb") as f:
            f.write(new_src)
        print(f"  {C.BGRN}✔ Updated{C.RST}  v{VERSION} → v{new_ver}\n")
    except Exception as e:
        print(f"  {C.BRED}✖ Update failed:{C.RST} {e}\n")

def cmd_uninstall(args):
    script, folder = _find_self()
    print(f"\n  {C.BYEL}This will remove BladeStats from your machine.{C.RST}")
    try:
        ans = input("  Are you sure? [y/N] ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print(f"\n  {C.DIM}Cancelled.{C.RST}\n"); return
    if ans != "y":
        print(f"  {C.DIM}Cancelled.{C.RST}\n"); return
    removed = []
    try: os.remove(script); removed.append(script)
    except Exception as e: print(f"  {C.DIM}Could not remove {script}: {e}{C.RST}")
    for wrapper in [os.path.join(folder, "stats"), os.path.join(folder, "stats.cmd")]:
        if os.path.exists(wrapper):
            try: os.remove(wrapper); removed.append(wrapper)
            except Exception as e: print(f"  {C.DIM}Could not remove {wrapper}: {e}{C.RST}")
    if removed:
        print(f"\n  {C.BGRN}✔ Removed:{C.RST}")
        for f in removed: print(f"    {C.DIM}{f}{C.RST}")
    print(f"\n  {C.DIM}BladeStats uninstalled. Goodbye.{C.RST}\n")

def cmd_help(args):
    print(f"""
  {C.BOLD}{C.BCYN}BladeStats{C.RST} {C.DIM}v{VERSION}{C.RST}  — terminal system monitor

  {C.BOLD}Commands:{C.RST}
    {C.BCYN}stats{C.RST}                quick overview (CPU, RAM, Disk)
    {C.BCYN}stats cpu{C.RST}            CPU usage + per-core breakdown
    {C.BCYN}stats ram{C.RST}            RAM and swap usage
    {C.BCYN}stats disk{C.RST}           disk usage for all drives
    {C.BCYN}stats net{C.RST}            network I/O rates
    {C.BCYN}stats all{C.RST}            everything at once
    {C.BCYN}stats watch{C.RST}          live refresh every 2s
    {C.BCYN}stats watch <n>{C.RST}      live refresh every n seconds
    {C.BCYN}stats update{C.RST}         update to latest version
    {C.BCYN}stats uninstall{C.RST}      remove BladeStats
    {C.BCYN}stats help{C.RST}           show this help

  {C.BOLD}Bar colors:{C.RST}
    {C.BGRN}GREEN{C.RST}  < 60%    {C.BYEL}YELLOW{C.RST}  60–85%    {C.BRED}RED{C.RST}  > 85%
""")

# ── Main ──────────────────────────────────────────────────────────────────────

DISPATCH = {
    "cpu":       cmd_cpu,
    "ram":       cmd_ram,
    "disk":      cmd_disk,
    "net":       cmd_net,
    "all":       cmd_all,
    "watch":     cmd_watch,
    "update":    cmd_update,
    "uninstall": cmd_uninstall,
    "help":      cmd_help,
}

def main():
    args = sys.argv[1:]
    if not args:
        cmd_default([]); return
    cmd  = args[0].lower()
    rest = args[1:]
    if cmd in DISPATCH:
        DISPATCH[cmd](rest)
    else:
        die(f"Unknown command: '{cmd}' — try stats help")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n{C.DIM}Bye.{C.RST}")
