import cv2
import numpy as np
import base64

def _decode_image_b64(img_b64):
    """Decode base64 string to OpenCV image (grayscale)."""
    try:
        # Strip data URL prefix if present
        if ',' in img_b64:
            img_b64 = img_b64.split(',', 1)[1]
            
        img_bytes = base64.b64decode(img_b64)
        np_arr = np.frombuffer(img_bytes, np.uint8)
        img = cv2.imdecode(np_arr, cv2.IMREAD_GRAYSCALE)
        return img
    except Exception as e:
        print(f"[Matcher] Error decoding image: {e}")
        return None

def match_fingerprints(template1_b64, template2_b64, min_good_matches=10):
    """
    Compare two base64-encoded fingerprint images using ORB feature matching.
    Includes pre-processing for better accuracy.
    """
    img1 = _decode_image_b64(template1_b64)
    img2 = _decode_image_b64(template2_b64)
    
    if img1 is None or img2 is None:
        return False, 0.0, "Failed to decode images"
        
    # Pre-processing: Contrast Limited Adaptive Histogram Equalization (CLAHE)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
    img1 = clahe.apply(img1)
    img2 = clahe.apply(img2)
    
    # Initialize ORB detector with more features
    orb = cv2.ORB_create(nfeatures=1000)
    
    # Find the keypoints and descriptors
    kp1, des1 = orb.detectAndCompute(img1, None)
    kp2, des2 = orb.detectAndCompute(img2, None)
    
    if des1 is None or des2 is None or len(des1) == 0 or len(des2) == 0:
        return False, 0.0, "Could not extract features from images"
        
    # Create BFMatcher object
    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    
    try:
        # Match descriptors
        matches = bf.match(des1, des2)
        
        # Sort them in the order of their distance
        matches = sorted(matches, key=lambda x: x.distance)
        
        # Consider good matches (distance < threshold)
        # ORB uses Hamming distance. 45 is a strict but reliable threshold for "good".
        good_matches = [m for m in matches if m.distance < 45]
        
        num_good = len(good_matches)
        
        # Calculate a pseudo-confidence score
        confidence = min(1.0, num_good / (min_good_matches * 2))
        
        is_match = num_good >= min_good_matches
        
        debug_info = f"Found {num_good} good matches (threshold {min_good_matches})"
        print(f"[Matcher] {debug_info}. Confidence: {confidence:.2f}")
        
        return is_match, confidence, debug_info
        
    except Exception as e:
        print(f"[Matcher] Matching error: {e}")
        return False, 0.0, str(e)

if __name__ == "__main__":
    # Simple test logic
    print("Matcher model loaded successfully.")
