param([string]$Log = "$env:APPDATA/eden/log/eden_log.txt")
$ErrorActionPreference = 'Stop'
$body = [string](Get-Content -LiteralPath $Log -Raw)
$marker = $body.LastIndexOf('FABLE-P02 BEGIN')
if ($marker -lt 0) { Write-Output 'Sem resultado P02 neste log. Feche o Eden e confira de novo.'; return }
$run = $body.Substring($marker)
Write-Output 'Ultimo diagnostico P02 registrado no Eden. O teste nao exibe o jogo.'
if ($run.Contains('FABLE-P02 CAMERA PASS')) { Write-Output 'Camera 16:9 aprovada.' }
if ($run.Contains('FABLE-P02 HEAP SKIP')) { Write-Output 'SKIP - teste de 768 MiB ignorado pelo diagnostico.' }
if ($run.Contains('FABLE-P02 HEAP FAIL')) { Write-Output 'FAIL - falha ao reservar, testar ou liberar 768 MiB.' }
if ($run.Contains('FABLE-P02 END FAIL')) {
    Write-Output 'FAIL - falha no diagnostico.'
} elseif (!$run.Contains('FABLE-P02 END PASS')) {
    Write-Output 'Execucao incompleta.'
} elseif ($run.Contains('FABLE-P02 HEAP PASS') -and $run.Contains('FABLE-P02 CAMERA PASS')) {
    Write-Output 'PASS - camera, escala e memoria de 768 MiB aprovadas.'
} else { Write-Output 'Resultado parcial. Memoria ou camera sem confirmacao.' }
foreach ($match in [regex]::Matches($run,'FABLE-P02 (memory limit|memory used|ASLR) bytes 0x([0-9a-fA-F]{16})')) {
    $bytes = [Convert]::ToUInt64($match.Groups[2].Value,16)
    if ($bytes -gt 0) { Write-Output "$($match.Groups[1].Value) = $($bytes / 1MB) MiB" }
}
