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
    [switch]$QuietGL,
    [switch]$BufferedLog,
    [switch]$PreviewProbe,
    [switch]$DepthBuild,
    [switch]$WideBuild,
    [switch]$OverlayBuild,
    [ValidatePattern('^[a-zA-Z0-9_-]+$')][string]$SaveSource,
    [ValidatePattern('^[a-zA-Z0-9_-]+$')][string]$ShaderCatalog,
    [ValidatePattern('^[a-zA-Z0-9_-]+$')][string]$ShaderSeed,
    [switch]$Timeline,
    [switch]$PrepareOnly
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$runs = Join-Path $root 'work/recomp/windows-mingw/nv2a-wait-01'
$exe = (Resolve-Path -LiteralPath $Executable).Path
$active = Get-Process -Name 'fibers*','title_4d5300d1','probe' -ErrorAction SilentlyContinue |
    Where-Object { $_.Path -and ($_.Path.StartsWith("$root\work\recomp\", [StringComparison]::OrdinalIgnoreCase) -or $_.Path.StartsWith("$root\Recomp\testes\PC\", [StringComparison]::OrdinalIgnoreCase)) }
if ($active) {
    throw "Já existe um teste de Fable ativo (PID $($active.Id)). Encerre a janela antes de repetir."
}
$catalogData = $null
if ($OverlayBuild) { $WideBuild = $true }
if ($SaveSource -and (!$OverlayBuild -or $SaveSource -eq $Variant)) { throw 'Use a separate overlay session for a save copy.' }
if ($SaveSource -and !(Test-Path -LiteralPath (Join-Path $runs "$SaveSource/exit.txt"))) { throw 'Close the source session before copying saves.' }
if ($WideBuild -and $DepthBuild) { throw 'Select -WideBuild or -DepthBuild.' }
if ($WideBuild) { $DepthBuild = $true }
if ($DepthBuild -and $PreviewProbe) { throw 'Select one build.' }
if (($PreviewProbe -or $DepthBuild) -and !$ShaderCatalog) { throw 'Select a shader catalog.' }
if ($ShaderCatalog) {
    if ($ShaderSeed) { throw 'Choose one shader source.' }
    $BufferedLog = $true
    $Timeline = $true
    $catalogRoot = Join-Path $root "work/recomp/windows-mingw/shader-catalog/$ShaderCatalog"
    $catalogData = Get-Content -Raw -LiteralPath (Join-Path $catalogRoot 'catalog.json') | ConvertFrom-Json
    if ([bool]$DepthBuild -ne ($catalogData.generator -eq 'depth-v1')) { throw 'Shader generator mismatch.' }
    if ($catalogData.area -ne 'oakvale' -or $catalogData.title -ne '4D5300D1') { throw 'Wrong area or title.' }
}
if ($QuietGL -and $BufferedLog) { throw 'Select one build: -QuietGL or -BufferedLog.' }
if ($QuietGL -or $BufferedLog) { $QuietKernel = $true }
if ($BufferedLog) { $env:FABLE_UNBUFFERED_LOG = $null }
if ($QuietKernel) { $Smooth = $true; $QuietReports = $true }
if ($QuietReports -and !$Smooth) { throw 'Use -QuietReports with -Smooth.' }
# The runtime clamps 0 to 100 ms. Defer periodic reports beyond the test instead.
$reportMs = if ($QuietReports) { '2147483647' } else { '2000' }
if ($SyncReadback -and !$Smooth) { throw 'Use -SyncReadback with -Smooth.' }
if ($Smooth) { $ReviewedOakvale = $true }
if ($ShaderSeed -and !$ReviewedOakvale) { throw 'Use -ShaderSeed with a reviewed Oakvale profile.' }
$defaultSeed = if ($Smooth) { 'oak17o2' } else { 'oak16padC' }
$shaderRun = if ($ShaderSeed) { $ShaderSeed } else { $defaultSeed }
$profile = if ($BufferedLog) { 'oak-buffered' } elseif ($QuietGL) { 'oak-quiet-gl' } elseif ($QuietKernel) { 'oak-quiet-kernel' } elseif ($Smooth) { 'oak-smooth' } else { 'oak-o2' }
if ($ShaderCatalog) { $profile = 'oak-catalog'; $shaderRun = "catalog/$ShaderCatalog" }
if ($PreviewProbe) { $profile = 'oak-snapshot' }
if ($DepthBuild) { $profile = 'oak-depth' }
if ($WideBuild) { $profile = 'oak-wide' }
if ($OverlayBuild) { $profile = 'oak-overlay' }
$mode = if ($Smooth -and !$SyncReadback) { 'async' } else { 'sync' }
if ($PrepareOnly -and !$ReviewedOakvale) { throw 'Use -PrepareOnly with -ReviewedOakvale.' }
if ($ReviewedOakvale) {
    $Gpu = $true
    $ResumeOakvale = $true
    $bankRoot = Join-Path $root 'work/ptbr/oak-v3'
    $manifest = Get-Content -Raw -LiteralPath (Join-Path $bankRoot 'manifest.json') | ConvertFrom-Json
    $buildInfo = Get-Content -Raw -LiteralPath (Join-Path $root "work/recomp/windows-mingw/$profile/build.json") | ConvertFrom-Json
    $backupExe = Join-Path $root 'Recomp/backup/PC/fibers-Fable.exe'
    if ($OverlayBuild -and $exe -eq $backupExe) {
        $backupInfo = Get-Content -Raw -LiteralPath (Join-Path $root 'Recomp/backup/PC/versao.json') | ConvertFrom-Json
        $buildInfo.exe = $backupInfo.sha256
    }
    if ((Get-FileHash -LiteralPath $exe).Hash -ne $buildInfo.exe) { throw 'Unexpected optimized binary.' }
    $dir = Join-Path $runs $Variant
    $marker = Join-Path $dir 'prepared.json'
    if (!$PrepareOnly -and (Test-Path -LiteralPath $dir)) {
        $prepared = Get-Content -Raw -LiteralPath $marker | ConvertFrom-Json
        if ([string]$prepared.saveSource -ne [string]$SaveSource) { throw 'Prepared save source differs.' }
        $recordedSeed = if ($prepared.shaderSeed) { $prepared.shaderSeed } else { $defaultSeed }
        if ($ShaderSeed -and $ShaderSeed -ne $recordedSeed) { throw 'Prepared shader seed differs.' }
        if ($ShaderCatalog -and $recordedSeed -ne $shaderRun) { throw 'Prepared catalog differs.' }
        $shaderRun = $recordedSeed
        if ($Smooth -and ($prepared.reportMs -or $QuietReports) -and $prepared.reportMs -ne $reportMs) { throw 'Prepared reporting interval differs.' }
        if ($Smooth -and $prepared.mode -ne $mode) { throw "Prepared readback mode differs." }
        if ($prepared.exe -ne $buildInfo.exe -or (Test-Path -LiteralPath (Join-Path $dir 'err.log'))) {
            throw 'This variant has already run or the executable changed. Choose a fresh variant.'
        }
    }
}
if (!$ReviewedOakvale -or $PrepareOnly -or !(Test-Path -LiteralPath $dir)) {
    if ($ShaderSeed) {
        $sourceRun = Join-Path $runs $ShaderSeed
        if ((Get-Content -LiteralPath (Join-Path $sourceRun 'exit.txt') -Raw).Trim() -ne 'ExitCode=0') {
            throw 'Choose a completed shader seed run.'
        }
        $seedFolder = Join-Path $sourceRun 'saves/shadercache/4D5300D1'
        if (!(Test-Path -LiteralPath (Join-Path $seedFolder 'programs.list') -PathType Leaf) -or
            !(Get-ChildItem -LiteralPath $seedFolder -File -Filter '*.bin')) {
            throw 'Incomplete shader seed.'
        }
    }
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
        $seedSave = if ($SaveSource) { $SaveSource } else { 'oak10pt' }
        Copy-Item -LiteralPath (Join-Path $runs "$seedSave/saves/UDATA") -Destination $saves.FullName -Recurse
        if ($SaveSource) {
            $quick = Join-Path $runs "$seedSave/saves/Cache/4d5300d1/Saves"
            if (Test-Path -LiteralPath $quick) {
                $quickCopy = Join-Path $saves.FullName 'Cache/4d5300d1/Saves'
                New-Item -ItemType Directory -Path $quickCopy -Force | Out-Null
                Get-ChildItem -LiteralPath $quick | Copy-Item -Destination $quickCopy -Force -Recurse
            }
        }
        if ($ShaderCatalog) {
            Copy-Item -LiteralPath (Join-Path $catalogRoot 'shadercache') -Destination $saves.FullName -Recurse
            Copy-Item -LiteralPath (Join-Path $catalogRoot 'shader-order.txt') -Destination $dir
        } else {
            Copy-Item -LiteralPath (Join-Path $runs "$shaderRun/saves/shadercache") -Destination $saves.FullName -Recurse
        }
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
    if ($ShaderCatalog) {
        $order = @($catalogData.programs | ForEach-Object { "$($_.key) $([int]($_.group -eq 'startup'))" })
        $actual = Get-Content -LiteralPath (Join-Path $dir 'shader-order.txt')
        if (!$order.Count -or ($order -join ',') -cne ($actual -join ',') -or
            $catalogData.xbe -ne $expectedFiles['game/default.xbe'] -or
            (Get-FileHash -LiteralPath (Join-Path $shaderDir 'programs.list')).Hash -ne $catalogData.list_sha256 -or
            $count -ne @($catalogData.programs | Where-Object binary).Count) { throw 'Catalog mismatch.' }
    } elseif (!$count) { throw 'Missing shader binaries.' }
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
    @{ reportMs=$reportMs; mode=$mode; exe=$buildInfo.exe; shaderSeed=$shaderRun; shaders=$count; files=$expectedFiles; saveSource=$SaveSource } | ConvertTo-Json | Set-Content -LiteralPath $marker -Encoding ascii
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

function Write-FrameTimeline {
    param($State, [switch]$Final)
    if (!$State) { return }
    try {
        $chunk = $State.Pending + $State.Reader.ReadToEnd()
        $lines = $chunk.Split([char]10)
        $State.Pending = $lines[-1]
        $limit = $lines.Length - 1
        if ($Final) { $limit++ }
        for ($i = 0; $i -lt $limit; $i++) {
            $line = $lines[$i].Trim()
            if ($ShaderCatalog -and !$State.Signalled -and $line -match '\\Sound\\Oakvale\.wma$') {
                [IO.File]::WriteAllText((Join-Path $dir 'area.ready'), 'oakvale')
                $State.Signalled = $true
            }
            if ($line -match '\[(CATALOG|PREVIEW)\]') {
                $State.Writer.WriteLine((Get-Date -Format 'HH:mm:ss.fff') + [char]9 + [long]([Diagnostics.Stopwatch]::GetTimestamp() * 1e6 / [Diagnostics.Stopwatch]::Frequency) + [char]9 + $line)
            }
            if ($line -match 'Oakvale\.wma|\[GPU\] pacing:|\[GPUGL\] (frame|shaders)|\[OHCI0\] stats|\[IRQ\] posted|\[APU\] health|\[FBWIN\]') {
                $us = [long]([Diagnostics.Stopwatch]::GetTimestamp() * 1e6 / [Diagnostics.Stopwatch]::Frequency)
                $State.Writer.WriteLine((Get-Date -Format 'HH:mm:ss.fff') + [char]9 + $us + [char]9 + $line)
            }
        }
        $State.Writer.Flush()
    } catch {
        Write-Warning "Timeline paused: $_"
    }
}
$traceState = $null
$pollMs = 2000
$style = if ($env:RECOMP_FB_WINDOW -eq '1') { 'Normal' } else { 'Hidden' }
$process = Start-Process -FilePath $exe -WorkingDirectory $dir -WindowStyle $style -PassThru -RedirectStandardOutput (Join-Path $dir 'out.log') -RedirectStandardError (Join-Path $dir 'err.log')
try {
    $process.Id | Out-File (Join-Path $dir 'pid.txt')
    $timer = [Diagnostics.Stopwatch]::StartNew()
    if ($Timeline) {
        $reader = $writer = $null
        try {
            $reader = [IO.StreamReader]::new([IO.File]::Open((Join-Path $dir 'err.log'), 'Open', 'Read', 'ReadWrite'))
            $writer = [IO.StreamWriter]::new((Join-Path $dir 'timeline.tsv'), $false)
            $writer.WriteLine("local_time" + [char]9 + "observed_qpc_us" + [char]9 + "log")
            $traceState = @{ Reader=$reader; Writer=$writer; Pending='' }
            $pollMs = 250
        } catch {
            if ($reader) { $reader.Dispose() }
            if ($writer) { $writer.Dispose() }
            Write-Warning "Timeline unavailable: $_"
        }
    }
    $checkUsb = $env:RECOMP_USB_STATS -eq '1' -and $env:RECOMP_USB_PADS -eq '1'
    while (!$process.WaitForExit($pollMs)) {
        Write-FrameTimeline $traceState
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
    if ($traceState) {
        Write-FrameTimeline $traceState -Final
        $traceState.Reader.Dispose()
        $traceState.Writer.Dispose()
    }
    $result = if ($null -eq $process.ExitCode) { 'unknown' } else { $process.ExitCode }
    "ExitCode=$result" | Set-Content -Encoding ascii -LiteralPath (Join-Path $dir 'exit.txt')
    Write-Output "ExitCode=$result"
}
