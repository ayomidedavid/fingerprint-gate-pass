#!/usr/bin/env python3
"""
Diagnostic tool for DigitalPersona fingerprint scanner SDK.
Tests DLL loading, driver status, and available functions.
"""
import ctypes
import os
import sys
import subprocess
from pathlib import Path


def print_header(title):
    """Print a formatted header."""
    print(f"\n{'=' * 70}")
    print(f"  {title}")
    print(f"{'=' * 70}\n")


def test_dll_loading():
    """Test loading DigitalPersona DLLs."""
    print_header("DLL LOADING TEST")
    
    dll_files = [
        ("dpD00701x64.dll", "Device Control (64-bit)"),
        ("dpI00701x64.dll", "Imaging (64-bit)"),
        ("dpdevctlx64.dll", "Device Control Utilities (64-bit)"),
        ("dpdevdatx64.dll", "Device Data (64-bit)"),
    ]
    
    results = {}
    for dll_name, description in dll_files:
        dll_path = os.path.join(os.path.dirname(__file__), "..", dll_name)
        try:
            dll = ctypes.CDLL(dll_path)
            print(f"✓ {dll_name:25} ({description})")
            print(f"  → Loaded from: {dll_path}")
            results[dll_name] = dll
        except OSError as e:
            print(f"✗ {dll_name:25} ({description})")
            print(f"  → Error: {e}")
            results[dll_name] = None
    
    return results


def test_dll_exports(dll_dict):
    """List available functions/exports from loaded DLLs."""
    print_header("AVAILABLE EXPORTS")
    
    for dll_name, dll in dll_dict.items():
        if dll is None:
            continue
        
        print(f"\n{dll_name}:")
        print("-" * 70)
        
        try:
            # Get exports - this is basic introspection
            exports = [attr for attr in dir(dll) if not attr.startswith('_')]
            
            if exports:
                print(f"  Found {len(exports)} items\n")
                for export in sorted(exports)[:20]:  # Show first 20
                    print(f"    - {export}")
                if len(exports) > 20:
                    print(f"    ... and {len(exports) - 20} more")
            else:
                print("  (No public exports found)")
        except Exception as e:
            print(f"  Error inspecting exports: {e}")


def test_driver_status():
    """Check if DigitalPersona drivers are installed."""
    print_header("DRIVER STATUS")
    
    drivers = [
        ("dpK00701", "DigitalPersona USB Device (Kernel)"),
        ("usbdpfp", "USB DigitalPersona Fingerprint"),
    ]
    
    for driver_name, description in drivers:
        try:
            result = subprocess.run(
                ["Get-Service", driver_name, "-ErrorAction", "SilentlyContinue"],
                capture_output=True,
                text=True,
                shell=True
            )
            if "Running" in result.stdout:
                print(f"✓ {driver_name:20} - {description} (RUNNING)")
            elif "Stopped" in result.stdout:
                print(f"⊙ {driver_name:20} - {description} (STOPPED)")
            else:
                print(f"? {driver_name:20} - {description} (STATUS UNKNOWN)")
        except Exception as e:
            print(f"? {driver_name:20} - Error checking status: {e}")


def test_usb_devices():
    """List USB devices that might be DigitalPersona scanners."""
    print_header("USB DEVICE SCAN")
    
    try:
        result = subprocess.run(
            ["wmic", "logicaldisk", "get", "name"],
            capture_output=True,
            text=True,
            timeout=5
        )
        print("System can access WMI")
        
        # Try to find USB devices
        result = subprocess.run(
            ["wmic", "path", "win32_pnpentity", "get", "name,deviceid", "/format:list"],
            capture_output=True,
            text=True,
            timeout=5
        )
        
        if "DigitalPersona" in result.stdout or "USB" in result.stdout:
            print("\nUSB/Device entries:")
            for line in result.stdout.split('\n'):
                if 'Persona' in line or 'Fingerprint' in line or 'USB' in line:
                    print(f"  {line}")
        else:
            print("No DigitalPersona/Fingerprint devices detected via WMI")
    except Exception as e:
        print(f"Could not query USB devices: {e}")


def test_registry():
    """Check DigitalPersona registry settings."""
    print_header("REGISTRY SETTINGS")
    
    reg_paths = [
        r"HKLM:\SOFTWARE\DigitalPersona",
        r"HKLM:\SOFTWARE\Wow6432Node\DigitalPersona",
        r"HKLM:\SYSTEM\CurrentControlSet\Services\dpK00701",
    ]
    
    for reg_path in reg_paths:
        try:
            result = subprocess.run(
                ["PowerShell", "-Command", f"Get-Item -Path '{reg_path}' -ErrorAction SilentlyContinue"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0 and result.stdout.strip():
                print(f"✓ Found: {reg_path}")
            else:
                print(f"✗ Not found: {reg_path}")
        except Exception as e:
            print(f"? Error checking {reg_path}: {e}")


def main():
    print("=" * 70)
    print("  DIGITALPERSONA SDK DIAGNOSTIC TOOL")
    print("=" * 70)
    
    # Run tests
    dll_results = test_dll_loading()
    test_dll_exports(dll_results)
    test_driver_status()
    test_usb_devices()
    test_registry()
    
    print_header("SUMMARY")
    
    loaded_dlls = sum(1 for dll in dll_results.values() if dll is not None)
    print(f"✓ Successfully loaded {loaded_dlls}/{len(dll_results)} DigitalPersona DLLs")
    
    if loaded_dlls == 0:
        print("\n⚠ WARNING: Could not load any DigitalPersona DLLs")
        print("  Possible issues:")
        print("  1. DLLs are not in the correct path")
        print("  2. Dependencies are missing (msvcrt, etc.)")
        print("  3. Driver is not properly installed")
        print("  4. Wrong architecture (32-bit vs 64-bit)")
    
    print("\n" + "=" * 70 + "\n")


if __name__ == '__main__':
    main()
