#!/usr/bin/env python3
"""
Inspect ftrScanAPI.dll to see what functions are available.
"""
import ctypes
from ctypes import wintypes
import sys


def get_dll_exports(dll_path):
    """Get list of exported functions from a DLL."""
    print(f"Inspecting: {dll_path}\n")
    
    try:
        dll = ctypes.CDLL(dll_path)
        print("✓ DLL loaded successfully\n")
    except Exception as e:
        print(f"✗ Failed to load DLL: {e}")
        return
    
    # Get all attributes
    print("Available functions/exports:")
    print("=" * 60)
    
    exports = [attr for attr in dir(dll) if not attr.startswith('_')]
    
    for export in sorted(exports):
        try:
            func = getattr(dll, export)
            print(f"  {export}")
        except:
            pass
    
    print("\n" + "=" * 60)
    print(f"Total exports found: {len(exports)}\n")
    
    # Filter for likely function names
    print("Functions matching 'ftrScan' pattern:")
    print("=" * 60)
    ftr_funcs = [e for e in exports if 'ftr' in e.lower()]
    for func in sorted(ftr_funcs):
        print(f"  {func}")
    
    if not ftr_funcs:
        print("  (none found)")
    
    print("\n" + "=" * 60)
    print("Functions matching 'Open' pattern:")
    print("=" * 60)
    open_funcs = [e for e in exports if 'open' in e.lower()]
    for func in sorted(open_funcs):
        print(f"  {func}")
    
    if not open_funcs:
        print("  (none found)")
    
    print("\n" + "=" * 60)
    print("Functions matching 'Device' pattern:")
    print("=" * 60)
    device_funcs = [e for e in exports if 'device' in e.lower()]
    for func in sorted(device_funcs):
        print(f"  {func}")
    
    if not device_funcs:
        print("  (none found)")


if __name__ == '__main__':
    dll_path = r'..\ScanAPI_for_RD_1781\ftrScanAPI_dlls\x64\ftrScanAPI.dll'
    get_dll_exports(dll_path)
