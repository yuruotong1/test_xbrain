Param(
    [switch]$OneFile = $false,
    [switch]$WithBrowsers = $false,
    [string]$OutDir = "build"
)

# Ensure pyinstaller installed
pip show pyinstaller > $null 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "[STEP] Installing PyInstaller..."
    pip install pyinstaller
}

$name = "xbrain-tests"
$rootOut = Join-Path -Path $PWD -ChildPath $OutDir
$distDir = Join-Path -Path $rootOut -ChildPath "dist"
$workDir = Join-Path -Path $rootOut -ChildPath "work"

# Clean output folders
if (Test-Path $rootOut) {
    Write-Host "[STEP] Cleaning output folder: $rootOut"
    Remove-Item -Recurse -Force $rootOut
}

# Remove old spec to avoid conflicts
$specPath = Join-Path -Path $PWD -ChildPath ("$name.spec")
if (Test-Path $specPath) {
    Write-Host "[STEP] Removing old spec: $specPath"
    Remove-Item -Force $specPath
}

$common = @(
    "--name", $name,
    "--hidden-import", "pytest",
    "--hidden-import", "pytest_playwright",
    "--hidden-import", "allure",
    "--hidden-import", "allure_commons",
    "--hidden-import", "allure_pytest",
    "--hidden-import", "playwright",
    "--hidden-import", "playwright.sync_api",
    "--add-data", "tests;tests",
    "--add-data", "resource;resource",
    "--add-data", "pytest.ini;."
    "--distpath", $distDir,
    "--workpath", $workDir
)

if ($WithBrowsers -and (Test-Path -Path "browsers")) {
    $common += @("--add-data", "browsers;browsers")
}

if ($OneFile) {
    $args = $common + @("--onefile")
} else {
    $args = $common + @("--onedir")
}

Write-Host "[STEP] Building to $distDir ..."
& pyinstaller @args run_tests.py

if ($LASTEXITCODE -eq 0) {
    Write-Host "[OK] Build done. Output at $distDir\\$name or $distDir\\$name.exe"
} else {
    Write-Host "[ERR] Build failed."
    exit 1
}


