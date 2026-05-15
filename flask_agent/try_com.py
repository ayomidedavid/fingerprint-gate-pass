#!/usr/bin/env python3
"""
Try to use DigitalPersona SDK as a COM object (ActiveX).
"""
import sys
import os

try:
    import comtypes.client
    print("✓ comtypes available")

    # Try DigitalPersona ProgIDs
    print("\n[1] Attempting to create DigitalPersona COM objects...")
    progids = [
        'DPFP.Global',
        'DPFP.Capture',
        'DPFP.Template',
        'DPFP.Verification',
        'DPFP.Identification',
        'DPFP.Sample',
        'DPFP.FeatureSet',
        'DigitalPersona.Fingerprint',
        'DigitalPersona.Scanner',
        'DigitalPersona.UareU',
        'DigitalPersona.UareU.4500',
        'DPFP.UareU',
        'DPFP.UareU.4500',
        'DPFP.UareU.Global',
        'DPFP.UareU.Capture',
        'DPFP.UareU.Template',
        'DPFP.UareU.Verification',
        'DPFP.UareU.Identification',
    ]

    for progid in progids:
        try:
            print(f"  Trying {progid}...", end=' ')
            obj = comtypes.client.CreateObject(progid)
            print(f"✓ SUCCESS!")

            # List available methods
            print(f"    Available methods for {progid}:")
            methods = [attr for attr in dir(obj) if not attr.startswith('_')]
            for method in sorted(methods)[:10]:  # Show first 10
                print(f"      {method}")
            if len(methods) > 10:
                print(f"      ... and {len(methods)-10} more")
            print()
            break
        except Exception as e:
            print("✗")

    # Try ftrScanAPI ProgIDs
    print("\n[2] Attempting to create ftrScanAPI COM objects...")
    ftr_progids = [
        'FTRScanAPI.FtrScanCom',
        'FTRScanAPI.Scanner',
        'FtrScan.Scanner',
        'FTRScan',
        'FtrScanAPI',
    ]

    for progid in ftr_progids:
        try:
            print(f"  Trying {progid}...", end=' ')
            obj = comtypes.client.CreateObject(progid)
            print(f"✓ SUCCESS!")

            # List available methods
            print(f"    Available methods for {progid}:")
            methods = [attr for attr in dir(obj) if not attr.startswith('_')]
            for method in sorted(methods)[:10]:  # Show first 10
                print(f"      {method}")
            if len(methods) > 10:
                print(f"      ... and {len(methods)-10} more")
            print()
            break
        except Exception as e:
            print("✗")

except ImportError:
    print("✗ comtypes not installed")
    print("  Install with: pip install comtypes")
    sys.exit(1)
