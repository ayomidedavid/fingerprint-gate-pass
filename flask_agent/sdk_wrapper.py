"""
SDK wrapper scaffold for DigitalPersona U.are.U 4500 or similar SDK.

Place the vendor DLLs in a known location and set environment variable FTR_DLL_PATH
or set AGENT_USE_MOCK=1 to force the mock implementation.

This file provides a `capture_template()` function which returns a base64-encoded
binary template. When integrating the real SDK, the wrapper will first try to
use a Python vendor module if present, then fall back to ctypes bindings.
"""
import base64
import os
try:
    import comtypes.client
except ImportError:
    comtypes = None
try:
    from PIL import Image
    from io import BytesIO
except ImportError:
    Image = None
    BytesIO = None

USE_MOCK = os.environ.get('AGENT_USE_MOCK', '0') == '1'  # Default to real mode
FALLBACK_TO_MOCK = os.environ.get('AGENT_FALLBACK_TO_MOCK', '1') == '1'
DLL_NAMES = [
    'dpD00701.dll',
    'dpD00701x64.dll',
    'dpdevctl.dll',
    'dpdevctlx64.dll',
    'dpdevdat.dll',
    'dpdevdatx64.dll',
    'dpI00701.dll',
    'dpI00701x64.dll',
    'dpfpdd.dll',
    'dpfpusb.dll',
    'dpfphlp.dll',
    'ftrScanAPI.dll',  # fallback
    'ftrScanAPI64.dll',
    'Futronic.dll',
]
PYTHON_MODULE_NAMES = [
    'digitalpersona',
    'dpfp',
    'DPFP',
    'futronic',
    'ftrscanapi',
    'FTRScanAPI',
]

_loaded = None
_loaded_type = None
_load_error = None


def _mock_template():
    import time

    return base64.b64encode(
        b'MOCK_FINGERPRINT_TEMPLATE_' + str(time.time()).encode()
    ).decode()


def _mock_image():
    if Image is None or BytesIO is None:
        return None
    img = Image.new('L', (256, 256), color=240)
    draw = Image.new('L', img.size)
    out = BytesIO()
    img.save(out, format='PNG')
    return base64.b64encode(out.getvalue()).decode()


def _as_base64_template(template):
    if template is None:
        raise ValueError('Fingerprint capture returned no template')
    if isinstance(template, bytes):
        return base64.b64encode(template).decode()
    if isinstance(template, str):
        try:
            base64.b64decode(template, validate=True)
            return template
        except Exception:
            return base64.b64encode(template.encode()).decode()
    raise TypeError('Unsupported fingerprint template type: %s' % type(template))


def _decode_template(template):
    if isinstance(template, str):
        return base64.b64decode(template)
    if isinstance(template, bytes):
        return template
    raise TypeError('Unsupported fingerprint template type: %s' % type(template))


def _try_import_python_module():
    global _loaded, _loaded_type, _load_error
    if _loaded is not None:
        return _loaded
    for module_name in PYTHON_MODULE_NAMES:
        try:
            module = __import__(module_name)
            _loaded = module
            _loaded_type = 'python'
            return module
        except ImportError:
            continue
        except Exception as exc:
            _load_error = str(exc)
            continue
    return None


def _try_load_com_sdk():
    global _loaded, _loaded_type, _load_error
    import ctypes
    try:
        # Try to load the DigitalPersona dpfpdd.dll via ctypes
        dpfpdd_dll = ctypes.CDLL('dpfpdd.dll')
        _loaded = dpfpdd_dll
        _loaded_type = 'com'
        return dpfpdd_dll
    except OSError as exc:
        _load_error = str(exc)
        return None


def _try_load_ctypes_dll():
    global _loaded, _loaded_type, _load_error
    import ctypes

    dll_path = os.environ.get('FTR_DLL_PATH')
    candidates = []
    if dll_path:
        candidates.append(dll_path)
    candidates.extend(DLL_NAMES)

    last_error = None
    for candidate in candidates:
        try:
            _loaded = ctypes.CDLL(candidate)
            _loaded_type = 'ctypes'
            return _loaded
        except OSError as exc:
            last_error = exc
        try:
            _loaded = ctypes.WinDLL(candidate)
            _loaded_type = 'ctypes'
            return _loaded
        except OSError as exc:
            last_error = exc

    _load_error = str(last_error or 'No DLL candidates could be loaded')
    _loaded = None
    return None


def try_load_sdk():
    if USE_MOCK:
        return None
    sdk = _try_load_com_sdk()
    if sdk is not None:
        return sdk
    sdk = _try_import_python_module()
    if sdk is not None:
        return sdk
    return _try_load_ctypes_dll()


