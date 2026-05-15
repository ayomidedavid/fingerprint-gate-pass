import os
import ctypes
import base64
import time

class FTRSCAN_IMAGE_SIZE(ctypes.Structure):
    _fields_ = [
        ("nWidth", ctypes.c_int),
        ("nHeight", ctypes.c_int),
        ("nImageSize", ctypes.c_int)
    ]

class FutronicSDK:
    def __init__(self):
        self.dll = None
        self.device = None
        self.is_loaded = False
        self._load_dll()

    def _load_dll(self):
        # Look for the DLL in the known location
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        dll_path = os.path.join(base_dir, 'ScanAPI_for_RD_1781', 'ftrScanAPI_dlls', 'x64', 'ftrScanAPI.dll')
        
        if not os.path.exists(dll_path):
            print(f"[Futronic] DLL not found at: {dll_path}")
            return False

        try:
            self.dll = ctypes.CDLL(dll_path)
            
            # Setup function signatures
            self.dll.ftrScanOpenDevice.restype = ctypes.c_void_p
            
            self.dll.ftrScanGetImageSize.argtypes = [ctypes.c_void_p, ctypes.POINTER(FTRSCAN_IMAGE_SIZE)]
            self.dll.ftrScanGetImageSize.restype = ctypes.c_bool
            
            self.dll.ftrScanGetImage.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p]
            self.dll.ftrScanGetImage.restype = ctypes.c_bool
            
            self.dll.ftrScanCloseDevice.argtypes = [ctypes.c_void_p]
            self.dll.ftrScanCloseDevice.restype = None

            self.is_loaded = True
            print("[Futronic] Successfully loaded ftrScanAPI.dll")
            return True
        except Exception as e:
            print(f"[Futronic] Failed to load DLL: {e}")
            return False

    def capture_image(self, timeout_ms=5000):
        """
        Open the device, wait for a finger, capture the image, and close the device.
        Returns base64 encoded PNG string.
        """
        if not self.is_loaded:
            return False, "Futronic DLL not loaded."

        self.device = self.dll.ftrScanOpenDevice()
        if not self.device:
            return False, "Could not open Futronic device. Is it connected?"

        try:
            # Get Image Size
            img_size = FTRSCAN_IMAGE_SIZE()
            if not self.dll.ftrScanGetImageSize(self.device, ctypes.byref(img_size)):
                return False, "Failed to get image size from scanner."
            
            width = img_size.nWidth
            height = img_size.nHeight
            size = img_size.nImageSize

            print(f"[Futronic] Waiting for finger... (Timeout: {timeout_ms}ms)")
            start_time = time.time() * 1000
            
            # Create a buffer for the image
            buffer = ctypes.create_string_buffer(size)
            
            captured = False
            while (time.time() * 1000) - start_time < timeout_ms:
                # 4 in the FTR_OPTIONS means FTR_OPTIONS_CHECK_FAKE_REPLICA or similar, usually pass 4 for getting the image
                # actually 0 or 4 or 8. Wait, standard is passing 4 (FTR_OPTIONS_DETECT_FAKE_FINGER) or 0 (no options)
                if self.dll.ftrScanGetImage(self.device, 4, buffer):
                    captured = True
                    break
                time.sleep(0.1)

            if not captured:
                return False, "Timeout waiting for fingerprint."

            # Convert raw byte array to base64 PNG using cv2 to save it
            import cv2
            import numpy as np
            
            # The buffer is an 8-bit grayscale raw image array
            np_arr = np.frombuffer(buffer.raw, dtype=np.uint8).reshape((height, width))
            
            # Encode as PNG
            success, encoded_img = cv2.imencode('.png', np_arr)
            if not success:
                return False, "Failed to encode captured image."

            img_b64 = base64.b64encode(encoded_img.tobytes()).decode('utf-8')
            return True, {
                'image_b64': img_b64,
                'width': width,
                'height': height,
                'source': 'Futronic'
            }

        except Exception as e:
            return False, str(e)
        finally:
            self.dll.ftrScanCloseDevice(self.device)
            self.device = None
