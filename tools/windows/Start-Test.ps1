param([Parameter(Mandatory)][string]$Package)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot/../..").Path
$info = Get-Content -Raw -LiteralPath "$Package/versao.json" | ConvertFrom-Json
$exe = Join-Path $Package 'fibers-Fable.exe'
if ((Get-FileHash -LiteralPath $exe).Hash -ne $info.sha256) { throw 'Build incorreta.' }
$variant = "$($info.version)-$(Get-Date -Format yyyyMMdd-HHmmss)"
& "$PSScriptRoot/Run-NativeTest.ps1" -Variant $variant -Executable $exe -OverlayBuild -ShaderCatalog oak-depth26 -Seconds 600
