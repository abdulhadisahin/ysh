[CmdletBinding()]
param(
    [string]$PythonPath = "",
    [string]$TclLibrary = "",
    [string]$TkLibrary = "",
    # Skip the full pytest run (25-30 min) when the same commit already passed it.
    [switch]$SkipTests,
    # A failing package probe still produces a ZIP, named ..._UNVERIFIED.zip, for hands-on testing.
    [switch]$ProbeOptional
)
$ErrorActionPreference = "Stop"
$repositoryRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$pytestBaseTemp = Join-Path $repositoryRoot "work\pytest-release-build"
if ($PythonPath) {
    $python = (Resolve-Path -LiteralPath $PythonPath).Path
    $pythonArguments = @()
} else {
    $python = (Get-Command py.exe -ErrorAction Stop).Source
    $pythonArguments = @("-3.14")
}
$oldTcl = $env:TCL_LIBRARY
$oldTk = $env:TK_LIBRARY
$oldProbe = $env:D243_BUILD_PROBE
Push-Location $repositoryRoot
try {
    if ($TclLibrary) { $env:TCL_LIBRARY = (Resolve-Path -LiteralPath $TclLibrary).Path }
    if ($TkLibrary) { $env:TK_LIBRARY = (Resolve-Path -LiteralPath $TkLibrary).Path }
    $env:D243_BUILD_PROBE = "1"
    if ($SkipTests) {
        Write-Warning "Tests skipped (-SkipTests). Use only for a commit whose full test run already passed."
    } else {
        & $python @pythonArguments -m pytest -q
        if ($LASTEXITCODE -ne 0) { throw "Pytest failed; packaging stopped." }
    }
    & $python @pythonArguments -m PyInstaller .\build\ysh.spec --noconfirm --clean --workpath .\build\pyinstaller --distpath .\dist
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed." }
    $distribution = Join-Path $repositoryRoot "dist\D243"
    $executable = Join-Path $distribution "D243.exe"
    if (-not (Test-Path -LiteralPath $executable)) { throw "Expected executable missing: $executable" }
    # A new validation directory retains prior evidence; no recursive cleanup.
    $checkRoot = Join-Path $repositoryRoot ("work\package-check-" + [Guid]::NewGuid().ToString("N"))
    New-Item -ItemType Directory -Path $checkRoot | Out-Null
    Copy-Item -LiteralPath $distribution -Destination $checkRoot -Recurse
    $isolated = Join-Path $checkRoot "D243"
    $probe = Join-Path $repositoryRoot "build\pyinstaller\ysh\D243-package-probe.exe"
    Copy-Item -LiteralPath $probe -Destination $isolated
    $profile = Join-Path $checkRoot "profile"
    $zipName = "D243_V4_Windows_x64.zip"
    Push-Location $isolated
    try {
        & (Join-Path $isolated "D243-package-probe.exe") $profile
        if ($LASTEXITCODE -ne 0) {
            if (-not $ProbeOptional) { throw "Frozen package probe failed; ZIP not created. See $profile" }
            Write-Warning "Package probe FAILED (see $profile). Creating an UNVERIFIED ZIP for manual testing only."
            $zipName = "D243_V4_Windows_x64_UNVERIFIED.zip"
        }
    } finally { Pop-Location }
    # Both Word manuals travel inside the ZIP (user manual + developer guide).
    $manuals = @(
        @{ Name = "KULLANIM_KILAVUZU";   Target = "Kullanim_Kilavuzu.docx" },
        @{ Name = "GELISTIRICI_KILAVUZU"; Target = "Gelistirici_Kilavuzu.docx" }
    )
    foreach ($manual in $manuals) {
        $manualSource = Join-Path $repositoryRoot ("docs\" + $manual.Name + ".docx")
        $markdown = Join-Path $repositoryRoot ("docs\" + $manual.Name + ".md")
        if (Test-Path -LiteralPath $manualSource) {
            # Compare commit times, not file times: a fresh clone gives every file the checkout time.
            $mdTime = (& git -C $repositoryRoot log -1 --format=%ct -- ("docs/" + $manual.Name + ".md")) -as [long]
            $docxTime = (& git -C $repositoryRoot log -1 --format=%ct -- ("docs/" + $manual.Name + ".docx")) -as [long]
            if ($mdTime -and $docxTime -and $mdTime -gt $docxTime) {
                Write-Warning "docs\$($manual.Name).docx is older than the .md file; regenerate it before a release."
            }
            Copy-Item -LiteralPath $manualSource -Destination (Join-Path $distribution $manual.Target) -Force
        } else {
            Write-Warning "docs\$($manual.Name).docx not found; the ZIP will not contain it."
        }
    }
    $zip = Join-Path $repositoryRoot ("dist\" + $zipName)
    Compress-Archive -LiteralPath $distribution -DestinationPath $zip -Force
    Get-FileHash -LiteralPath $zip -Algorithm SHA256
    Write-Host "Release: $zip"
    Write-Host "Manual Windows acceptance of D243.exe is still required."
} finally {
    $env:TCL_LIBRARY = $oldTcl
    $env:TK_LIBRARY = $oldTk
    $env:D243_BUILD_PROBE = $oldProbe
    Pop-Location
}
