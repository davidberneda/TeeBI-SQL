# Run from the repository root. Tag names keep successive builds separate.
param(
  [Parameter(Mandatory)][ValidatePattern('^[a-zA-Z0-9_-]+$')][string]$Tag,
  [ValidateSet('d64','d32','f64','f32')][string[]]$Targets=@('d64','d32','f64','f32'),
  [string]$Sources='..\BI\sources',
  [string]$Fpc64='ppcx64.exe',
  [string]$Fpc32='ppc386.exe',
  [string]$Fpc32Units='',
  [switch]$Assembly
)
$ErrorActionPreference='Stop'
foreach ($target in $Targets) {
  $arch=$target.Substring(1)
  $out="build\measure\$Tag\$target"
  $src=(Resolve-Path $Sources).Path
  New-Item -ItemType Directory -Force $out | Out-Null
  $log="$out\build.log"
  if ($target.StartsWith('d')) {
    $argsD=@('-Q','-B','-DRELEASE;TEEBI_VERIFY_RELEASE','-$O+','-$C-','-$D-','-$L-','-$R-','-$Q-','-NSSystem;Winapi;System.Win;Data;Xml;Data.Win;Web;Soap;Datasnap',"-U$src","-I$src","-N0$out","-E$out")
    & "dcc$arch" @argsD TeeBISQL.dpr > $log
    if ($LASTEXITCODE) { Get-Content $log -Tail 6; throw $target }
    & "dcc$arch" @argsD benchmarks/IndexBench.dpr >> $log
  } else {
    $opts=@('-B','-Mdelphi','-O3','-Xs','-g-','-Sa-','-Cr-','-Co-','-dRELEASE','-dTEEBI_HEADLESS','-dTEEBI_VERIFY_RELEASE',"-Fu$src","-Fi$src","-FU$out","-FE$out")
    if ($Assembly) { $opts+=@('-al','-Xm') }
    if ($arch -eq '32') {
      if ($Fpc32Units) { $opts+=@('-n',"-Fu$Fpc32Units\*") }
      & $Fpc32 @opts TeeBISQL.dpr > $log
    } else {
      & $Fpc64 @opts TeeBISQL.dpr > $log
    }
  }
  if ($LASTEXITCODE) {Get-Content $log -Tail 8;throw $target}
  Write-Output "$target OK"
}
