# Run with PowerShell 7 on the Windows signing account. Keep the signer off the web host.
param([Parameter(Mandatory)][string]$Repository, [switch]$Initialize)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path -LiteralPath $Repository).Path
$root = Join-Path $env:LOCALAPPDATA 'TeeBI-SQL\apt-signer'
$ring = Join-Path $root 'gnupg'
$secret = Join-Path $root 'passphrase.dpapi'
$gpg = (Get-Command gpg.exe -ErrorAction SilentlyContinue).Source
if (!$gpg) { $gpg = "$env:LOCALAPPDATA\Atlassian\SourceTree\git_local\usr\bin\gpg.exe" }
if (!(Test-Path -LiteralPath $gpg)) { throw 'Install GnuPG first' }
$cygpath = Join-Path (Split-Path $gpg) 'cygpath.exe'
$homePath = if (Test-Path $cygpath) { & $cygpath -u $ring } else { $ring }
$common = @('--homedir', $homePath, '--batch', '--no-tty')
function Invoke-AptSigning {
    param([string[]]$Options)
    $protected = Get-Content -LiteralPath $secret | ConvertTo-SecureString
    try {
        [Net.NetworkCredential]::new('', $protected).Password |
            & $gpg @common --pinentry-mode loopback --passphrase-fd 0 @Options
        if ($LASTEXITCODE) { throw 'GPG signing operation failed' }
    } finally { $protected.Dispose() }
}
if ($Initialize -and !(Test-Path $secret)) {
    if (Test-Path $root) { throw 'Signing directory already exists' }
    New-Item -ItemType Directory -Path $ring | Out-Null
    $value = [Convert]::ToBase64String([Security.Cryptography.RandomNumberGenerator]::GetBytes(48))
    ConvertTo-SecureString $value -AsPlainText -Force | ConvertFrom-SecureString |
        Set-Content -LiteralPath $secret -Encoding ascii
    Remove-Variable value
}
if (!(Test-Path $secret)) { throw 'Missing local signing configuration' }
if ($Initialize) {
    $existing = @(& $gpg @common --with-colons --list-secret-keys)
    if ($LASTEXITCODE -or ($existing -match '^sec:')) { throw 'Cannot initialize existing keyring' }
    Invoke-AptSigning @('--quick-generate-key','TeeBI-SQL APT Release','rsa3072','sign','3y')
}
$keys = @(& $gpg @common --with-colons --list-secret-keys | Where-Object { $_ -like 'fpr:*' })
if ($LASTEXITCODE -or $keys.Count -ne 1) { throw 'Expected one dedicated signing key' }
$key = $keys[0].Split(':')[9]
Write-Output "Public signing fingerprint $key"
Push-Location $repo
try {
    & $gpg @common --yes --output teebi-sql.gpg --export $key
    if ($LASTEXITCODE -or !(Get-Item teebi-sql.gpg).Length) { throw 'Export failed' }
    Invoke-AptSigning @('--yes','--local-user',$key,'--output','InRelease','--clearsign','Release')
    Invoke-AptSigning @('--yes','--local-user',$key,'--output','Release.gpg','--armor','--detach-sign','Release')
    & $gpg @common --verify InRelease
    if ($LASTEXITCODE) { throw 'Invalid InRelease' }
    & $gpg @common --verify Release.gpg Release
    if ($LASTEXITCODE) { throw 'Invalid detached signature' }
} finally { Pop-Location }
