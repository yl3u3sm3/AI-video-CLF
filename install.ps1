param(
  [Parameter(Mandatory = $true)][string]$Dest
)
# 把 skills/ 內的技能複製到指定的技能資料夾。已存在的會先備份成 .bak。
$src = Join-Path $PSScriptRoot 'skills'
New-Item -ItemType Directory -Force $Dest | Out-Null
foreach ($skill in Get-ChildItem $src -Directory) {
  $to = Join-Path $Dest $skill.Name
  if (Test-Path $to) {
    $bak = "$to.bak"
    if (Test-Path $bak) { Remove-Item $bak -Recurse -Force }
    Move-Item $to $bak
    Write-Host "已備份 $($skill.Name)"
  }
  Copy-Item $skill.FullName $to -Recurse
  Write-Host "已安裝 $($skill.Name)"
}
Write-Host '完成。重開代理程式後生效。'
