from flask import Flask, jsonify, request
from sdk_wrapper import capture_template, match_templates, sdk_status

app = Flask(__name__)


@app.after_request
def add_cors_headers(response):
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
    return response


@app.route('/status')
def status():
    loaded, message = sdk_status()
    return jsonify({'sdk_loaded': loaded, 'message': message})


@app.route('/capture', methods=['POST'])
def capture():
    try:
        template = capture_template()
        return jsonify({'template': template})
    except Exception as exc:
        return jsonify({'error': str(exc)}), 500


@app.route('/match', methods=['POST'])
def match():
    data = request.json or {}
    tmpl1 = data.get('template1')
    tmpl2 = data.get('template2')
    if tmpl1 is None or tmpl2 is None:
        return jsonify({'match': False, 'error': 'template1 and template2 are required'}), 400

    try:
        matched = match_templates(tmpl1, tmpl2)
        return jsonify({'match': bool(matched)})
    except Exception as exc:
        return jsonify({'match': False, 'error': str(exc)}), 500


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5001, debug=True)
