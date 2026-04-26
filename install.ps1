# BladeStats Windows Installer (PowerShell)
# Run with: irm https://raw.githubusercontent.com/FadingBlade/BladeStats/main/install.ps1 | iex

$ErrorActionPreference = "Stop"
$REPO = "https://raw.githubusercontent.com/FadingBlade/BladeStats/main"

function Write-Step { Write-Host "  $args" -ForegroundColor Cyan }
function Write-Ok   { Write-Host "  [OK] $args" -ForegroundColor Green }
function Write-Warn { Write-Host "  [!]  $args" -ForegroundColor Yellow }
function Write-Fail { Write-Host "  [X]  $args" -ForegroundColor Red; exit 1 }

Write-Host ""
Write-Host "  BladeStats installer" -ForegroundColor Cyan -NoNewline
Write-Host " - terminal system monitor" -ForegroundColor DarkGray
Write-Host ""

# ── Find Python ───────────────────────────────────────────────────────────────

function Find-Python {
    $machinePath = [Environment]::GetEnvironmentVariable("PATH", "Machine")
    $userPath    = [Environment]::GetEnvironmentVariable("PATH", "User")
    $env:PATH    = "$machinePath;$userPath"

    foreach ($cmd in @("python", "python3", "py")) {
        try {
            $ok = & $cmd -c "import sys; print(int(sys.version_info>=(3,7)))" 2>$null
            if ($ok -eq "1") { return $cmd }
        } catch {}
    }
    return $null
}

$PYTHON = Find-Python

if (-not $PYTHON) {
    Write-Warn "Python 3.7+ not found."
    $ans = Read-Host "  Install Python now? [Y/n]"
    if ($ans -eq "" -or $ans -match "^[Yy]") {
        Write-Step "Downloading Python 3.12 installer..."
        $pyUrl = "https://www.python.org/ftp/python/3.12.0/python-3.12.0-amd64.exe"
        $tmp   = "$env:TEMP\python_installer.exe"
        Invoke-WebRequest -Uri $pyUrl -OutFile $tmp -UseBasicParsing
        Write-Step "Installing Python (this may take a minute)..."
        Start-Process -FilePath $tmp -ArgumentList "/quiet", "InstallAllUsers=0", "PrependPath=1", "Include_launcher=0" -Wait
        Remove-Item $tmp -Force -ErrorAction SilentlyContinue

        $machinePath = [Environment]::GetEnvironmentVariable("PATH", "Machine")
        $userPath    = [Environment]::GetEnvironmentVariable("PATH", "User")
        $env:PATH    = "$machinePath;$userPath"
        $PYTHON      = Find-Python

        if (-not $PYTHON) {
            Write-Warn "Python installed but this terminal can't see it yet."
            Write-Warn "Please close this window, open a NEW terminal, and run:"
            Write-Host ""
            Write-Host "  irm https://raw.githubusercontent.com/FadingBlade/BladeStats/main/install.ps1 | iex" -ForegroundColor Cyan
            Write-Host ""
            exit 0
        }
    } else {
        Write-Fail "Python 3.7+ required. Download from https://python.org"
    }
}

$pyVer = & $PYTHON --version 2>&1
Write-Ok "Using Python: $PYTHON ($pyVer)"

# ── Install psutil ────────────────────────────────────────────────────────────

Write-Step "Installing psutil..."
try {
    & $PYTHON -m pip install psutil --quiet 2>$null
    Write-Ok "psutil ready"
} catch {
    Write-Warn "psutil install failed — BladeStats will try to install it on first run."
}

# ── Install directory ─────────────────────────────────────────────────────────

$INSTALL_DIR = "$env:USERPROFILE\.BladeStats"
New-Item -ItemType Directory -Force -Path $INSTALL_DIR | Out-Null
Write-Step "Installing to: $INSTALL_DIR"

# ── Download BladeStats.py ────────────────────────────────────────────────────

$DEST_PY = "$INSTALL_DIR\BladeStats.py"
Write-Step "Downloading BladeStats..."
Invoke-WebRequest -Uri "$REPO/BladeStats.py" -OutFile $DEST_PY -UseBasicParsing
Write-Ok "Downloaded BladeStats.py"

# ── Create stats.cmd wrapper ──────────────────────────────────────────────────

$WRAPPER = "$INSTALL_DIR\stats.cmd"
Set-Content -Path $WRAPPER -Value "@echo off`r`n`"$PYTHON`" `"$DEST_PY`" %*"
Write-Ok "Created stats.cmd"

# ── Add to PATH ───────────────────────────────────────────────────────────────

$currentPath = [Environment]::GetEnvironmentVariable("PATH", "User")
if ($currentPath -notlike "*$INSTALL_DIR*") {
    [Environment]::SetEnvironmentVariable("PATH", "$INSTALL_DIR;$currentPath", "User")
    $env:PATH = "$INSTALL_DIR;$env:PATH"
    Write-Ok "Added to PATH"
} else {
    Write-Ok "Already in PATH"
}

# ── Done ──────────────────────────────────────────────────────────────────────

Write-Host ""
Write-Ok "BladeStats installed!"
Write-Host ""
Write-Host "  Open a NEW terminal window, then type:" -ForegroundColor Yellow
Write-Host ""
Write-Host "    stats                  quick overview" -ForegroundColor Cyan
Write-Host "    stats all              full breakdown" -ForegroundColor Cyan
Write-Host "    stats watch            live refresh" -ForegroundColor Cyan
Write-Host "    stats update           update BladeStats" -ForegroundColor Cyan
Write-Host "    stats help             show all commands" -ForegroundColor Cyan
Write-Host ""
