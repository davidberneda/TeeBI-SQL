param([string]$TeeBI = (Join-Path $PSScriptRoot '..\..\BI'),
      [ValidateSet('Win32','Win64')][string[]]$Platforms = @('Win32','Win64'))

$ErrorActionPreference = 'Stop'
$sources = (Resolve-Path (Join-Path $TeeBI 'sources')).Path
Push-Location (Split-Path $PSScriptRoot -Parent)
try {
    foreach ($platform in $Platforms) {
        $compiler = if ($platform -eq 'Win32') { 'dcc32' } else { 'dcc64' }
        $out = "build\$platform"
        New-Item -ItemType Directory -Force $out | Out-Null
        & $compiler -Q -B -DRELEASE '-$O+' '-$C-' '-$D-' '-$L-' '-$R-' '-$Q-' `
            '-NSSystem;Winapi;System.Win;Data;Xml;Data.Win;Web;Soap;Datasnap' `
            "-U$sources" "-N0$out" "-E$out" TeeBISQL.dpr
        if ($LASTEXITCODE) { throw "$platform Release build failed" }
    }
} finally {
    Pop-Location
}
