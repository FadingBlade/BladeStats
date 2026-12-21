# BladeStats

<div align="center">

**FADING BLADE · SOFTWARE**

[Organization](https://github.com/FadingBlade) · [Repository](https://github.com/FadingBlade/BladeStats) · [Report an issue](https://github.com/FadingBlade/BladeStats/issues)

</div>

---

<div align="center">

**FADING BLADE · SOFTWARE**

[Organization](https://github.com/FadingBlade) · [Repository](https://github.com/FadingBlade/BladeStats) · [Report an issue](https://github.com/FadingBlade/BladeStats/issues)

</div>

---

Local terminal system monitor.
## Install
**Linux / macOS:**
```sh
curl -fsSL https://raw.githubusercontent.com/FadingBlade/BladeStats/main/install.sh | sh
```
**Windows PowerShell:**
```powershell
irm https://raw.githubusercontent.com/FadingBlade/BladeStats/main/install.ps1 | iex
```
The installer detects your OS and installs Python and psutil if needed and adds the `stats` command to your PATH.

---

## Commands
```
stats                  quick overview (CPU, RAM, disk)
stats cpu              CPU usage + per-core breakdown
stats ram              RAM and swap usage
stats disk             disk usage for all mounted drives
stats net              network I/O rates
stats all              everything at once
stats watch            live refresh every 2s (Ctrl-C to stop)
stats watch <n>        live refresh every n seconds
stats update           update to latest version
stats uninstall        remove BladeStats
stats help             show all commands
stats                  show all commands
```

---

## Requirements
- Python 3.7+ (installer handles this)
- psutil (installer handles this)
- Works fully offline — no internet needed after install

---

## Uninstall
**Linux / macOS:** `rm ~/.local/bin/stats ~/.local/bin/BladeStats.py`

**Windows:** Delete `%USERPROFILE%\.BladeStats` and remove it from PATH in System Settings.

(Or just run `stats uninstall`)


---

<div align="center">

**A Fading Blade project**

[GitHub Organization](https://github.com/FadingBlade) · [All repositories](https://github.com/orgs/FadingBlade/repositories)

</div>


---

<div align="center">

**A Fading Blade project**

[GitHub Organization](https://github.com/FadingBlade) · [All repositories](https://github.com/orgs/FadingBlade/repositories)

</div>
