# คัดลอก Skill ทุกตัว + ส่วนกลาง (insurance-shared) ไปไว้ที่ที่ Claude อ่าน ลงทับของเดิมได้
param([switch]$Quiet, [string]$To = (Join-Path $env:USERPROFILE '.claude\skills'))
$ErrorActionPreference = 'Stop'
function Show-Note($text, $icon) {
  if ($Quiet) { Write-Output $text; return }
  Add-Type -AssemblyName System.Windows.Forms
  [void][System.Windows.Forms.MessageBox]::Show($text, 'ติดตั้ง Skill', 'OK', $icon)
}
function Get-Sha1($p) { (Get-FileHash -LiteralPath $p -Algorithm SHA1).Hash.ToLower() }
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
      try { Copy-Item -LiteralPath $f.FullName -Destination $to2 -Force; Unblock-File -LiteralPath $to2 } catch { throw 'มีไฟล์ของ Skill เปิดใช้อยู่ ให้ปิดแอป Claude แล้วติดตั้งอีกครั้ง' }
    }
  }
  foreach ($line in Get-Content -LiteralPath $all -Encoding UTF8) {
    if (-not $line) { continue }
    $name = ($line -split ' ', 2)[1]; if (-not (Test-Path -LiteralPath (Join-Path $To $name))) { throw "คัดลอกไม่ครบ: $name" }
  }
  Show-Note "ติดตั้งเสร็จแล้ว`n`n1. เปิดแอป Claude แล้วกดแท็บ Code`n2. เริ่มแชทใหม่`n3. พิมพ์ว่า`n    ทำคลิปประกัน  (มีแค่เสียงพูดหรือหัวข้อ)`n    ตัดต่อคลิปพูดประกัน  (คลิปที่ถ่ายตัวเองพูด)`n    ทำคลิปชีวิตประจำวัน  (คลิปสั้น ๆ ตอนทำงาน + เสียงพากย์)`n    สร้างตัวการ์ตูนใหม่  (รูปตัวการ์ตูนของคุณ)`n    หาภาพประกอบให้คลิป  (ภาพจากเว็บภาพฟรี หรือภาพของคุณ)`n`nครั้งแรก Claude จะบอกว่าต้องโหลดอะไรเพิ่ม ให้ตอบตกลง" 'Information'
  exit 0
} catch {
  Show-Note "ติดตั้งไม่สำเร็จ`n`n$($_.Exception.Message)`n`nถ่ายรูปหน้าต่างนี้ส่งให้คนที่ให้ไฟล์คุณมา" 'Error'
  exit 1
}