def sdk_status():
    sdk = try_load_sdk()
    if USE_MOCK:
        return False, 'Mock mode enabled (AGENT_USE_MOCK=1)'
    if sdk is None:
        message = 'No fingerprint SDK loaded.'
        if _load_error:
            message += ' ' + _load_error
        if FALLBACK_TO_MOCK:
            message += ' Falling back to mock mode.'
        return False, message

    # Check if SDK has matching capability
    has_matching = False
    if _loaded_type == 'python':
        has_matching = True  # Assume Python modules have matching
    elif _loaded_type == 'com':
        has_matching = True  # Assume COM has matching
    else:  # ctypes
        has_matching = hasattr(sdk, 'FTRScanMatchTemplate')

    message = 'Fingerprint SDK loaded via %s' % _loaded_type
    if not has_matching:
        message += ' - WARNING: No biometric matching functions available. Templates will not match properly.'

    return True, message


def capture_data():
    sdk = try_load_sdk()
    if sdk is None:
        if FALLBACK_TO_MOCK:
            return {
                'template': _mock_template(),
                'image': _mock_image(),
            }
        raise RuntimeError('Fingerprint SDK not available and mock fallback disabled')

    if _loaded_type == 'python':
        template = _capture_using_python_module(sdk)
        return {
            'template': template,
            'image': None,
        }
    elif _loaded_type == 'com':
        template = _capture_using_com_sdk(sdk)
        return {
            'template': template,
            'image': None,
        }

    template = _capture_using_ctypes_sdk(sdk)
    return {
        'template': template,
        'image': None,
    }


def capture_template():
    data = capture_data()
    return data['template']


def match_templates(template1, template2):
    if template1 is None or template2 is None:
        return False
    sdk = try_load_sdk()
    if sdk is None:
        # In mock mode or when SDK fails, implement better logic
        # Don't just compare strings - different templates should not match
        if USE_MOCK or not sdk:
            # In mock mode, only identical templates match (but this is unrealistic)
            # For now, we'll make different templates not match
            return template1 == template2
        return False
    if _loaded_type == 'python':
        return _match_using_python_module(sdk, template1, template2)
    elif _loaded_type == 'com':
        return _match_using_com_sdk(sdk, template1, template2)
    return _match_using_ctypes_sdk(sdk, template1, template2)


def _capture_using_python_module(module):
    if hasattr(module, 'capture_template'):
        return _as_base64_template(module.capture_template())
    if hasattr(module, 'capture'):
        return _as_base64_template(module.capture())
    raise NotImplementedError(
        'Python SDK module does not expose a capture_template/capture API'
    )


def _capture_using_com_sdk(dpfpdd_dll):
    import ctypes
    try:
        # Initialize the library
        dpfpdd_init = dpfpdd_dll.dpfpdd_init
        dpfpdd_init.restype = ctypes.c_int
        result = dpfpdd_init()
        if result != 0:
            raise RuntimeError('dpfpdd_init failed with code %s' % result)
        
        # Open device (using default device or environment variable)
        device_name = os.environ.get('DPFP_DEVICE_NAME', 'EB31330E-43BD-424F-B7FB-D454CCF90155')
        dpfpdd_open = dpfpdd_dll.dpfpdd_open
        dpfpdd_open.restype = ctypes.c_int
        dpfpdd_open.argtypes = [ctypes.c_char_p, ctypes.c_void_p]
        
        device_handle = ctypes.c_void_p()
        result = dpfpdd_open(device_name.encode('ascii'), ctypes.byref(device_handle))
        if result != 0:
            raise RuntimeError('dpfpdd_open failed with code %s' % result)
        
        # Capture fingerprint
        dpfpdd_capture = dpfpdd_dll.dpfpdd_capture
        dpfpdd_capture.restype = ctypes.c_int
        dpfpdd_capture.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int]
        
        buffer_size = int(os.environ.get('DPFP_CAPTURE_BUFFER_SIZE', '65536'))
        buf = ctypes.create_string_buffer(buffer_size)
        result = dpfpdd_capture(device_handle, buf, buffer_size)
        if result != 0:
            raise RuntimeError('dpfpdd_capture failed with code %s' % result)
        
        # Close device
        dpfpdd_close = dpfpdd_dll.dpfpdd_close
        dpfpdd_close.restype = ctypes.c_int
        dpfpdd_close.argtypes = [ctypes.c_void_p]
        dpfpdd_close(device_handle)
        
        return base64.b64encode(buf.raw).decode()
    except Exception as exc:
        raise RuntimeError('COM capture failed: %s' % str(exc))


def _capture_using_ctypes_sdk(dll):
    import ctypes

    if hasattr(dll, 'FTRScanCapture'):
        func = dll.FTRScanCapture
        func.restype = ctypes.c_int
        try:
            func.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int), ctypes.c_int]
        except Exception:
            pass
        buffer_size = 8192
        buf = ctypes.create_string_buffer(buffer_size)
        length = ctypes.c_int(buffer_size)
        timeout = int(os.environ.get('FTR_SCAN_TIMEOUT', '5000'))
        rc = func(buf, ctypes.byref(length), timeout)
        if rc != 0:
            raise RuntimeError('Fingerprint SDK capture failed with code %s' % rc)
        return base64.b64encode(buf.raw[: length.value]).decode()

    if hasattr(dll, 'ftrScanOpenDevice') and hasattr(dll, 'ftrScanGetImage'):
        return _capture_using_ftrscan_sdk(dll)

    raise NotImplementedError(
        'Loaded SDK DLL does not expose a known capture function.'
    )


