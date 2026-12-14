$ErrorActionPreference = "Stop"

# Ensure TLS 1.2 on Windows PowerShell 5.1
try {
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
} catch {}

$RepoUrl    = if ($env:TURITY_REPO_URL) { $env:TURITY_REPO_URL } else { "https://github.com/dinashafalaura/turity.git" }
$Branch     = if ($env:TURITY_BRANCH)   { $env:TURITY_BRANCH }   else { "main" }
$ZipUrl     = "https://github.com/dinashafalaura/turity/archive/refs/heads/$Branch.zip"
$InstallDir = if ($env:TURITY_HOME)     { $env:TURITY_HOME }     else { Join-Path $env:USERPROFILE ".turity\app" }
$BinDir     = if ($env:TURITY_BIN_DIR)  { $env:TURITY_BIN_DIR }  else { Join-Path $env:USERPROFILE ".turity\bin" }

function Write-Info($msg) { Write-Host "[turity] $msg" -ForegroundColor Cyan }
function Write-Warn($msg) { Write-Host "[turity] $msg" -ForegroundColor Yellow }

# 1. Locate Python 3.10+
function Find-Python {
    $candidates = @(
        @{ Cmd = "py";      Args = @("-3") },
        @{ Cmd = "python";  Args = @() },
        @{ Cmd = "python3"; Args = @() }
    )
    foreach ($c in $candidates) {
        $exe = Get-Command $c.Cmd -ErrorAction SilentlyContinue
        if (-not $exe) { continue }
        try {
            $checkArgs = @()
            if ($c.Args.Count -gt 0) { $checkArgs += $c.Args }
            $checkArgs += @("-c", "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)")
            & $exe.Source @checkArgs 2>$null
            if ($LASTEXITCODE -eq 0) {
                return @{ Exe = $exe.Source; Args = $c.Args }
            }
        } catch {}
    }
    return $null
}

$Py = Find-Python
if (-not $Py) {
    throw "Python 3.10+ is required. Install Python from https://www.python.org/downloads/ (check 'Add Python to PATH') and retry."
}

$verArgs = @()
if ($Py.Args.Count -gt 0) { $verArgs += $Py.Args }
$verArgs += "--version"
$PyVersion = & $Py.Exe @verArgs 2>&1
Write-Info "Using Python: $($Py.Exe) ($PyVersion)"

# 2. Download or update source into $InstallDir
$ParentDir = Split-Path -Parent $InstallDir
if (-not (Test-Path $ParentDir)) {
    New-Item -ItemType Directory -Path $ParentDir -Force | Out-Null
}

$Git = Get-Command git -ErrorAction SilentlyContinue
if ($Git) {
    if (Test-Path (Join-Path $InstallDir ".git")) {
        Write-Info "Updating existing Turity installation in $InstallDir..."
        & $Git.Source -C $InstallDir fetch --depth 1 origin $Branch
        & $Git.Source -C $InstallDir reset --hard "origin/$Branch"
    } else {
        Write-Info "Cloning Turity into $InstallDir..."
        if (Test-Path $InstallDir) { Remove-Item -Recurse -Force $InstallDir }
        & $Git.Source clone --depth 1 --branch $Branch $RepoUrl $InstallDir
    }
} else {
    Write-Info "Downloading Turity archive into $InstallDir..."
    $TmpDir = Join-Path ([IO.Path]::GetTempPath()) ("turity-install-" + [Guid]::NewGuid().ToString("N"))
    $ZipFile = Join-Path $TmpDir "turity.zip"
    New-Item -ItemType Directory -Path $TmpDir -Force | Out-Null
    try {
        Invoke-WebRequest -Uri $ZipUrl -OutFile $ZipFile -UseBasicParsing
        Expand-Archive -Path $ZipFile -DestinationPath $TmpDir -Force
        $Extracted = Join-Path $TmpDir "turity-$Branch"
        if (Test-Path $InstallDir) { Remove-Item -Recurse -Force $InstallDir }
        Move-Item -Path $Extracted -Destination $InstallDir
    } finally {
        if (Test-Path $TmpDir) { Remove-Item -Recurse -Force $TmpDir }
    }
}

# 3. Create isolated virtualenv & install dependencies
$VenvDir = Join-Path $InstallDir ".venv"
$VenvPython = Join-Path $VenvDir "Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Info "Creating virtual environment..."
    $venvArgs = @()
    if ($Py.Args.Count -gt 0) { $venvArgs += $Py.Args }
    $venvArgs += @("-m", "venv", $VenvDir)
    & $Py.Exe @venvArgs
    if ($LASTEXITCODE -ne 0) { throw "Failed to create Python virtual environment." }
}

Write-Info "Installing dependencies..."
& $VenvPython -m pip install --upgrade --quiet pip
if ($LASTEXITCODE -ne 0) { throw "Failed to upgrade pip." }
& $VenvPython -m pip install --quiet -r (Join-Path $InstallDir "requirements.txt")
if ($LASTEXITCODE -ne 0) { throw "Failed to install dependencies from requirements.txt." }

# 4. Install bundled fonts (best-effort)
Write-Info "Installing bundled Doto & JetBrains Mono fonts..."
try {
    $env:PYTHONPATH = $InstallDir
    & $VenvPython -m turity.shared.fonts --install | Out-Null
} catch {
    Write-Warn "Skipped font installation (non-fatal)."
}

# 5. Create global 'turity.cmd' launcher
if (-not (Test-Path $BinDir)) {
    New-Item -ItemType Directory -Path $BinDir -Force | Out-Null
}

$Launcher = Join-Path $BinDir "turity.cmd"
$CmdContent = "@echo off`r`nsetlocal`r`nset `"PYTHONPATH=$InstallDir;%PYTHONPATH%`"`r`n`"$VenvPython`" -m turity %*`r`n"
Set-Content -Path $Launcher -Value $CmdContent -Encoding Ascii

# 6. Ensure $BinDir is in User PATH and current session PATH
$UserPath = [Environment]::GetEnvironmentVariable("Path", "User")
if (-not $UserPath) { $UserPath = "" }
$PathParts = $UserPath -split ";" | Where-Object { $_ -ne "" }
if ($PathParts -notcontains $BinDir) {
    $NewUserPath = if ($UserPath) { "$UserPath;$BinDir" } else { $BinDir }
    [Environment]::SetEnvironmentVariable("Path", $NewUserPath, "User")
    Write-Info "Added $BinDir to your User PATH."
}
if (($env:Path -split ";") -notcontains $BinDir) {
    $env:Path = "$BinDir;$env:Path"
}

Write-Info "Turity installed successfully! Run 'turity' to launch."
