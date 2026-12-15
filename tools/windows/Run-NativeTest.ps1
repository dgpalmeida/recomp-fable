param(
    [Parameter(Mandatory)][ValidatePattern('^[a-zA-Z0-9_-]+$')][string]$Variant,
    [Parameter(Mandatory)][string]$Executable,
    [ValidateRange(1,600)][int]$Seconds = 20,
    [switch]$WarmCache
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$runs = Join-Path $root 'work/recomp/windows-mingw/nv2a-wait-01'
$exe = (Resolve-Path -LiteralPath $Executable).Path
$dir = New-Item -ItemType Directory -Path (Join-Path $runs $Variant)
if ($WarmCache) {
    $saves = New-Item -ItemType Directory -Path (Join-Path $dir 'saves')
    Copy-Item -LiteralPath (Join-Path $runs 'ohci/saves/Cache') -Destination $saves.FullName -Recurse
}
$data = Join-Path $root 'work/xemu/jogo4/Fable-Europe-data'
New-Item -ItemType Junction -Path (Join-Path $dir 'game') -Target $data | Out-Null
$env:PATH = (Join-Path $root 'work/toolchain/mingw-gcc-15.3.0/mingw64/bin') + ';' + $env:PATH
$env:RECOMP_PB_EXEC = '1'
$env:RECOMP_PB_WALK = 'dma'
$env:RECOMP_NV2A_TRACE = '1'
$env:RECOMP_WATCHDOG_SECS = "$Seconds"
Get-ChildItem Env: | Where-Object Name -match '^(RECOMP_|FABLE_DIAG_)' | Sort-Object Name | Out-File (Join-Path $dir 'env.txt')
$style = if ($env:RECOMP_FB_WINDOW -eq '1') { 'Normal' } else { 'Hidden' }
$process = Start-Process -FilePath $exe -WorkingDirectory $dir -WindowStyle $style -PassThru -RedirectStandardOutput (Join-Path $dir 'out.log') -RedirectStandardError (Join-Path $dir 'err.log')
$process.Id | Out-File (Join-Path $dir 'pid.txt')
if (!$process.WaitForExit(($Seconds + 40) * 1000)) {
    $process.Kill()
    throw 'O processo continuou ativo 40 segundos após o prazo do watchdog.'
}
$process.WaitForExit()
"ExitCode=$($process.ExitCode)" | Tee-Object (Join-Path $dir 'exit.txt')
