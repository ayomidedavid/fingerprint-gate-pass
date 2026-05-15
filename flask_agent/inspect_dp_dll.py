#!/usr/bin/env python3
"""
Inspect dpD00701x64.dll to see what functions are available.
"""
import ctypes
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
    print("Functions matching 'dp' pattern:")
    print("=" * 60)
    dp_funcs = [e for e in exports if 'dp' in e.lower()]
    for func in sorted(dp_funcs):
        print(f"  {func}")

    if not dp_funcs:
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
    print("Functions matching 'Capture' pattern:")
    print("=" * 60)
    capture_funcs = [e for e in exports if 'capture' in e.lower()]
    for func in sorted(capture_funcs):
        print(f"  {func}")

    if not capture_funcs:
        print("  (none found)")

    print("\n" + "=" * 60)
    print("Functions matching 'Match' pattern:")
    print("=" * 60)
    match_funcs = [e for e in exports if 'match' in e.lower()]
    for func in sorted(match_funcs):
        print(f"  {func}")

    if not match_funcs:
        print("  (none found)")


if __name__ == '__main__':
    dll_path = r'c:\wamp64\www\fingerprint_gate_pass\dpD00701x64.dll'
    get_dll_exports(dll_path)