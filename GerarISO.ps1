# RetroLinux: compilacao automatizada no Docker Desktop para Windows.
[CmdletBinding()]
param(
    [switch]$KeepContainer,
    [switch]$LTO,
    [switch]$PrivateTestRoms,
    [ValidateSet("zstd","xz","lz4")][string]$Compression = "zstd"
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$container = $null
$created = $false
$completed = $false
$outputDir = $null
$transcript = $false
$privateFlag = if ($PrivateTestRoms) { "1" } else { "0" }
$ltoFlag = if ($LTO) { "1" } else { "0" }
$image = 'retrolinux-iso-builder:0.1-r13.2'

function Invoke-Docker {
    param([string[]]$DockerArguments)
    & docker @DockerArguments
    if ($LASTEXITCODE -ne 0) {
        throw "Docker retornou codigo $LASTEXITCODE em: docker $($DockerArguments -join ' ')"
    }
}

try {
    Write-Host '=== RetroLinux 0.1 R13.2 | Gerador de ISO Live ===' -ForegroundColor Cyan
    if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
        throw 'Docker CLI nao encontrado. Instale e abra o Docker Desktop.'
    }
    $engine = & docker info --format '{{.OSType}}'
    if ($LASTEXITCODE -ne 0) {
        throw 'Docker Desktop nao esta disponivel. Abra-o, aguarde a inicializacao e tente de novo.'
    }
    if (($engine | Out-String).Trim() -ne 'linux') {
        throw 'O Docker precisa estar no modo Linux containers.'
    }
    $baseDir = $PSScriptRoot
    if (-not (Test-Path -LiteralPath (Join-Path $baseDir 'Dockerfile'))) {
        throw 'Extraia o ZIP inteiro antes de executar este arquivo.'
    }
    if (-not $PrivateTestRoms -and -not $env:GITHUB_ACTIONS -and -not [Console]::IsInputRedirected) {
        $localRoms = Get-ChildItem -LiteralPath (Join-Path $baseDir 'roms-test') -Recurse -File -ErrorAction SilentlyContinue | Where-Object { $_.Extension -in '.nes','.n64','.z64','.v64' } | Select-Object -First 1
        if ($localRoms) {
            $answer = Read-Host 'ROMs locais encontradas. Gerar ISO PRIVADA de testes (nao distribuir)? [s/N]'
            if ($answer -match '^[sS]$') { $PrivateTestRoms = $true; $privateFlag = '1' }
        }
    }
    if ($PrivateTestRoms -and $env:GITHUB_ACTIONS) { throw "ROMs privadas nao sao permitidas no CI." }
    $stamp = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
    $suffix = [Guid]::NewGuid().ToString('N').Substring(0,8)
    $container = "retrolinux-build-$stamp-$suffix"
    $outputDir = Join-Path (Join-Path $baseDir 'dist') "$stamp-$suffix"
    New-Item -ItemType Directory -Path $outputDir -Force | Out-Null
    try {
        Start-Transcript -LiteralPath (Join-Path $outputDir 'console-windows.log') -ErrorAction Stop | Out-Null
        $transcript = $true
    } catch { Write-Warning 'Nao foi possivel iniciar o log de console.' }

    Write-Host '[1/4] Preparando Debian 13 e dependencias de compilacao...'
    Invoke-Docker -DockerArguments @('build','--pull','--platform','linux/amd64','-t',$image,'--file',(Join-Path $baseDir 'Dockerfile'),$baseDir)

    Write-Host '[2/4] Criando container temporario de compilacao...'
    # --privileged e necessario para live-build montar o chroot.
    # Nenhuma pasta do Windows, socket Docker ou disco do host e montado.
    Invoke-Docker -DockerArguments @('create','--name',$container,'--platform','linux/amd64','--privileged','--init','-e',"RETROLINUX_COMPRESSION=$Compression",'-e',"RETROLINUX_LTO=$ltoFlag",'-e',"RETROLINUX_PRIVATE_TEST_ROMS=$privateFlag",'-e','RETROLINUX_PACKAGE_VERSION=0.1.13.2',$image)
    $created = $true
    if ($PrivateTestRoms) {
        $romDir = Join-Path $baseDir 'roms-test'
        if (-not (Test-Path $romDir -PathType Container)) { throw 'Crie roms-test/NES ou roms-test/N64 e forneca suas ROMs.' }
        Invoke-Docker -DockerArguments @('cp',$romDir,"${container}:/tmp/retrolinux-private-roms")
    }
    Write-Host '[3/4] Gerando ISO. Este passo pode demorar bastante...'
    Invoke-Docker -DockerArguments @('start','--attach',$container)
    $exitCode = & docker inspect --format '{{.State.ExitCode}}' $container
    if ($LASTEXITCODE -ne 0 -or ($exitCode | Out-String).Trim() -ne '0') {
        throw "O container encerrou com erro. Veja os logs."
    }

    Write-Host '[4/4] Copiando ISO e conferindo SHA-256...'
    Invoke-Docker -DockerArguments @('cp',"${container}:/opt/retrolinux/dist/.",$outputDir)
    $isoName = if ($PrivateTestRoms) { 'RetroLinux-0.1-R13.2-PRIVATE-TEST-amd64.iso' } else { 'RetroLinux-0.1-R13.2-amd64.iso' }
    $iso = Join-Path $outputDir $isoName
    $checksum = "$iso.sha256"
    if (-not (Test-Path -LiteralPath $iso -PathType Leaf) -or -not (Test-Path -LiteralPath $checksum -PathType Leaf)) {
        throw 'A compilacao nao retornou a ISO e seu checksum.'
    }
    $expected = ((Get-Content -LiteralPath $checksum -TotalCount 1).Trim() -split '\s+')[0]
    $actual = (Get-FileHash -LiteralPath $iso -Algorithm SHA256).Hash
    if ($expected -notmatch '^[a-fA-F0-9]{64}$' -or $actual -ne $expected) {
        throw 'A verificacao SHA-256 falhou. Nao grave esta ISO.'
    }
    $completed = $true
    Write-Host ''
    Write-Host 'ISO gerada e checksum OK.' -ForegroundColor Green
    Write-Host $iso -ForegroundColor Green
    Write-Host 'Use Rufus para gravar em um pendrive, ou teste primeiro em uma VM.'
    Write-Host 'A ISO e Live USB; a instalacao opcional fica em Configuracoes.'
}
catch {
    Write-Host ''
    Write-Host "ERRO: $($_.Exception.Message)" -ForegroundColor Red
    if ($created -and $outputDir) {
        # Preserve diagnostics even if compilation fails. A partial ISO is NOT copied.
        $previousPreference = $ErrorActionPreference
        $ErrorActionPreference = 'Continue'
        & docker logs $container 2>&1 | Out-File -LiteralPath (Join-Path $outputDir 'erro-docker.log') -Encoding utf8
        $ErrorActionPreference = $previousPreference
        Write-Host "Logs em: $outputDir"
    }
}
finally {
    if ($created) {
        if ($KeepContainer) {
            Write-Host "Container preservado: $container"
        } else {
            # Remove only the unique container created by this invocation.
            & docker rm -f $container | Out-Null
            if ($LASTEXITCODE -ne 0) {
                Write-Warning "Nao foi possivel remover o container temporario: $container"
            }
        }
    }
    if ($transcript) { Stop-Transcript | Out-Null }
}
if (-not $completed) { exit 1 }
exit 0
