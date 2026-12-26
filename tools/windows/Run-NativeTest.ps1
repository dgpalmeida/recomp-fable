param(
    [Parameter(Mandatory)][ValidatePattern('^[a-zA-Z0-9_-]+$')][string]$Variant,
    [Parameter(Mandatory)][string]$Executable,
    [ValidateRange(1,600)][int]$Seconds = 20,
    [switch]$WarmCache,
    [switch]$CachedGraphics,
    [switch]$PtBr,
    [switch]$ResumeOakvale,
    [switch]$Gpu,
    [switch]$ReviewedOakvale,
    [switch]$Smooth,
    [switch]$SyncReadback,
    [switch]$QuietReports,
    [switch]$QuietKernel,
    [switch]$PrepareOnly
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$runs = Join-Path $root 'work/recomp/windows-mingw/nv2a-wait-01'
$exe = (Resolve-Path -LiteralPath $Executable).Path
$active = Get-Process -Name 'fibers*','title_4d5300d1','probe' -ErrorAction SilentlyContinue |
    Where-Object { $_.Path -and $_.Path.StartsWith("$root\work\recomp\", [StringComparison]::OrdinalIgnoreCase) }
if ($active) {
    throw "Já existe um teste de Fable ativo (PID $($active.Id)). Encerre a janela antes de repetir."
}
if ($QuietKernel) { $Smooth = $true; $QuietReports = $true }
if ($QuietReports -and !$Smooth) { throw 'Use -QuietReports with -Smooth.' }
# The runtime clamps 0 to 100 ms. Defer periodic reports beyond the test instead.
$reportMs = if ($QuietReports) { '2147483647' } else { '2000' }
if ($SyncReadback -and !$Smooth) { throw 'Use -SyncReadback with -Smooth.' }
if ($Smooth) { $ReviewedOakvale = $true }
$profile = if ($QuietKernel) { 'oak-quiet-kernel' } elseif ($Smooth) { 'oak-smooth' } else { 'oak-o2' }
$mode = if ($Smooth -and !$SyncReadback) { 'async' } else { 'sync' }
if ($PrepareOnly -and !$ReviewedOakvale) { throw 'Use -PrepareOnly with -ReviewedOakvale.' }
if ($ReviewedOakvale) {
    $Gpu = $true
    $ResumeOakvale = $true
    $bankRoot = Join-Path $root 'work/ptbr/oak-v2'
    $manifest = Get-Content -Raw -LiteralPath (Join-Path $bankRoot 'manifest.json') | ConvertFrom-Json
    $buildInfo = Get-Content -Raw -LiteralPath (Join-Path $root "work/recomp/windows-mingw/$profile/build.json") | ConvertFrom-Json
    if ((Get-FileHash -LiteralPath $exe).Hash -ne $buildInfo.exe) { throw 'Unexpected optimized binary.' }
    $dir = Join-Path $runs $Variant
    $marker = Join-Path $dir 'prepared.json'
    if (!$PrepareOnly -and (Test-Path -LiteralPath $dir)) {
        $prepared = Get-Content -Raw -LiteralPath $marker | ConvertFrom-Json
        if ($Smooth -and ($prepared.reportMs -or $QuietReports) -and $prepared.reportMs -ne $reportMs) { throw 'Prepared reporting interval differs.' }
        if ($Smooth -and $prepared.mode -ne $mode) { throw "Prepared readback mode differs." }
        if ($prepared.exe -ne $buildInfo.exe -or (Test-Path -LiteralPath (Join-Path $dir 'err.log'))) {
            throw 'This variant has already run or the executable changed. Choose a fresh variant.'
        }
    }
}
if (!$ReviewedOakvale -or $PrepareOnly -or !(Test-Path -LiteralPath $dir)) {
    $dir = New-Item -ItemType Directory -Path (Join-Path $runs $Variant)
    if ($ResumeOakvale) {
        $CachedGraphics = $true
        $PtBr = $true
    }
    if ($WarmCache -or $CachedGraphics) {
        $saves = New-Item -ItemType Directory -Path (Join-Path $dir 'saves') -Force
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
    if ($ReviewedOakvale) {
        Copy-Item -LiteralPath (Join-Path $runs 'oak10pt/saves/UDATA') -Destination $saves.FullName -Recurse
        $shaderRun = if ($Smooth) { 'oak17o2' } else { 'oak16padC' }
        Copy-Item -LiteralPath (Join-Path $runs "$shaderRun/saves/shadercache") -Destination $saves.FullName -Recurse
        Copy-Item -LiteralPath $data -Destination $game -Recurse
        Copy-Item -LiteralPath (Join-Path $bankRoot 'text.biz') -Destination (Join-Path $game 'Data/lang/English/text.biz') -Force
        Copy-Item -LiteralPath (Join-Path $bankRoot 'text.big') -Destination $english
    } elseif ($ResumeOakvale) {
        $reference = Join-Path $runs 'oak10pt'
        Copy-Item -LiteralPath (Join-Path $reference 'saves/UDATA') -Destination $saves.FullName -Recurse
        Copy-Item -LiteralPath (Join-Path $reference 'saves/Cache/4d5300d1/data/lang/English/text.big') -Destination $english
        $sourceGame = Join-Path $reference 'game'
        try {
            New-Item -ItemType Junction -Path $game -Target $sourceGame | Out-Null
        } catch {
            if ($_.Exception -isnot [System.UnauthorizedAccessException] -and
                $_.Exception.NativeErrorCode -ne 5 -and $_.Exception.HResult -ne -2147024891) { throw }
            if (Test-Path -LiteralPath $game) { throw }
            Write-Warning 'Junction denied. Copying the PT-BR game data into the test directory.'
            Copy-Item -LiteralPath $sourceGame -Destination $game -Recurse
        }
    } elseif ($PtBr) {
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
}
if ($ReviewedOakvale) {
    $expectedFiles = @{
        'game/default.xbe' = '631de20a7a2a52556a9e25bafc460c6583380ce87bde65f00082edb4c8010358'
        'game/Data/lang/English/text.biz' = $manifest.biz
        'saves/Cache/4d5300d1/data/lang/English/text.big' = $manifest.big
    }
    foreach ($file in $expectedFiles.Keys) {
        if ((Get-FileHash -LiteralPath (Join-Path $dir $file)).Hash -ne $expectedFiles[$file]) {
            throw "File mismatch: $file"
        }
    }
    $shaderDir = Join-Path $dir 'saves/shadercache/4D5300D1'
    $count = @(Get-ChildItem -LiteralPath $shaderDir -File -Filter '*.bin').Count
    if (!$count) { throw 'Missing shader binaries.' }
    $env:RECOMP_GPU_SHADER_CACHE = '1'
    $env:RECOMP_XMV = 'skip'
    $env:RECOMP_D3D_DEVICE_PTR = '0x862288'
    $env:RECOMP_D3D_FENCE = $null
    $env:FABLE_DIAG_D3D_WATCH = '1'
    $env:RECOMP_USB_PADS = '1'
    $env:RECOMP_USB_STATS = '1'
    $env:RECOMP_INPUT_DIAG = if ($Smooth) { $null } else { '1' }
    $env:RECOMP_D3D_PRESENT = if ($Smooth) { '1' } else { $null }
    $env:RECOMP_PRESENT_VSYNC = if ($Smooth) { '1' } else { $null }
    $env:RECOMP_FB_WINDOW = '1'
    $env:RECOMP_PB_REPORT_MS = $reportMs
    $env:RECOMP_USB_TRACE = $null
    $env:RECOMP_PAD_LIVE = $null
    $env:RECOMP_PAD_SCRIPT = $null
    $env:RECOMP_FB_DUMP = $null
    if (!$PSBoundParameters.ContainsKey('Seconds')) { $Seconds = 300 }
    @{ reportMs=$reportMs; mode=$mode; exe=$buildInfo.exe; shaders=$count; files=$expectedFiles } | ConvertTo-Json | Set-Content -LiteralPath $marker -Encoding ascii
}
$env:PATH = (Join-Path $root 'work/toolchain/mingw-gcc-15.3.0/mingw64/bin') + ';' + $env:PATH
$env:RECOMP_PB_EXEC = '1'
$env:RECOMP_PB_WALK = 'dma'
if ($Gpu) {
    $env:RECOMP_GPU = '1'
    $env:RECOMP_GPU_PRESENT = $mode
    $env:RECOMP_NV2A_TRACE = $null
} else {
    $env:RECOMP_NV2A_TRACE = '1'
}
$env:RECOMP_WATCHDOG_SECS = "$Seconds"
Get-ChildItem Env: | Where-Object Name -match '^(RECOMP_|FABLE_DIAG_)' | Sort-Object Name | Out-File (Join-Path $dir 'env.txt')
if ($PrepareOnly) { Write-Output "Prepared $dir with $count shader binaries."; return }
$style = if ($env:RECOMP_FB_WINDOW -eq '1') { 'Normal' } else { 'Hidden' }
$process = Start-Process -FilePath $exe -WorkingDirectory $dir -WindowStyle $style -PassThru -RedirectStandardOutput (Join-Path $dir 'out.log') -RedirectStandardError (Join-Path $dir 'err.log')
try {
    $process.Id | Out-File (Join-Path $dir 'pid.txt')
    $timer = [Diagnostics.Stopwatch]::StartNew()
    $checkUsb = $env:RECOMP_USB_STATS -eq '1' -and $env:RECOMP_USB_PADS -eq '1'
    while (!$process.WaitForExit(2000)) {
        if ($timer.Elapsed.TotalSeconds -gt ($Seconds + 40)) {
            throw 'O processo continuou ativo 40 segundos após o prazo do watchdog.'
        }
        if ($checkUsb -and $timer.Elapsed.TotalSeconds -ge 40) {
            $stats = Select-String -LiteralPath (Join-Path $dir 'err.log') -Pattern '\[OHCI0\] stats: .*reports (\d+)' |
                Select-Object -Last 4
            if ($stats.Count -eq 4) {
                $peak = ($stats | ForEach-Object { [long]$_.Matches[0].Groups[1].Value } | Measure-Object -Maximum).Maximum
                if ($peak -le 1) {
                    throw 'O USB ficou em até um relatório durante quatro amostras. Encerrando o teste.'
                }
                $checkUsb = $false
            }
        }
    }
} finally {
    if (!$process.HasExited) {
        [void]$process.CloseMainWindow()
        if (!$process.WaitForExit(5000)) { $process.Kill() }
    }
    $process.WaitForExit()
    "ExitCode=$($process.ExitCode)" | Tee-Object (Join-Path $dir 'exit.txt')
}