def _capture_using_ftrscan_sdk(dll):
    import ctypes

    open_device = getattr(dll, 'ftrScanOpenDevice')
    open_device.restype = ctypes.c_uint64

    get_image = getattr(dll, 'ftrScanGetImage')
    get_image.restype = ctypes.c_int
    get_image.argtypes = [ctypes.c_uint64, ctypes.c_void_p, ctypes.c_int]

    close_device = getattr(dll, 'ftrScanCloseDevice')
    close_device.restype = ctypes.c_int
    close_device.argtypes = [ctypes.c_uint64]

    get_error_message = getattr(dll, 'ftrScanGetErrorMessage', None)

    device = open_device()
    if not device:
        raise RuntimeError('Fingerprint SDK failed to open the scanner device.')

    try:
        buffer_size = int(os.environ.get('FTR_SCAN_BUFFER_SIZE', '65536'))
        buf = ctypes.create_string_buffer(buffer_size)
        rc = get_image(device, buf, buffer_size)
        if rc != 0:
            message = ''
            if get_error_message is not None:
                try:
                    get_error_message.restype = ctypes.c_char_p
                    get_error_message.argtypes = [ctypes.c_int]
                    msg = get_error_message(rc)
                    if msg:
                        message = ': ' + msg.decode(errors='ignore')
                except Exception:
                    pass
            raise RuntimeError('Fingerprint SDK capture failed with code %s%s' % (rc, message))

        return base64.b64encode(buf.raw).decode()
    finally:
        try:
            close_device(device)
        except Exception:
            pass


def _match_using_python_module(module, template1, template2):
    if hasattr(module, 'match_templates'):
        return bool(module.match_templates(template1, template2))
    if hasattr(module, 'match'):
        return bool(module.match(template1, template2))
    return template1 == template2


def _match_using_com_sdk(dpfpdd_dll, template1, template2):
    import ctypes
    try:
        # Initialize the library
        dpfpdd_init = dpfpdd_dll.dpfpdd_init
        dpfpdd_init.restype = ctypes.c_int
        result = dpfpdd_init()
        if result != 0:
            raise RuntimeError('dpfpdd_init failed with code %s' % result)
        
        # Open device
        device_name = os.environ.get('DPFP_DEVICE_NAME', 'EB31330E-43BD-424F-B7FB-D454CCF90155')
        dpfpdd_open = dpfpdd_dll.dpfpdd_open
        dpfpdd_open.restype = ctypes.c_int
        dpfpdd_open.argtypes = [ctypes.c_char_p, ctypes.c_void_p]
        
        device_handle = ctypes.c_void_p()
        result = dpfpdd_open(device_name.encode('ascii'), ctypes.byref(device_handle))
        if result != 0:
            raise RuntimeError('dpfpdd_open failed with code %s' % result)
        
        # Match templates
        dpfpdd_match = dpfpdd_dll.dpfpdd_match
        dpfpdd_match.restype = ctypes.c_int
        dpfpdd_match.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_int, ctypes.POINTER(ctypes.c_int)]
        
        raw1 = _decode_template(template1)
        raw2 = _decode_template(template2)
        match_result = ctypes.c_int(0)
        
        result = dpfpdd_match(device_handle, raw1, len(raw1), raw2, len(raw2), ctypes.byref(match_result))
        if result != 0:
            raise RuntimeError('dpfpdd_match failed with code %s' % result)
        
        # Close device
        dpfpdd_close = dpfpdd_dll.dpfpdd_close
        dpfpdd_close.restype = ctypes.c_int
        dpfpdd_close.argtypes = [ctypes.c_void_p]
        dpfpdd_close(device_handle)
        
        return bool(match_result.value)
    except Exception as exc:
        raise RuntimeError('COM match failed: %s' % str(exc))


def _match_using_ctypes_sdk(dll, template1, template2):
    import ctypes

    if hasattr(dll, 'FTRScanMatchTemplate'):
        func = dll.FTRScanMatchTemplate
        func.restype = ctypes.c_int
        try:
            func.argtypes = [
                ctypes.c_void_p,
                ctypes.c_int,
                ctypes.c_void_p,
                ctypes.c_int,
                ctypes.POINTER(ctypes.c_int),
            ]
        except Exception:
            pass
        raw1 = _decode_template(template1)
        raw2 = _decode_template(template2)
        result = ctypes.c_int(0)
        rc = func(
            raw1,
            len(raw1),
            raw2,
            len(raw2),
            ctypes.byref(result),
        )
        if rc != 0:
            raise RuntimeError('Fingerprint SDK match failed with code %s' % rc)
        return bool(result.value)

    # SDK doesn't have proper biometric matching
    # As a basic fallback for testing: identical templates match, different ones don't
    # This is NOT secure and should be replaced with proper biometric matching
    return template1 == template2
