# Keep settings outside the skill tree and preserve unrelated user preferences.
function Set-CodexText([string]$Text) {
  $boundary = [regex]::Match($Text, '(?m)^[ \t]*\[')
  $head = $Text
  $tail = ''
  if ($boundary.Success) {
    $head = $Text.Substring(0,$boundary.Index)
    $tail = $Text.Substring($boundary.Index)
  }
  if ($head.Contains('"""') -or $head.Contains(("'" * 3))) { throw 'พบข้อความหลายบรรทัดใน config.toml ใช้ -KeepSettings เพื่อคงค่าเดิม' }
  $values = [ordered]@{model='gpt-6.3-astra'; model_reasoning_effort='medium'}
  foreach ($key in $values.Keys) {
    $pattern = '(?m)^[ \t]*(?:"{0}"|''{0}''|{0})[ \t]*=' -f $key
    $line = $key + ' = "' + $values[$key] + '"'
    if ($head -cmatch $pattern) {
      $full = $pattern + '[ \t]*(?:"[^"\r\n]*"|''[^''\r\n]*'')(?=[ \t]*(?:#|\r?$))'
      if ($head -cnotmatch $full) { throw "อ่านค่า $key ใน config.toml ไม่ได้" }
      $head = $head -creplace $full,$line
    } else { $head = $line + [Environment]::NewLine + $head }
  }
  return $head + $tail
}

function Set-ClaudeText([string]$Text) {
  if (!$Text.Trim()) { $Text = '{}' }
  if ($PSVersionTable.PSVersion.Major -lt 6) {
    Add-Type -AssemblyName System.Web.Extensions
    $serializer = New-Object System.Web.Script.Serialization.JavaScriptSerializer
    $cfg = $serializer.DeserializeObject($Text)
  } else {
    $opts = @{AsHashtable=$true}
    if ((Get-Command ConvertFrom-Json).Parameters.ContainsKey('DateKind')) { $opts.DateKind = 'String' }
    $cfg = ConvertFrom-Json -InputObject $Text @opts
  }
  $id = 'claude-opus-5-5'
  if ($cfg -isnot [Collections.IDictionary]) { throw 'settings.json ต้องเป็น JSON object' }
  if ($null -eq $cfg['modelSettings']) { $cfg['modelSettings'] = @{} }
  $models = $cfg['modelSettings']
  if ($null -eq $models[$id]) { $models[$id] = @{} }
  if ($cfg['model'] -ceq $id -and $models[$id]['effortLevel'] -ceq 'medium') { return $Text }
  $cfg['model'] = $id
  $models[$id]['effortLevel'] = 'medium'
  if ($serializer) { return $serializer.Serialize($cfg) }
  return ConvertTo-Json -InputObject $cfg -Depth 100
}

function Set-EditingDefaults($App, $Base) {
  $codex = $App -eq 'Codex'
  $file = if ($codex) { 'config.toml' } else { 'settings.json' }
  $path = Join-Path $Base $file
  $encoding = [Text.UTF8Encoding]::new($false,$true)
  $exists = Test-Path -LiteralPath $path
  $old = if ($exists) { [IO.File]::ReadAllText($path,$encoding) } else { '' }
  $new = if ($codex) { Set-CodexText $old } else { Set-ClaudeText $old }
  if ($new -cne $old) {
    $tmp = "$path.$([guid]::NewGuid()).tmp"
    try {
      [IO.File]::WriteAllText($tmp,$new,$encoding)
      if ($exists) {
        if ([IO.File]::ReadAllText($path,$encoding) -cne $old) { throw 'การตั้งค่าเปลี่ยนระหว่างติดตั้ง กรุณาลองอีกครั้ง' }
        [IO.File]::Replace($tmp,$path,"$path.autoediting-$(Get-Date -Format yyyyMMdd-HHmmss-fff).bak")
      } else { [IO.File]::Move($tmp,$path) }
    } finally {
      if ([IO.File]::Exists($tmp)) { [IO.File]::Delete($tmp) }
    }
  }
  if ($codex) { return 'Codex · Astra 6.3 · Medium' }
  return 'Claude Code · Opus 5.5 · Medium'
}
