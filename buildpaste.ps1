# buildpaste.ps1 - Single script to run/install BuildPaste CLI
# Usage:  .\buildpaste.ps1 [buildpaste-cli args...]
# or just: .\buildpaste.ps1  (shows help)

param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$CliArgs
)

$ErrorActionPreference = "Stop"
$REPO_URL = "https://github.com/Dxrmy/buildpaste-cli.git"
$INSTALL_DIR = Join-Path $env:LOCALAPPDATA "buildpaste-cli"
$TEMP_DIR = Join-Path $env:TEMP "buildpaste-cli-portable"

function Test-Python {
    $py = Get-Command python -ErrorAction SilentlyContinue
    if ($py) { return $py.Source }
    return $null
}

function Get-Script {
    param([string]$DestDir)
    if (Test-Path (Join-Path $DestDir "buildpaste.py")) { return }
    New-Item -ItemType Directory -Path $DestDir -Force | Out-Null
    Write-Host "  Cloning buildpaste-cli..." -ForegroundColor Cyan
    $prevEap = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        git clone --quiet --depth 1 $REPO_URL $DestDir 2>$null
    } finally {
        $ErrorActionPreference = $prevEap
    }
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path (Join-Path $DestDir "buildpaste.py"))) {
        throw "Clone failed - buildpaste.py not found."
    }
}

# ---- Main ----
if (-not (Test-Python)) {
    Write-Host "Python is required but was not found on PATH." -ForegroundColor Red
    exit 1
}

$installed = Test-Path (Join-Path $INSTALL_DIR "buildpaste.py")

Write-Host ""
Write-Host "======================================" -ForegroundColor Magenta
Write-Host "  BuildPaste CLI" -ForegroundColor Magenta
Write-Host "======================================" -ForegroundColor Magenta
Write-Host ""

if ($installed) {
    Write-Host "BuildPaste CLI is already installed at:" -ForegroundColor Gray
    Write-Host "  $INSTALL_DIR" -ForegroundColor Gray
    Write-Host ""
    Write-Host "  1) Run with existing installation" -ForegroundColor Yellow
    Write-Host "  2) Reinstall (fresh clone)" -ForegroundColor Yellow
    Write-Host "  3) Run as portable (temporary, auto-cleanup)" -ForegroundColor Yellow
    $choice = Read-Host "Choose [1/2/3]"
} else {
    Write-Host "BuildPaste CLI is not installed yet." -ForegroundColor Gray
    Write-Host ""
    Write-Host "  1) Install permanently (recommended)" -ForegroundColor Yellow
    Write-Host "  2) Run as portable (temporary, auto-cleanup)" -ForegroundColor Yellow
    $choice = Read-Host "Choose [1/2]"
}

switch ($choice) {
    "1" {
        if (-not $installed) {
            Write-Host "Installing to $INSTALL_DIR ..." -ForegroundColor Cyan
            Get-Script -DestDir $INSTALL_DIR
            Write-Host "Installed. Run this script again any time to use it." -ForegroundColor Green
        } else {
            Write-Host "Using existing installation..." -ForegroundColor Cyan
        }
        $SCRIPT = Join-Path $INSTALL_DIR "buildpaste.py"
        if ($CliArgs.Count -eq 0) {
            python $SCRIPT --help
        } else {
            python $SCRIPT @CliArgs
        }
    }
    "2" {
        if ($installed) {
            Write-Host "Reinstalling (fresh clone)..." -ForegroundColor Cyan
            Remove-Item -Recurse -Force $INSTALL_DIR -ErrorAction SilentlyContinue
            Get-Script -DestDir $INSTALL_DIR
            Write-Host "Reinstalled." -ForegroundColor Green
            $SCRIPT = Join-Path $INSTALL_DIR "buildpaste.py"
            if ($CliArgs.Count -eq 0) {
                python $SCRIPT --help
            } else {
                python $SCRIPT @CliArgs
            }
        } else {
            # Portable run
            Write-Host "Running as portable (temp files will be cleaned up)..." -ForegroundColor Cyan
            try {
                Get-Script -DestDir $TEMP_DIR
                $SCRIPT = Join-Path $TEMP_DIR "buildpaste.py"
                if ($CliArgs.Count -eq 0) {
                    python $SCRIPT --help
                } else {
                    python $SCRIPT @CliArgs
                }
            } finally {
                Write-Host "Cleaning up temporary files..." -ForegroundColor DarkGray
                Remove-Item -Recurse -Force $TEMP_DIR -ErrorAction SilentlyContinue
                Write-Host "Done." -ForegroundColor DarkGray
            }
        }
    }
    "3" {
        # Only reachable when installed
        Write-Host "Running as portable (temp files will be cleaned up)..." -ForegroundColor Cyan
        try {
            Get-Script -DestDir $TEMP_DIR
            $SCRIPT = Join-Path $TEMP_DIR "buildpaste.py"
            if ($CliArgs.Count -eq 0) {
                python $SCRIPT --help
            } else {
                python $SCRIPT @CliArgs
            }
        } finally {
            Write-Host "Cleaning up temporary files..." -ForegroundColor DarkGray
            Remove-Item -Recurse -Force $TEMP_DIR -ErrorAction SilentlyContinue
            Write-Host "Done." -ForegroundColor DarkGray
        }
    }
    default {
        Write-Host "Invalid choice." -ForegroundColor Red
        exit 1
    }
}
