param(
    [string]$TeeBI = (Join-Path $PSScriptRoot '..\..\BI'),
    [ValidateSet('linux64','osx64','osxarm64','android','android64','iosdevice64','iossimarm64')]
    [string[]]$Platforms = @('linux64','osx64','osxarm64','android','android64'),
    [string]$SDKs = "$env:USERPROFILE\Documents\Embarcadero\Studio\SDKs",
    [string]$LinuxSDK = "$SDKs\ubuntu26.04.sdk",
    [string]$MacSDK = "$SDKs\MacOSX13.3.sdk",
    [string]$MacVersion = '13.3',
    [string]$NDK = "$env:PUBLIC\Documents\Embarcadero\Studio\37.0\CatalogRepository\AndroidSDK-37.0.60952.8797\ndk\27.1.12297006",
    [string]$DeviceSDK,
    [string]$SimulatorSDK
)

$ErrorActionPreference = 'Stop'
$sources = (Resolve-Path (Join-Path $TeeBI 'sources')).Path
$lib = Join-Path (Split-Path (Get-Command dcc64).Source) '..\lib'
Push-Location (Split-Path $PSScriptRoot -Parent)
try {
    foreach ($target in $Platforms) {
        $out = "build\$target"
        New-Item -ItemType Directory -Force $out | Out-Null
        $rtl = (Resolve-Path "$lib\$target\release").Path
        $compiler = "dcc$target"
        $options = @()
        $extension = 'dylib'
        switch -Wildcard ($target) {
            'linux64' {
                $options += @('-$R-', '-$Q-', '-DTEEBI_VERIFY_RELEASE')
                $extension = 'so'
                $arch = 'x86_64-linux-gnu'
                $gcc = Get-ChildItem "$LinuxSDK\usr\lib\gcc\$arch" -Directory |
                    Sort-Object Name -Descending | Select-Object -First 1
                $options += @("--syslibroot:$LinuxSDK",
                    "--libpath:$LinuxSDK\usr\lib\$arch;$LinuxSDK\lib\$arch;$($gcc.FullName)")
            }
            'osx*' {
                $options = @("--syslibroot:$MacSDK", "--sdk-version:$MacVersion")
            }
            'android*' {
                $extension = 'so'
                $tools = "$NDK\toolchains\llvm\prebuilt\windows-x86_64"
                $runtime = "$tools\lib\clang\18\lib\linux"
                if ($target -eq 'android64') {
                    $compiler = 'dccaarm64'
                    $arch = 'aarch64-linux-android'
                    $cpu = 'aarch64'
                } else {
                    $compiler = 'dccaarm'
                    $arch = 'arm-linux-androideabi'
                    $cpu = 'arm'
                }
                $dir = "$tools\sysroot\usr\lib\$arch"
                $options = @("--linker:$tools\bin\ld.lld.exe",
                    "--libpath:$dir\24;$dir;$runtime",
                    "--linker-option:--defsym=teebi_start_rtl=_ZN8Teebisql14initializationEv",
                    "--linker-option:$runtime\libclang_rt.builtins-$cpu-android.a")
            }
            'ios*' {
                if ($target -eq 'iosdevice64') {
                    $compiler = 'dcciosarm64'
                    $sdk = $DeviceSDK
                } else {
                    $sdk = $SimulatorSDK
                }
                if (!$sdk) { throw "Supply the imported iOS SDK for $target" }
                $options = @("--syslibroot:$sdk")
            }
        }
        Write-Host "Building $target"
        & $compiler -Q -B -DRELEASE '-$O+' '-$C-' '-$D-' '-$L-' `
            '-NSSystem;Data;Xml;Web;Soap;Posix;Macapi;Androidapi;iOSapi' `
            "-U$sources" "-N0$out" "-E$out" "-O$rtl" "--libpath:$rtl" @options TeeBISQL.dpr
        if ($LASTEXITCODE -or !(Test-Path "$out\libTeeBISQL.$extension")) {
            throw "$target build failed"
        }
    }
} finally {
    Pop-Location
}
