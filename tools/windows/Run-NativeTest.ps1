param(
    [Parameter(Mandatory)][ValidatePattern('^[a-zA-Z0-9_-]+$')][string]$Variant,
    [Parameter(Mandatory)][string]$Executable,
    [ValidateRange(1,600)][int]$Seconds = 20,
    [switch]$WarmCache,
    [switch]$CachedGraphics,
    [switch]$PtBr
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$runs = Join-Path $root 'work/recomp/windows-mingw/nv2a-wait-01'
$exe = (Resolve-Path -LiteralPath $Executable).Path
$dir = New-Item -ItemType Directory -Path (Join-Path $runs $Variant)
if ($WarmCache -or $CachedGraphics) {
    $saves = New-Item -ItemType Directory -Path (Join-Path $dir 'saves')
    Copy-Item -LiteralPath (Join-Path $runs 'ohci/saves/Cache') -Destination $saves.FullName -Recurse
    $cache = Join-Path $saves.FullName 'Cache/4d5300d1/data'
    if ($CachedGraphics) {
        foreach ($file in 'graphics/graphics.big','graphics/xbox/textures.big') {
            $source = Join-Path $runs "controle02/saves/Cache/4d5300d1/data/$file"
            Copy-Item -LiteralPath $source -Destination (Join-Path $cache $file)
        }
    }
    if ($PtBr) {
        $english = Join-Path $cache 'lang/English/text.big'
        if (Test-Path -LiteralPath $english) {
            Move-Item -LiteralPath $english -Destination (Join-Path $dir 'original-text.big')
        }
    }
}
$data = Join-Path $root 'work/xemu/jogo4/Fable-Europe-data'
$game = Join-Path $dir 'game'
if ($PtBr) {
    $bank = Join-Path $root 'work/xemu/jogo4/ptbr-gamevicio-overlay/Data/lang/English/text.biz'
    $expected = '91545afee09e796bdb89617890a25cc4d8e8e5201ae8bd31a3171465ee2a3b3b'
    if ((Get-FileHash -LiteralPath $bank).Hash -ne $expected) {
        throw 'O banco PT-BR difere do validado na XISO de referência.'
    }
    # Never replace a file through the normal game junction.
    Copy-Item -LiteralPath $data -Destination $game -Recurse
    $target = Join-Path $game 'Data/lang/English/text.biz'
    Copy-Item -LiteralPath $bank -Destination $target -Force
    if ((Get-FileHash -LiteralPath $target).Hash -ne $expected) {
        throw 'Falha ao conferir a cópia de teste do banco PT-BR.'
    }
    $expected | Out-File (Join-Path $dir 'ptbr.sha256') -Encoding ascii
} else {
    New-Item -ItemType Junction -Path $game -Target $data | Out-Null
}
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
