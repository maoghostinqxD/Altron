param(
    [Parameter(Mandatory = $true)][string]$PiHost,
    [string]$PiUser = "pi",
    [switch]$SkipInstall
)

# Передача проекта на Raspberry Pi по SSH и запуск install.sh на плате.
# Пример: .\deploy.ps1 -PiHost 192.168.1.50 -PiUser pi

$ErrorActionPreference = "Stop"
$project = Split-Path -Parent $MyInvocation.MyCommand.Path
$archive = Join-Path $env:TEMP "altron-deploy.zip"
$target = "${PiUser}@${PiHost}"

$items = Get-ChildItem -LiteralPath $project -Force | Where-Object {
    $_.Name -notin @(".git", ".vs", ".venv", "models", "__pycache__", ".pytest_cache", "deploy.ps1")
}

Write-Host "==> Собираем архив из $($items.Count) элементов"
Compress-Archive -LiteralPath $items.FullName -DestinationPath $archive -Force

Write-Host "==> Копируем на $target"
scp $archive "${target}:~/altron-deploy.zip"
if ($LASTEXITCODE -ne 0) { throw "scp не удался" }

if ($SkipInstall) {
    Write-Host "Архив скопирован. На Pi: unzip -o ~/altron-deploy.zip -d ~/Altron"
} else {
    Write-Host "==> Распаковываем и запускаем install.sh на Pi"
    ssh -t $target "sudo apt-get update -qq && sudo apt-get install -y -qq unzip && unzip -o ~/altron-deploy.zip -d ~/Altron && cd ~/Altron && bash install.sh && rm -f ~/altron-deploy.zip"
    if ($LASTEXITCODE -ne 0) { throw "Установка на Pi не удалась" }
}

Remove-Item $archive -Force -ErrorAction SilentlyContinue
Write-Host "Готово."
