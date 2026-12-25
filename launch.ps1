$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$projectPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $projectPython)) {
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Could not create Python environment.' }
    & $projectPython -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'Could not install dependencies.' }
}
if (-not (Test-Path -LiteralPath 'artifacts\metadata.json')) {
    & $projectPython run_pipeline.py
    if ($LASTEXITCODE -ne 0) { throw 'Pipeline failed. Check the dataset and dependencies.' }
}
& $projectPython -m streamlit run app.py
