param([string]$Log = "$env:APPDATA/eden/log/eden_log.txt")
$ErrorActionPreference = 'Stop'
$body = [string](Get-Content -LiteralPath $Log -Raw)
$boot = $body.LastIndexOf('Booting game:')
if ($boot -ge 0) { $body=$body.Substring($boot) }
$starts=[regex]::Matches($body,'FABLE-(P02|P03) BEGIN')
$marker=if ($starts.Count) { $starts[-1].Index } else { -1 }
if ($marker -lt 0) { Write-Output 'Sem marcador de inicio P02/P03 na ultima execucao. Resultado inconclusivo.'; return }
$id=$starts[-1].Groups[1].Value
$run = $body.Substring($marker).Replace("FABLE-$id ","FABLE-P02 ")
if ($id -eq 'P03') {
    $summaries=[regex]::Matches($run,'SUMMARY CAMERA (PASS|FAIL) HEAP (PASS|SKIP|FAIL) END (PASS|FAIL)')
    if ($summaries.Count) {
        $g=$summaries[-1].Groups
        $run+=" FABLE-P02 CAMERA $($g[1].Value) FABLE-P02 HEAP $($g[2].Value) FABLE-P02 END $($g[3].Value)"
    }
}
Write-Output "Ultimo diagnostico $id registrado no Eden. O teste nao exibe o jogo."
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
