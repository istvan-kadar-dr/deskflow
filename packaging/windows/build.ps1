# Build Deskflow for Windows.
#   build.ps1                     build dist\Deskflow\Deskflow.exe and check it starts
#   build.ps1 -Out DIR            also write DIR\Deskflow-<version>-Windows-x64.zip (portable)
#   build.ps1 -Out DIR -Installer also write DIR\Deskflow-<version>-Windows-Setup.exe (needs Inno Setup 6)
param([string]$Out = "", [switch]$Installer)
$ErrorActionPreference = "Stop"
$Here = $PSScriptRoot
$Root = (Resolve-Path "$Here\..\..").Path
$Work = Join-Path $Root "build\windows"
$Venv = Join-Path $Work "venv"
$Dist = Join-Path $Root "dist"

New-Item -ItemType Directory -Force -Path $Work | Out-Null
if (-not (Test-Path "$Venv\Scripts\python.exe")) { python -m venv $Venv }
$Py = "$Venv\Scripts\python.exe"
& $Py -m pip install -q --disable-pip-version-check -r "$Root\requirements.txt" pyinstaller pillow
if ($LASTEXITCODE) { throw "pip install failed" }

$Version = (Select-String -Path "$Root\deskflow\__init__.py" -Pattern '^__version__ = "(.*)"').Matches[0].Groups[1].Value
$env:DESKFLOW_ICO = Join-Path $Work "Deskflow.ico"
& $Py "$Here\make_ico.py" $env:DESKFLOW_ICO
if ($LASTEXITCODE) { throw "icon failed" }

# Version details shown in the file's Properties and in Task Manager
$v = ($Version.Split(".") + @("0", "0", "0"))[0..3] -join ", "
$env:DESKFLOW_VERSION_FILE = Join-Path $Work "version.txt"
@"
VSVersionInfo(
  ffi=FixedFileInfo(filevers=($v), prodvers=($v)),
  kids=[StringFileInfo([StringTable('040904B0', [
    StringStruct('CompanyName', 'Deskflow'),
    StringStruct('FileDescription', 'Deskflow'),
    StringStruct('FileVersion', '$Version'),
    StringStruct('ProductName', 'Deskflow'),
    StringStruct('ProductVersion', '$Version'),
    StringStruct('OriginalFilename', 'Deskflow.exe'),
    StringStruct('LegalCopyright', 'GPL-3.0')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])]
)
"@ | Set-Content -Encoding ascii $env:DESKFLOW_VERSION_FILE

& $Py -m PyInstaller --noconfirm --clean --log-level WARN --workpath "$Work\pyi" --distpath $Dist "$Here\Deskflow.spec"
if ($LASTEXITCODE) { throw "PyInstaller failed" }
$Exe = Join-Path $Dist "Deskflow\Deskflow.exe"

# Qt parts that come along with plugins but a widgets tray app never uses (about 35 MB)
$Qt = Join-Path $Dist "Deskflow\_internal\PySide6"
foreach ($f in "opengl32sw.dll", "Qt6Quick.dll", "Qt6Qml.dll", "Qt6QmlModels.dll", "Qt6QmlMeta.dll",
               "Qt6QmlWorkerScript.dll", "Qt6Pdf.dll", "plugins\imageformats\qpdf.dll") {
    Remove-Item -Force -ErrorAction SilentlyContinue (Join-Path $Qt $f)
}

# A windowed exe has no console: wait for it and check the exit code.
$env:QT_QPA_PLATFORM = "offscreen"
$p = Start-Process -FilePath $Exe -ArgumentList "--self-test" -Wait -PassThru
Remove-Item Env:QT_QPA_PLATFORM
if ($p.ExitCode -ne 0) { throw "Self-test failed (exit code $($p.ExitCode)); see %APPDATA%\Deskflow\crash.log" }
Write-Host "Built $Exe ($Version), self-test OK"

if ($Out) {
    New-Item -ItemType Directory -Force -Path $Out | Out-Null
    $Out = (Resolve-Path $Out).Path
    $Zip = Join-Path $Out "Deskflow-$Version-Windows-x64.zip"
    Compress-Archive -Path (Join-Path $Dist "Deskflow") -DestinationPath $Zip -Force
    Write-Host "Built $Zip"
    if ($Installer) {
        $Iscc = @("${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
                  "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
        if (-not $Iscc) { throw "Inno Setup 6 not found (ISCC.exe)" }
        & $Iscc /Q "/DAppVersion=$Version" "/DSourceDir=$Dist\Deskflow" "/DOutputDir=$Out" "/DIconFile=$env:DESKFLOW_ICO" `
            "/DLicenseFile=$Root\LICENSE" "$Here\Deskflow.iss"
        if ($LASTEXITCODE) { throw "Inno Setup failed" }
        Write-Host "Built $(Join-Path $Out "Deskflow-$Version-Windows-Setup.exe")"
    }
}
