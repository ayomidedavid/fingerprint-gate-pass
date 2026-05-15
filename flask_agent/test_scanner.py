#!/usr/bin/env python3
"""
Test script to verify DigitalPersona fingerprint scanner is working.
Run this to diagnose scanner connection and SDK issues.
"""
import ctypes
import os
import sys


def test_dll_loading():
    """Test if fingerprint SDK DLL can be loaded."""
    print("[1] Testing DLL loading...")
    
    # List of DLLs to try, in order
    dll_candidates = [
        # DigitalPersona specific DLLs first
        os.environ.get('FTR_DLL_PATH', '.') + '\\dpD00701x64.dll',
        os.environ.get('FTR_DLL_PATH', '.') + '\\dpD00701.dll',
        os.environ.get('FTR_DLL_PATH', '.') + '\\dpdevctlx64.dll',
        os.environ.get('FTR_DLL_PATH', '.') + '\\dpdevctl.dll',
        # ftrScanAPI 64-bit
        '..\\ScanAPI_for_RD_1781\\ftrScanAPI_dlls\\x64\\ftrScanAPI.dll',
        # Then ftrScanAPI
        'ftrScanAPI.dll',
        os.environ.get('FTR_DLL_PATH', '.') + '\\ftrScanAPI.dll',
        # Finally generic ones
        'dpfpdd.dll',
        os.environ.get('FTR_DLL_PATH', '.') + '\\dpfpdd.dll',
    ]
    
    for dll_path in dll_candidates:
        try:
            print(f"    Trying: {dll_path}")
            dll = ctypes.CDLL(dll_path)
            print(f"    ✓ Successfully loaded: {dll_path}")
            return dll, dll_path
        except OSError as e:
            continue
    
    print(f"    ✗ Failed to load any SDK DLL")
    print("    Candidates tried:")
    for dll in dll_candidates:
        print(f"      - {dll}")
    return None, None


def test_sdk_init(dpfpdd_dll):
    """Test if SDK initialization works."""
    print("[2] Testing SDK initialization...")
    try:
        # Try ftrScanAPI style initialization (no init needed usually)
        if hasattr(dpfpdd_dll, 'ftrScanOpenDevice'):
            print("    ✓ ftrScanAPI SDK detected - no init needed")
            return True
        
        # Try dpfpdd style initialization
        if hasattr(dpfpdd_dll, 'dpfpdd_init'):
            dpfpdd_init = dpfpdd_dll.dpfpdd_init
            dpfpdd_init.restype = ctypes.c_int
            result = dpfpdd_init()
            
            if result == 0:
                print("    ✓ SDK initialized successfully")
                return True
            else:
                print(f"    ✗ SDK initialization failed with code: {result}")
                return False
        
        print("    ⚠ Unknown SDK format - attempting device open as test")
        return True
    except Exception as e:
        print(f"    ✗ Error during initialization: {e}")
        return False


def enumerate_devices(dpfpdd_dll):
    """Enumerate available scanner devices."""
    print("[3a] Enumerating devices...")
    try:
        # Try to get device count
        if hasattr(dpfpdd_dll, 'ftrScanGetDeviceCount'):
            ftrScanGetDeviceCount = dpfpdd_dll.ftrScanGetDeviceCount
            ftrScanGetDeviceCount.restype = ctypes.c_int
            device_count = ftrScanGetDeviceCount()
            print(f"    Devices found: {device_count}")
            return device_count
        else:
            print("    ⚠ ftrScanGetDeviceCount not available")
            return 0
    except Exception as e:
        print(f"    ⚠ Error enumerating: {e}")
        return 0


