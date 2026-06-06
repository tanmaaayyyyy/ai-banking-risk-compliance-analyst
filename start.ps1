# AI Banking Risk & Compliance Analyst — Windows Startup Script
# Run from project root: .\start.ps1

param(
    [switch]$SkipInstall,
    [switch]$BackendOnly,
    [switch]$FrontendOnly
)

$ErrorActionPreference = "Stop"

Write-Host "`n=== AI Banking Risk & Compliance Analyst ===" -ForegroundColor Cyan
Write-Host "Starting services...`n"

# Check .env exists
if (-not (Test-Path ".env")) {
    Write-Host "[WARN] .env not found. Copying from .env.example..." -ForegroundColor Yellow
    Copy-Item ".env.example" ".env"
    Write-Host "[WARN] Please edit .env and add your OPENAI_API_KEY, then re-run." -ForegroundColor Red
    exit 1
}

# Check OPENAI_API_KEY is set
$envContent = Get-Content ".env" -Raw
if ($envContent -match "OPENAI_API_KEY=sk-\.\.\." -or $envContent -notmatch "OPENAI_API_KEY=sk-") {
    Write-Host "[ERROR] OPENAI_API_KEY is not set in .env. Please add your OpenAI API key." -ForegroundColor Red
    exit 1
}

if (-not $SkipInstall -and -not $FrontendOnly) {
    Write-Host "[1/3] Installing Python dependencies..." -ForegroundColor Green
    Push-Location backend
    pip install -r requirements.txt --quiet
    Pop-Location
}

if (-not $SkipInstall -and -not $BackendOnly) {
    Write-Host "[2/3] Installing frontend dependencies..." -ForegroundColor Green
    Push-Location frontend
    npm install --silent
    Pop-Location
}

Write-Host "[3/3] Seeding knowledge base with sample documents..." -ForegroundColor Green
$env:PYTHONPATH = "."
python -c "
import asyncio, sys
sys.path.insert(0, '.')
from backend.rag.ingestion import ingest_document
import os

docs = [
    ('sample_documents/rbi_kyc_guidelines.txt', 'regulation', 'RBI KYC Guidelines 2016'),
    ('sample_documents/loan_policy.txt', 'policy', 'Internal Loan Policy v3.2'),
    ('sample_documents/aml_policy.txt', 'aml', 'AML CFT Policy v2.1'),
]

async def seed():
    for path, doc_type, name in docs:
        if os.path.exists(path):
            n = await ingest_document(path, doc_type, name)
            print(f'  Ingested: {name} ({n} chunks)')
        else:
            print(f'  Skipped (not found): {path}')

asyncio.run(seed())
" 2>&1

if (-not $FrontendOnly) {
    Write-Host "`nStarting FastAPI backend on http://localhost:8000 ..." -ForegroundColor Green
    $backendJob = Start-Job -ScriptBlock {
        Set-Location $using:PWD
        $env:PYTHONPATH = "."
        python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
    }
}

if (-not $BackendOnly) {
    Write-Host "Starting React frontend on http://localhost:5173 ..." -ForegroundColor Green
    $frontendJob = Start-Job -ScriptBlock {
        Set-Location "$using:PWD\frontend"
        npm run dev
    }
}

Write-Host "`n✓ All services started!" -ForegroundColor Green
Write-Host "  Backend:  http://localhost:8000" -ForegroundColor Cyan
Write-Host "  API Docs: http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host "  Frontend: http://localhost:5173" -ForegroundColor Cyan
Write-Host "`nPress Ctrl+C to stop all services`n"

try {
    while ($true) {
        Start-Sleep -Seconds 5
        # Print any job output
        if ($backendJob) { Receive-Job $backendJob -ErrorAction SilentlyContinue }
        if ($frontendJob) { Receive-Job $frontendJob -ErrorAction SilentlyContinue }
    }
} finally {
    if ($backendJob)  { Stop-Job $backendJob;  Remove-Job $backendJob }
    if ($frontendJob) { Stop-Job $frontendJob; Remove-Job $frontendJob }
    Write-Host "`nServices stopped." -ForegroundColor Yellow
}
