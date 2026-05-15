#!/usr/bin/env python3
"""Quick test of the SDK wrapper in mock mode."""
from sdk_wrapper import sdk_status, capture_data

print("Testing SDK wrapper...")
print()

# Test status
status, msg = sdk_status()
print(f"SDK Status: {status}")
print(f"Message: {msg}")
print()

# Test capture
try:
    data = capture_data()
    print("✓ Capture successful!")
    print(f"  Template length: {len(data['template'])}")
    print(f"  Template preview: {data['template'][:50]}...")
except Exception as e:
    print(f"✗ Capture failed: {e}")
