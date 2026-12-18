param(
  [switch]$Quiet, [string]$To,
  [ValidateSet('Auto','Codex','Claude','Both')][string]$Target='Auto',
  [switch]$KeepSettings
)
$ErrorActionPreference = 'Stop'
function Show-Note($text, $icon) {
  if ($Quiet) { Write-Output $text; return }
  Add-Type -AssemblyName System.Windows.Forms
  [void][System.Windows.Forms.MessageBox]::Show($text, 'ติดตั้ง Skill', 'OK', $icon)
}
function Get-Sha1($p) {
  $sha = [Security.Cryptography.SHA1]::Create()
  try { return [BitConverter]::ToString($sha.ComputeHash([IO.File]::ReadAllBytes($p))).Replace('-','').ToLowerInvariant() }
  finally { $sha.Dispose() }
}
. (Join-Path $PSScriptRoot 'defaults.ps1')
try {
  $root = Split-Path $PSScriptRoot -Parent
  $short = 'ไฟล์ในโฟลเดอร์ติดตั้งไม่ครบ ให้แตกไฟล์ ZIP ใหม่ทั้งหมด แล้วติดตั้งอีกครั้ง'; $all = Join-Path $PSScriptRoot 'list.txt'
  $parts = @(Get-ChildItem -LiteralPath $root -Directory | Where-Object { (Test-Path -LiteralPath (Join-Path $_.FullName 'SKILL.md')) -or $_.Name -eq 'insurance-shared' })
  if ($parts.Count -lt 2 -or -not (Test-Path -LiteralPath $all)) { throw $short }
  foreach ($line in Get-Content -LiteralPath $all -Encoding UTF8) {
    if (-not $line) { continue }
    $size, $name = $line -split ' ', 2; $f = Join-Path $root $name
    if (-not (Test-Path -LiteralPath $f) -or (Get-Item -LiteralPath $f).Length -ne [long]$size) { throw $short }
  }
  $apps = [ordered]@{}
  if ($To) {
    $apps['Custom'] = $To
  } else {
    foreach ($app in 'Codex','Claude') {
      $base = if ($app -eq 'Codex') { $env:CODEX_HOME } else { $env:CLAUDE_CONFIG_DIR }
      if (!$base) { $base = Join-Path $env:USERPROFILE ('.' + $app.ToLowerInvariant()) }
      if ($Target -eq $app -or $Target -eq 'Both' -or
          ($Target -eq 'Auto' -and ((Test-Path -LiteralPath $base -PathType Container) -or (Get-Command $app -ErrorAction SilentlyContinue)))) {
        $apps[$app] = Join-Path $base 'skills'
      }
    }
    if (!$apps.Count) { throw 'เปิด Codex หรือ Claude Code และเข้าสู่ระบบก่อน แล้วติดตั้งอีกครั้ง' }
    if ($apps.Count -eq 2 -and $apps.Codex -eq $apps.Claude) { throw 'ต้องแยกโฟลเดอร์ Codex กับ Claude' }
  }
  $summary = @()
  foreach ($app in $apps.Keys) {
    $To = $apps[$app]
    # เสียงประกอบที่ผู้ใช้วางทับเองในเครื่องนี้ ไม่เขียนทับ: รู้จากลายนิ้วมือไฟล์ของรุ่นที่ติดตั้งไว้ (ours.json + เพิ่ม.json)
    $snd = Join-Path $To 'insurance-shared\sounds'; $known = @{}
    try { (Get-Content -LiteralPath (Join-Path $snd 'ours.json') -Raw -Encoding UTF8 | ConvertFrom-Json).PSObject.Properties | ForEach-Object { $known[$_.Name] = "$($_.Value)".ToLower() } } catch {}
    try { (Get-Content -LiteralPath (Join-Path $snd 'เพิ่ม.json') -Raw -Encoding UTF8 | ConvertFrom-Json).PSObject.Properties | ForEach-Object { if ($_.Value.Count -gt 4) { $known[$_.Name + '.flac'] = "$($_.Value[4])".ToLower() } } } catch {}
    foreach ($part in $parts) {
      $dest = Join-Path $To $part.Name
      # รายการลายนิ้วมือไปท้ายสุด ถ้าติดตั้งค้างกลางทาง ลงใหม่ยังรู้ว่าเสียงไหนเป็นของเดิม
      foreach ($f in Get-ChildItem -LiteralPath $part.FullName -Recurse -File | Where-Object { $_.FullName -notmatch '\\(__pycache__|_work)\\' -and $_.Extension -ne '.pyc' } | Sort-Object { $_.Name -in 'ours.json', 'เพิ่ม.json' }) {
        $rel = $f.FullName.Substring($part.FullName.Length + 1); $to2 = Join-Path $dest $rel
        if ($part.Name -eq 'insurance-shared' -and $rel -like 'sounds\*' -and $known.ContainsKey($f.Name) -and (Test-Path -LiteralPath $to2)) {
          $h = Get-Sha1 $to2
          if ($h -ne $known[$f.Name] -and $h -ne (Get-Sha1 $f.FullName)) { continue }
        }
        [void][IO.Directory]::CreateDirectory((Split-Path $to2))
        try { Copy-Item -LiteralPath $f.FullName -Destination $to2 -Force; Unblock-File -LiteralPath $to2 } catch { throw 'มีไฟล์ของ Skill เปิดใช้อยู่ ให้ปิดแอปที่ใช้สกิล แล้วติดตั้งอีกครั้ง' }
      }
    }
    foreach ($line in Get-Content -LiteralPath $all -Encoding UTF8) {
      if (-not $line) { continue }
      $name = ($line -split ' ', 2)[1]; if (-not (Test-Path -LiteralPath (Join-Path $To $name))) { throw "คัดลอกไม่ครบ: $name" }
    }
    if ($app -ne 'Custom' -and !$KeepSettings) {
      $summary += Set-EditingDefaults $app (Split-Path $To -Parent)
    } else { $summary += "$app (คงการตั้งค่าเดิม)" }
  }
  Show-Note ("ติดตั้งเสร็จแล้ว`n" + ($summary -join "`n") + "`nเปิดแอปใหม่ แล้วพิมพ์ เริ่มใช้งาน ในแชทใหม่") 'Information'
  exit 0
} catch {
  Show-Note "ติดตั้งไม่สำเร็จ`n`n$($_.Exception.Message)`n`nถ่ายรูปหน้าต่างนี้ส่งให้คนที่ให้ไฟล์คุณมา" 'Error'
  exit 1
}
