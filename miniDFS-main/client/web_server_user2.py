#!/usr/bin/env python3
"""
Web server for miniDFS - user2 instance on port 5004
"""
from flask import Flask, render_template, request, jsonify
from df_client import ClientSession


app = Flask(__name__)
app.secret_key = 'miniDFS_secret_key_2024_user2'

# This instance connects to the same core server on 5001
web_client = ClientSession(port=5001)

@app.route('/')
def index():
    return render_template('index.html', user_label='user2')

@app.route('/api/lock', methods=['POST'])
def acquire_lock():
    data = request.get_json()
    filename = data.get('filename')
    lock_type = data.get('lock_type', 'shared')
    if not filename:
        return jsonify({"status": "error", "message": "Filename required"}), 400
    try:
        result = web_client.acquire_lock(filename, lock_type)
        return jsonify(result)
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/lock', methods=['DELETE'])
def release_lock():
    data = request.get_json()
    filename = data.get('filename')
    if not filename:
        return jsonify({"status": "error", "message": "Filename required"}), 400
    try:
        result = web_client.release_lock(filename)
        return jsonify(result)
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/files/<filename>', methods=['GET'])
def read_file(filename):
    try:
        result = web_client.read(filename)
        return jsonify(result)
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/files/<filename>', methods=['POST'])
def write_file(filename):
    data = request.get_json()
    content = data.get('content', '')
    try:
        result = web_client.write(filename, content)
        return jsonify(result)
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/status')
def get_status():
    try:
        test_result = web_client.acquire_lock("status_check", "shared")
        web_client.release_lock("status_check")
        return jsonify({"status": "ok", "message": "Server is running"})
    except Exception as e:
        return jsonify({"status": "error", "message": f"Server connection failed: {str(e)}"}), 500

if __name__ == '__main__':
    print("Starting miniDFS Web Server (user2)...")
    print("Web interface will be available at: http://localhost:5004")
    print("Make sure the miniDFS server is running on port 5001")
    app.run(host='0.0.0.0', port=5004, debug=True)


