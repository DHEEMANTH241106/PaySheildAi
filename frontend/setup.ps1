param(
  [switch]$Start
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "==> Checking Node.js..." -ForegroundColor Cyan
node -v

Write-Host "==> Installing dependencies..." -ForegroundColor Cyan
npm.cmd install

Write-Host "==> Running automated test suite (Vitest)..." -ForegroundColor Cyan
npm.cmd test

Write-Host "==> Building production bundle..." -ForegroundColor Cyan
npm.cmd run build

Write-Host "==> PayShield AI Frontend setup complete!" -ForegroundColor Green

if ($Start) {
  Write-Host "==> Starting Vite dev server (--host)..." -ForegroundColor Cyan
  npm.cmd run dev
}
