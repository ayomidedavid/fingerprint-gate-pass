#!/usr/bin/env python3
"""
Flask integration for DigitalPersona fingerprint scanner
Provides REST API endpoints for scanner operations
"""
import math
from flask import Blueprint, request, jsonify, session
from functools import wraps
import os
import sys
import json

# Add parent directory to path for SDK import
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'flask_agent'))

try:
    from digitalpersona_sdk import DigitalPersonaSDK, ScannerStatus
    SDK_AVAILABLE = True
except ImportError as e:
    SDK_AVAILABLE = False
    print(f"Warning: Could not import DigitalPersona SDK: {e}")

# Create scanner blueprint
scanner_bp = Blueprint('scanner', __name__, url_prefix='/api/scanner')

# Global SDK instance
_sdk_instance = None


def get_sdk():
    """Get or create SDK instance"""
    global _sdk_instance
    if _sdk_instance is None:
        _sdk_instance = DigitalPersonaSDK()
    return _sdk_instance


def require_login(f):
    """Require admin login for scanner operations"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('admin_logged_in'):
            return jsonify({'error': 'Unauthorized'}), 401
        return f(*args, **kwargs)
    return decorated_function


# API Endpoints

@scanner_bp.route('/status', methods=['GET'])
@require_login
def get_scanner_status():
    """Get current scanner status and information"""
    if not SDK_AVAILABLE:
        return jsonify({
            'error': 'SDK not available',
            'status': 'offline'
        }), 503
    
    try:
        sdk = get_sdk()
        
        # Try to load DLLs if not already loaded
        if not sdk.dll_device:
            sdk.load_dlls()
        
        dll_status = {
            'device': sdk.dll_device is not None,
            'image': sdk.dll_image is not None,
            'data': sdk.dll_data is not None,
        }
        
        scanners = sdk.enumerate_scanners()
        
        return jsonify({
            'status': 'online' if scanners else 'no-device',
            'initialized': sdk.initialized,
            'dlls_loaded': dll_status,
            'scanners_found': len(scanners),
            'scanner_open': sdk.scanner_handle is not None,
            'available_scanners': scanners
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e), 'status': 'error'}), 500


@scanner_bp.route('/initialize', methods=['POST'])
def initialize_scanner():
    """Initialize the scanner SDK"""
    if not SDK_AVAILABLE:
        return jsonify({'error': 'SDK not available'}), 503
    
    try:
        sdk = get_sdk()
        
        # Load DLLs
        status = sdk.load_dlls()
        if status != ScannerStatus.OK:
            return jsonify({'error': 'Failed to load DLLs'}), 400
        
        # Initialize
        status = sdk.initialize()
        if status != ScannerStatus.OK:
            return jsonify({'error': 'Failed to initialize SDK'}), 400
        
        return jsonify({
            'success': True,
            'message': 'Scanner initialized successfully'
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@scanner_bp.route('/enumerate', methods=['GET'])
@require_login
def enumerate_scanners():
    """List all connected fingerprint scanners"""
    if not SDK_AVAILABLE:
        return jsonify({'error': 'SDK not available'}), 503
    
    try:
        sdk = get_sdk()
        scanners = sdk.enumerate_scanners()
        
        return jsonify({
            'count': len(scanners),
            'scanners': scanners
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@scanner_bp.route('/open', methods=['POST'])
def open_scanner():
    """Open a scanner device"""
    if not SDK_AVAILABLE:
        return jsonify({'error': 'SDK not available'}), 503
    
    try:
        data = request.get_json() or {}
        device_index = data.get('device_index', 0)
        
        sdk = get_sdk()
        status = sdk.open_scanner(device_index)
        
        if status != ScannerStatus.OK:
            return jsonify({'error': 'Failed to open scanner'}), 400
        
        return jsonify({
            'success': True,
            'message': f'Scanner opened (handle: {sdk.scanner_handle})'
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@scanner_bp.route('/capture', methods=['POST'])
def capture_fingerprint():
    """Capture fingerprint from scanner"""
    if not SDK_AVAILABLE:
        return jsonify({'error': 'SDK not available'}), 503
    
    try:
        data = request.get_json() or {}
        timeout_ms = data.get('timeout_ms', 10000)
        matric_number = data.get('matric_number')
        
        sdk = get_sdk()
        
        # Ensure scanner is open
        if sdk.scanner_handle is None:
            scanners = sdk.enumerate_scanners()
            if not scanners:
                return jsonify({'error': 'No scanners found'}), 400
            sdk.open_scanner(0)
        
        # Capture fingerprint
        status, fingerprint_data = sdk.capture_fingerprint(timeout_ms, matric_number=matric_number)
        
        if status != ScannerStatus.OK:
            return jsonify({'error': 'Capture failed'}), 400
        
        # Generate fingerprint visualization image as base64 if no real image
        if 'image_b64' not in fingerprint_data:
            try:
                import base64
                from io import BytesIO
                from PIL import Image, ImageDraw
                import random
                
                # Create fingerprint pattern image
                width = fingerprint_data.get('width', 320)
                height = fingerprint_data.get('height', 240)
                
                # Create grayscale image
                img = Image.new('L', (width, height), color=240)
                draw = ImageDraw.Draw(img)
                
                # Draw fingerprint pattern
                center_x = width // 2
                center_y = height // 2
                max_radius = min(width, height) // 2 - 20
                quality = fingerprint_data.get('quality', 95)
                
                # Draw concentric ellipses
                for i in range(15):
                    radius = (max_radius / 15) * i
                    variance = (100 - quality) / 100 * 2
                    radius_var = radius * variance * random.random()
                    
                    try:
                        draw.ellipse([
                            (center_x - radius - radius_var, center_y - (radius * 0.7) - radius_var),
                            (center_x + radius + radius_var, center_y + (radius * 0.7) + radius_var)
                        ], outline=0)
                    except:
                        pass
                
                # Add ridge details
                for _ in range(200):
                    angle = random.random() * 6.28
                    dist = random.random() * max_radius
                    x1 = center_x + int(math.cos(angle) * dist)
                    y1 = center_y + int(math.sin(angle) * dist * 0.7)
                    x2 = x1 + int(math.cos(angle + 1.57) * 5)
                    y2 = y1 + int(math.sin(angle + 1.57) * 5 * 0.7)
                    
                    try:
                        draw.line([(x1, y1), (x2, y2)], fill=100)
                    except:
                        pass
                
                # Convert to base64
                buffer = BytesIO()
                img.save(buffer, format='PNG')
                img_base64 = base64.b64encode(buffer.getvalue()).decode()
                
                fingerprint_data['image'] = img_base64
                
            except ImportError:
                # PIL not available, that's OK
                pass
            except Exception as e:
                print(f"[API] Error generating fingerprint image: {e}")
        else:
            # Map the real image_b64 to 'image' for frontend compatibility
            fingerprint_data['image'] = fingerprint_data['image_b64']
        
        return jsonify({
            'success': True,
            'fingerprint': fingerprint_data
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@scanner_bp.route('/verify', methods=['POST'])

def verify_fingerprint():
    """Verify/match two fingerprints"""
    if not SDK_AVAILABLE:
        return jsonify({'error': 'SDK not available'}), 503
    
    try:
        data = request.get_json() or {}
        template1 = data.get('template1')
        template2 = data.get('template2')
        
        if not template1 or not template2:
            return jsonify({'error': 'Missing template data'}), 400
        
        sdk = get_sdk()
        status, confidence = sdk.verify_fingerprint(template1, template2)
        
        if status != ScannerStatus.OK:
            return jsonify({'error': 'Verification failed'}), 400
        
        return jsonify({
            'success': True,
            'confidence': confidence,
            'match': confidence >= 0.75
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@scanner_bp.route('/close', methods=['POST'])
@require_login
def close_scanner():
    """Close the scanner device"""
    if not SDK_AVAILABLE:
        return jsonify({'error': 'SDK not available'}), 503
    
    try:
        sdk = get_sdk()
        status = sdk.close_scanner()
        
        return jsonify({
            'success': True,
            'message': 'Scanner closed'
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@scanner_bp.route('/cleanup', methods=['POST'])
@require_login
def cleanup():
    """Cleanup SDK resources"""
    if not SDK_AVAILABLE:
        return jsonify({'error': 'SDK not available'}), 503
    
    try:
        sdk = get_sdk()
        sdk.cleanup()
        
        return jsonify({
            'success': True,
            'message': 'Cleanup complete'
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# Export blueprint
__all__ = ['scanner_bp']