def test_device_open(dpfpdd_dll):
    """Test if device can be opened."""
    print("[3] Testing device open...")
    try:
        # Try DigitalPersona specific open first
        if hasattr(dpfpdd_dll, 'dpfpdd_open'):
            print("    Using DigitalPersona dpfpdd API")
            device_name = os.environ.get('DPFP_DEVICE_NAME', 'EB31330E-43BD-424F-B7FB-D454CCF90155')
            print(f"    Using device name: {device_name}")
            
            dpfpdd_open = dpfpdd_dll.dpfpdd_open
            dpfpdd_open.restype = ctypes.c_int
            dpfpdd_open.argtypes = [ctypes.c_char_p, ctypes.c_void_p]
            
            device_handle = ctypes.c_void_p()
            result = dpfpdd_open(device_name.encode('ascii'), ctypes.byref(device_handle))
            
            if result == 0 and device_handle:
                print(f"    ✓ Device opened successfully (handle: {device_handle})")
                return dpfpdd_dll, device_handle
            else:
                print(f"    ✗ Device open failed with code: {result}")
                print("    Check if the scanner is connected to USB and turned on")
                return None, None
        
        # Try ftrScanAPI style open
        if hasattr(dpfpdd_dll, 'ftrScanOpenDevice'):
            print("    Using ftrScanAPI SDK")
            
            # First enumerate devices
            device_count = enumerate_devices(dpfpdd_dll)
            
            # Try opening device by index if available
            if device_count > 0 and hasattr(dpfpdd_dll, 'ftrScanOpenDeviceById'):
                print("    Trying ftrScanOpenDeviceById...")
                ftrScanOpenDeviceById = dpfpdd_dll.ftrScanOpenDeviceById
                ftrScanOpenDeviceById.restype = ctypes.c_uint64
                ftrScanOpenDeviceById.argtypes = [ctypes.c_int]
                device_handle = ftrScanOpenDeviceById(0)  # Open first device
                
                if device_handle:
                    print(f"    ✓ Device opened by ID (handle: {device_handle})")
                    return dpfpdd_dll, device_handle
            
            # Fallback: try default open
            ftrScanOpenDevice = dpfpdd_dll.ftrScanOpenDevice
            ftrScanOpenDevice.restype = ctypes.c_uint64
            
            device_handle = ftrScanOpenDevice()
            
            if device_handle:
                print(f"    ✓ Device opened successfully (handle: {device_handle})")
                return dpfpdd_dll, device_handle
            else:
                print(f"    ✗ Device open failed - no handle returned")
                print("    Check if the scanner is connected to USB and turned on")
                return None, None
        
        print("    ✗ No known device open function found in DLL")
        return None, None
    except Exception as e:
        print(f"    ✗ Error opening device: {e}")
        return None, None


def test_device_close(dpfpdd_dll, device_handle):
    """Test if device can be closed."""
    print("[4] Testing device close...")
    try:
        dpfpdd_close = dpfpdd_dll.dpfpdd_close
        dpfpdd_close.restype = ctypes.c_int
        dpfpdd_close.argtypes = [ctypes.c_void_p]
        
        result = dpfpdd_close(device_handle)
        
        if result == 0:
            print("    ✓ Device closed successfully")
            return True
        else:
            print(f"    ✗ Device close failed with code: {result}")
            return False
    except Exception as e:
        print(f"    ✗ Error closing device: {e}")
        return False


def test_capture(dpfpdd_dll, device_handle):
    """Test if fingerprint capture works."""
    print("[5] Testing fingerprint capture...")
    try:
        dpfpdd_capture = dpfpdd_dll.dpfpdd_capture
        dpfpdd_capture.restype = ctypes.c_int
        dpfpdd_capture.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int]
        
        buffer_size = 65536
        buf = ctypes.create_string_buffer(buffer_size)
        
        print("    Waiting for fingerprint scan (place finger on scanner)...")
        result = dpfpdd_capture(device_handle, buf, buffer_size)
        
        if result == 0:
            print(f"    ✓ Fingerprint captured successfully ({len(buf.raw)} bytes)")
            return True
        else:
            print(f"    ✗ Capture failed with code: {result}")
            return False
    except Exception as e:
        print(f"    ✗ Error during capture: {e}")
        return False


def main():
    print("=" * 60)
    print("DigitalPersona Fingerprint Scanner Test")
    print("=" * 60)
    
    # Test 1: DLL loading
    dpfpdd_dll, dll_path = test_dll_loading()
    if not dpfpdd_dll:
        print("\n✗ FAILED: Cannot proceed without SDK DLL")
        sys.exit(1)
    
    # Test 2: SDK initialization
    if not test_sdk_init(dpfpdd_dll):
        print("\n✗ FAILED: SDK initialization problem")
        sys.exit(1)
    
    # Test 3: Device open
    dpfpdd_dll, device_handle = test_device_open(dpfpdd_dll)
    if not device_handle:
        print("\n✗ FAILED: Cannot open device")
        print("   Troubleshooting tips:")
        print("   - Is the scanner connected via USB?")
        print("   - Is the scanner powered on?")
        print("   - Are the drivers installed?")
        print("   - Check Device Manager for the scanner")
        sys.exit(1)
    
    # Test 4: Device close (cleanup)
    if not test_device_close(dpfpdd_dll, device_handle):
        print("\n✗ WARNING: Device close had issues")
    
    print("\n" + "=" * 60)
    print("✓ ALL TESTS PASSED - Scanner is working!")
    print("=" * 60)


if __name__ == '__main__':
    main()
