param([string]$Log = "$env:APPDATA/eden/log/eden_log.txt")
$ErrorActionPreference = 'Stop'
$body = [string](Get-Content -LiteralPath $Log -Raw)
$marker = $body.LastIndexOf('FABLE-P01 BEGIN')
if ($marker -lt 0) { Write-Output 'Sem resultado P01 neste log. Feche o Eden e confira de novo.'; return }
$run = $body.Substring($marker)
Write-Output 'Ultimo diagnostico P01 registrado no log do Eden'
if ($run.Contains('FABLE-P01 DISPLAY PASS')) {
    Write-Output 'PASS - teste de escala e proporcao aprovado. O P01 nao exibe o jogo.'
} elseif ($run.Contains('FABLE-P01 DISPLAY FAIL')) {
    Write-Output 'FAIL - falha na politica de tela.'
} else { Write-Output 'Execucao incompleta.' }
foreach ($match in [regex]::Matches($run,'FABLE-P01 (memory limit|memory used|ASLR) bytes 0x([0-9a-fA-F]{16})')) {
    $bytes = [Convert]::ToUInt64($match.Groups[2].Value,16)
    if ($bytes -gt 0) { Write-Output "$($match.Groups[1].Value) = $($bytes / 1MB) MiB" }
}
