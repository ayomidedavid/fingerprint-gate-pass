#!/usr/bin/env python3
"""
Inspect DLL functions
"""
import ctypes
import os

dll_path = r'c:\wamp64\www\fingerprint_gate_pass\dpdevctlx64.dll'
print(f"Inspecting: {dll_path}")

try:
    dll = ctypes.CDLL(dll_path)
    print("DLL loaded successfully")
    
    # Common function names to check
    functions_to_check = [
        'dpfpdd_init', 'dpfpdd_open', 'dpfpdd_capture', 'dpfpdd_match', 'dpfpdd_close',
        'ftrScanOpenDevice', 'ftrScanGetImage', 'ftrScanCloseDevice', 'ftrScanGetErrorMessage',
        'FTRScanCapture', 'FTRScanMatchTemplate',
        'ftrScanMatchTemplates', 'ftrScanMatch', 'ftrScanCompare',
        'ftrScanEnroll', 'ftrScanVerify', 'ftrScanIdentify'
    ]
    
    found_functions = []
    for func_name in functions_to_check:
        if hasattr(dll, func_name):
            found_functions.append(func_name)
            print(f"✓ Found: {func_name}")
        else:
            print(f"✗ Missing: {func_name}")
    
    print(f"\nFound {len(found_functions)} out of {len(functions_to_check)} expected functions")
    
except Exception as e:
    print(f"Error loading DLL: {e}")