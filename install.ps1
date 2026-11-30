param(
  [ValidateSet('claude','codex','all')][string]$Target = 'all'
)
# 把 skills/ 內的技能複製到 Claude Code 與 Codex 的技能資料夾。已存在的會先備份成 .bak。
$src = Join-Path $PSScriptRoot 'skills'
$dests = @()
if ($Target -in 'claude','all') { $dests += Join-Path $HOME '.claude\skills' }
if ($Target -in 'codex','all')  { $dests += Join-Path $HOME '.codex\skills'; $dests += Join-Path $HOME '.agents\skills' }

foreach ($d in $dests) {
  New-Item -ItemType Directory -Force $d | Out-Null
  foreach ($skill in Get-ChildItem $src -Directory) {
    $to = Join-Path $d $skill.Name
    if (Test-Path $to) {
      $bak = "$to.bak"
      if (Test-Path $bak) { Remove-Item $bak -Recurse -Force }
      Move-Item $to $bak
      Write-Host "已備份 $to -> $bak"
    }
    Copy-Item $skill.FullName $to -Recurse
    Write-Host "已安裝 $($skill.Name) -> $d"
  }
}
Write-Host '完成。重開 Claude Code 或 Codex 後生效。'
