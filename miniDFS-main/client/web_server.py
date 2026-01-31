#!/usr/bin/env python3
"""
Web server for miniDFS - provides both web interface and HTTP API
"""

from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
import json
import threading

# Correct import because this file is inside /client/
from df_client import ClientSession

app = Flask(__name__)
app.secret_key = 'miniDFS_secret_key_2024'

# Global client session for the web interface
web_client = ClientSession(port=5001)

@app.route('/')
def index():
    """Main page with file operations interface"""
    return render_template('index.html', user_label='user1')

@app.route('/api/files', methods=['GET'])
def list_files():
    """API endpoint to list all files (placeholder - would need server modification)"""
    return jsonify({"status": "ok", "files": ["No file listing available yet"]})

@app.route('/api/lock', methods=['POST'])
def acquire_lock():
    """API endpoint to acquire a lock"""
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
    """API endpoint to release a lock"""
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
    """API endpoint to read a file"""
    try:
        result = web_client.read(filename)
        return jsonify(result)
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/files/<filename>', methods=['POST'])
def write_file(filename):
    """API endpoint to write to a file"""
    data = request.get_json()
    content = data.get('content', '')
    
    try:
        result = web_client.write(filename, content)
        return jsonify(result)
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/status')
def get_status():
    """API endpoint to get server status"""
    try:
        web_client.acquire_lock("status_check", "shared")
        web_client.release_lock("status_check")
        return jsonify({"status": "ok", "message": "Server is running"})
    except Exception as e:
        return jsonify({"status": "error", "message": f"Server connection failed: {str(e)}"}), 500

if __name__ == '__main__':
    print("Starting miniDFS Web Server...")
    print("Web interface will be available at: http://localhost:5050")
    print("Make sure the miniDFS server is running on port 5001")
    app.run(host='0.0.0.0', port=5050, debug=True)
