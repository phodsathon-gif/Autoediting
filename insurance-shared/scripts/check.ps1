# Machine readiness. ASCII only (Windows PowerShell 5.1).
#   check.ps1            report only, changes nothing
#   check.ps1 -Install   install what is missing (ask the user first)
param([switch]$Install)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
try { [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false) } catch {}
$env:PYTHONUTF8 = '1'
$root = if ($env:INSURANCE_VIDEO_HOME) { $env:INSURANCE_VIDEO_HOME } else { Join-Path $env:USERPROFILE '.insurance-video' }
$vpy = Join-Path $root 'venv\Scripts\python.exe'
$req = Join-Path $PSScriptRoot 'requirements.txt'
$stamp = Join-Path $root 'installed.txt'
$reqHash = (Get-FileHash $req).Hash

function Test-Py($exe, $pre) {
  # 64-bit Python 3.10 - 3.13
  try {
    $o = & $exe @pre -c "import sys,struct;print('OK' if (3,10)<=sys.version_info[:2]<=(3,13) and struct.calcsize('P')==8 else 'NO')" 2>$null
    return ($LASTEXITCODE -eq 0 -and "$o".Trim() -eq 'OK')
  } catch { return $false }
}
function Find-Py {
  if (Get-Command py -ErrorAction SilentlyContinue) {
    foreach ($v in '3.12', '3.13', '3.11', '3.10') { if (Test-Py 'py' @("-$v")) { return @('py', "-$v") } }
  }
  $c = @()
  foreach ($v in '312', '313', '311', '310') { $c += "$env:LOCALAPPDATA\Programs\Python\Python$v\python.exe"; $c += "$env:ProgramFiles\Python$v\python.exe" }
  $g = Get-Command python -ErrorAction SilentlyContinue
  if ($g) { $c += $g.Source }
  foreach ($p in $c) { if ((Test-Path $p) -and (Test-Py $p @())) { return @($p) } }
  return $null
}
function Test-Browser {
  foreach ($b in "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe", "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe", "$env:ProgramFiles\Google\Chrome\Application\chrome.exe", "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe", "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe") { if (Test-Path $b) { return $true } }
  return $false
}
function Test-Run($code) {
  # really run the venv python: it may be broken (base Python removed, setup cut off half way)
  if (-not (Test-Path $vpy)) { return $false }
  $ErrorActionPreference = 'Continue'
  try { & $vpy -c $code 2>$null | Out-Null; return ($LASTEXITCODE -eq 0) } catch { return $false }
}
function Test-VC { return ((Test-Path "$env:SystemRoot\System32\msvcp140.dll") -and (Test-Path "$env:SystemRoot\System32\vcruntime140_1.dll")) }
$script:tools = $null
function Test-Tools {
  if ($null -eq $script:tools) { $script:tools = ((Test-Path $stamp) -and ((Get-Content $stamp -TotalCount 1) -eq $reqHash) -and (Test-Run 'import numpy, playwright, imageio_ffmpeg, faster_whisper')) }
  return $script:tools
}
function Test-Model {
  if (-not (Test-Tools)) { return $false }
  $ErrorActionPreference = 'Continue'
  & $vpy (Join-Path $PSScriptRoot 'model.py') check 2>$null | Out-Null
  return ($LASTEXITCODE -eq 0)
}

if ($Install) {
  New-Item -ItemType Directory -Force $root | Out-Null
  $py = @(Find-Py)
  if (-not $py[0]) {
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) { Write-Output 'FAIL PYTHON no_winget : user must install Python 3.12 from https://www.python.org/downloads/ then run again'; exit 1 }
    Write-Output 'STEP installing Python 3.12'
    $ErrorActionPreference = 'Continue'
    winget install --id Python.Python.3.12 -e --scope user --silent --accept-package-agreements --accept-source-agreements | Out-Null
    $ErrorActionPreference = 'Stop'
    $py = @(Find-Py)
    if (-not $py[0]) { Write-Output 'FAIL PYTHON install_failed : user must install Python 3.12 from https://www.python.org/downloads/ then run again'; exit 1 }
  }
  if (-not (Test-VC)) {
    Write-Output 'STEP installing Microsoft Visual C++ Runtime (Windows may ask for permission: choose Yes)'
    $ErrorActionPreference = 'Continue'
    if (Get-Command winget -ErrorAction SilentlyContinue) { winget install --id Microsoft.VCRedist.2015+.x64 -e --silent --accept-package-agreements --accept-source-agreements | Out-Null }
    $ErrorActionPreference = 'Stop'
    if (-not (Test-VC)) { Write-Output 'FAIL VCRUNTIME : user must install https://aka.ms/vs/17/release/vc_redist.x64.exe then run again'; exit 1 }
  }
  if (-not (Test-Tools)) {
    Write-Output 'STEP installing video tools'
    $ErrorActionPreference = 'Continue'
    if (-not (Test-Run 'import pip')) {
      $pre = @($py | Select-Object -Skip 1)
      & $py[0] @pre -m venv --clear (Join-Path $root 'venv')
      if ($LASTEXITCODE -ne 0) { Write-Output 'FAIL TOOLS venv'; exit 1 }
    }
    & $vpy -m pip install --disable-pip-version-check --quiet -r $req
    if ($LASTEXITCODE -ne 0) { Write-Output 'FAIL TOOLS pip : check the internet connection and run again'; exit 1 }
    $ErrorActionPreference = 'Stop'
    Set-Content -Path $stamp -Value $reqHash -Encoding ascii
    $script:tools = $null
    if (-not (Test-Tools)) { Remove-Item $stamp -ErrorAction SilentlyContinue; Write-Output 'FAIL TOOLS broken : tools were installed but do not start'; exit 1 }
  }
  if (-not (Test-Model)) {
    Write-Output 'STEP downloading the Thai listening model (about 500 MB)'
    $ErrorActionPreference = 'Continue'
    & $vpy (Join-Path $PSScriptRoot 'model.py') download
    if ($LASTEXITCODE -ne 0) { Write-Output 'FAIL MODEL : check the internet connection and run again'; exit 1 }
    $ErrorActionPreference = 'Stop'
  }
}

$ok = $true
function Report($name, $good) { if ($good) { Write-Output "OK      $name" } else { Write-Output "MISSING $name"; $script:ok = $false } }
Report 'PYTHON' ([bool](@(Find-Py)[0]) -or (Test-Tools))
Report 'VCRUNTIME' (Test-VC)
Report 'TOOLS' (Test-Tools)
Report 'MODEL' (Test-Model)
Report 'BROWSER' (Test-Browser)
$free = [math]::Round((Get-PSDrive ($root.Substring(0, 1))).Free / 1GB, 1)
if ($free -lt 3) { Write-Output "LOWDISK $free GB free, 3 GB needed"; $ok = $false }
Write-Output "PYTHON_EXE $vpy"
if ($ok) { Write-Output 'READY'; exit 0 } else { Write-Output 'NOT_READY'; exit 1 }
