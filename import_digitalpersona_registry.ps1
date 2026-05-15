#!/usr/bin/env powershell
"""
Import DigitalPersona registry settings
Run this as Administrator
"""

# Check if running as Administrator
$isAdmin = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole] "Administrator")

if (-not $isAdmin) {
    Write-Host "ERROR: This script must be run as Administrator" -ForegroundColor Red
    Write-Host "Please right-click PowerShell and select 'Run as Administrator'" -ForegroundColor Yellow
    exit 1
}

Write-Host "Importing DigitalPersona Registry Settings..." -ForegroundColor Cyan

# Path to the registry file
$regFile = "DigitalPersona_Registry.reg"

if (-not (Test-Path $regFile)) {
    Write-Host "ERROR: $regFile not found" -ForegroundColor Red
    exit 1
}

# Import the registry file
try {
    reg import $regFile
    Write-Host "✓ Registry settings imported successfully" -ForegroundColor Green
} catch {
    Write-Host "✗ Failed to import registry: $_" -ForegroundColor Red
    exit 1
}

# Verify the entries were created
Write-Host "`nVerifying registry entries..." -ForegroundColor Cyan

$regPaths = @(
    "HKLM:\SOFTWARE\DigitalPersona",
    "HKLM:\SOFTWARE\Wow6432Node\DigitalPersona",
    "HKLM:\SYSTEM\CurrentControlSet\Services\dpK00701"
)

foreach ($path in $regPaths) {
    if (Test-Path $path) {
        Write-Host "✓ Found: $path" -ForegroundColor Green
        Get-ItemProperty $path | Format-Table -AutoSize
    } else {
        Write-Host "✗ Not found: $path" -ForegroundColor Yellow
    }
}

Write-Host "`nRegistry import complete!" -ForegroundColor Green
