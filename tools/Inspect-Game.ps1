[CmdletBinding()]
param(
    [string]$GameRoot = (Join-Path $PSScriptRoot '../game')
)

$ErrorActionPreference = 'Stop'
$root = Get-Item -LiteralPath $GameRoot
if (-not $root.PSIsContainer) {
    throw "O caminho do jogo deve apontar para uma pasta: $GameRoot"
}

$xbePath = Join-Path $root.FullName 'default.xbe'
if (-not (Test-Path -LiteralPath $xbePath -PathType Leaf)) {
    throw "default.xbe ausente em $($root.FullName). Informe a pasta extraída do disco de Xbox."
}

$stream = [System.IO.File]::OpenRead($xbePath)
try {
    $header = New-Object byte[] 4
    $bytesRead = $stream.Read($header, 0, $header.Length)
    if ($bytesRead -ne 4 -or [Text.Encoding]::ASCII.GetString($header) -cne 'XBEH') {
        throw 'O arquivo default.xbe não tem o cabeçalho de um executável do Xbox original.'
    }
}
finally {
    $stream.Dispose()
}

$languageFiles = @()
$dataRoot = Join-Path $root.FullName 'data'
if (Test-Path -LiteralPath $dataRoot -PathType Container) {
    $languageFiles = @(Get-ChildItem -LiteralPath $dataRoot -File -Recurse |
        Where-Object {
            $_.DirectoryName -match '[\\/]lang(?:[\\/]|$)' -or
            $_.Name -match '^(?:text\.big|fonts?\.big|lang_settings(?:\..*)?|(?:script)?dialogue\d*\.(?:big|lut))$'
        } |
        Sort-Object FullName |
        ForEach-Object {
            [pscustomobject]@{
                Path = $_.FullName.Substring($root.FullName.TrimEnd('\', '/').Length + 1).Replace('\', '/')
                Bytes = $_.Length
            }
        })
}

[pscustomobject]@{
    Executable = 'default.xbe'
    Sha256 = (Get-FileHash -LiteralPath $xbePath -Algorithm SHA256).Hash.ToLowerInvariant()
    DataDirectoryPresent = Test-Path -LiteralPath $dataRoot -PathType Container
    LanguageFiles = $languageFiles
} | ConvertTo-Json -Depth 4
