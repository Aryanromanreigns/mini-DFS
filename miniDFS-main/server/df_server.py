# df_server.py
import socket
import threading
import json
from datetime import datetime
from flask import Flask, render_template, jsonify, send_from_directory, request
import time
import os

class DFSServer:
    def __init__(self, host="127.0.0.1", port=5001, admin_port=5002, lock_admin_port=5003):
        self.host = host
        self.port = port
        self.admin_port = admin_port
        self.lock_admin_port = lock_admin_port

        self.files = {}   # filename -> {content, version, timestamp}
        self.locks = {}   # filename -> {"type": "shared"/"exclusive", "holders": set(client_ids), "expires_at": ts}
        self.lock = threading.RLock()

        self.stats = {
            "start_time": datetime.now().isoformat(),
            "total_connections": 0,
            "total_operations": 0,
            "active_clients": set(),
            "operation_history": []
        }

        self.admin_app = None
        self.lock_admin_app = None
        self.admin_thread = None
        self.lock_admin_thread = None

        # Persistent storage directory
        self.storage_dir = os.path.join(os.getcwd(), "Dropbox")
        os.makedirs(self.storage_dir, exist_ok=True)

    # -------------------- Socket server (unchanged) --------------------
    def handle_client(self, conn, addr):
        print(f"[Server] Connected by {addr}")
        self.stats["total_connections"] += 1
        client_id = None

        try:
            while True:
                data = conn.recv(4096)
                if not data:
                    break
                request = json.loads(data.decode("utf-8"))
                client_id = request.get("client_id")
                if client_id:
                    self.stats["active_clients"].add(client_id)

                response = self.process_request(request)
                self.stats["total_operations"] += 1

                # Log operation
                self.stats["operation_history"].append({
                    "timestamp": datetime.now().isoformat(),
                    "client_id": client_id,
                    "action": request.get("action"),
                    "filename": request.get("filename"),
                    "status": response.get("status")
                })
                if len(self.stats["operation_history"]) > 100:
                    self.stats["operation_history"] = self.stats["operation_history"][-100:]

                conn.send(json.dumps(response).encode("utf-8"))
        except Exception as e:
            print(f"[Server] Error: {e}")
        finally:
            if client_id and client_id in self.stats["active_clients"]:
                self.stats["active_clients"].remove(client_id)
            conn.close()

    def process_request(self, req):
        self._cleanup_expired_locks()

        action = req.get("action")
        filename = req.get("filename")
        client_id = req.get("client_id")

        if action == "acquire_lock":
            return self.acquire_lock(filename, req.get("lock_type"), client_id)
        elif action == "release_lock":
            return self.release_lock(filename, client_id)
        elif action == "write":
            return self.write_file(filename, req.get("content"), client_id)
        elif action == "read":
            return self.read_file(filename, client_id)
        else:
            return {"status": "error", "message": "Invalid action"}

    # ---------------- Lock Management ----------------
    def acquire_lock(self, filename, lock_type, client_id):
        with self.lock:
            if filename not in self.locks:
                lock_info = {"type": lock_type, "holders": {client_id}}
                if lock_type == "exclusive":
                    lock_info["expires_at"] = (datetime.now().timestamp() + 30.0)
                else:
                    lock_info["expires_at"] = (datetime.now().timestamp() + 60.0)
                self.locks[filename] = lock_info
                return {"status": "ok", "message": f"{lock_type} lock granted"}

            current = self.locks[filename]

            if lock_type == "shared":
                if current["type"] == "shared":
                    if self._is_lock_expired(current):
                        self.locks[filename] = {"type": "shared", "holders": {client_id}, "expires_at": (datetime.now().timestamp() + 60.0)}
                        return {"status": "ok", "message": "shared lock granted (previous expired)"}
                    current["holders"].add(client_id)
                    current["expires_at"] = (datetime.now().timestamp() + 60.0)
                    return {"status": "ok", "message": "shared lock granted"}
                else:
                    if self._is_lock_expired(current):
                        del self.locks[filename]
                        self.locks[filename] = {"type": "shared", "holders": {client_id}, "expires_at": (datetime.now().timestamp() + 60.0)}
                        return {"status": "ok", "message": "shared lock granted"}
                    return {"status": "error", "message": "exclusive lock already held"}

            elif lock_type == "exclusive":
                if len(current["holders"]) == 0:
                    self.locks[filename] = {"type": "exclusive", "holders": {client_id}, "expires_at": (datetime.now().timestamp() + 30.0)}
                    return {"status": "ok", "message": "exclusive lock granted"}
                else:
                    if current["type"] == "exclusive" and self._is_lock_expired(current):
                        self.locks[filename] = {"type": "exclusive", "holders": {client_id}, "expires_at": (datetime.now().timestamp() + 30.0)}
                        return {"status": "ok", "message": "exclusive lock granted (previous expired)"}
                    return {"status": "error", "message": "lock conflict"}

    def release_lock(self, filename, client_id):
        with self.lock:
            if filename in self.locks:
                holders = self.locks[filename]["holders"]
                if client_id in holders:
                    holders.remove(client_id)
                    if len(holders) == 0:
                        del self.locks[filename]
                    return {"status": "ok", "message": "lock released"}
        return {"status": "error", "message": "no lock to release"}

    # ---------------- File Operations ----------------
    def write_file(self, filename, content, client_id):
        with self.lock:
            if not self._has_lock(filename, client_id, "exclusive"):
                return {"status": "error", "message": "no exclusive lock held"}
            if filename not in self.files:
                self.files[filename] = {"content": "", "version": 0, "timestamp": None}
            file_path = os.path.join(self.storage_dir, filename)
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content)
            self.files[filename]["content"] = content
            self.files[filename]["version"] += 1
            self.files[filename]["timestamp"] = datetime.now().isoformat()
            print(f"[Server] {filename} updated to v{self.files[filename]['version']}")
            return {"status": "ok", "version": self.files[filename]["version"]}

    def read_file(self, filename, client_id):
        with self.lock:
            if not self._has_lock(filename, client_id, "shared"):
                return {"status": "error", "message": "no shared lock held"}
            file_path = os.path.join(self.storage_dir, filename)
            if os.path.isfile(file_path):
                with open(file_path, "r", encoding="utf-8") as f:
                    content = f.read()
                if filename not in self.files:
                    self.files[filename] = {"content": content, "version": 0, "timestamp": datetime.fromtimestamp(os.path.getmtime(file_path)).isoformat()}
                else:
                    self.files[filename]["content"] = content
                return {
                    "status": "ok",
                    "content": content,
                    "version": self.files[filename]["version"],
                    "timestamp": self.files[filename]["timestamp"]
                }
            return {"status": "error", "message": "file not found"}

    # ---------------- Helpers ----------------
    def _has_lock(self, filename, client_id, needed_type):
        if filename not in self.locks:
            return False
        lock_info = self.locks[filename]
        if self._is_lock_expired(lock_info):
            try:
                del self.locks[filename]
            except KeyError:
                pass
            return False
        if needed_type == "shared" and client_id in lock_info["holders"]:
            return True
        if needed_type == "exclusive" and client_id in lock_info["holders"] and lock_info["type"] == "exclusive":
            return True
        return False

    def _is_lock_expired(self, lock_info):
        expires_at = lock_info.get("expires_at")
        if expires_at is None:
            return False
        return datetime.now().timestamp() >= expires_at

    def _cleanup_expired_locks(self):
        with self.lock:
            expired_files = [name for name, info in list(self.locks.items()) if self._is_lock_expired(info)]
            for name in expired_files:
                try:
                    del self.locks[name]
                except KeyError:
                    pass

    # ---------------- Admin Flask App (Main): Server ops + File mgmt ----------------
    def create_admin_app(self):
        self.admin_app = Flask(__name__, template_folder='admin_templates', static_folder='admin_static')

        @self.admin_app.route('/')
        def admin_dashboard():
            return render_template('admin.html')

        @self.admin_app.route('/api/stats')
        def get_stats():
            self._cleanup_expired_locks()
            with self.lock:
                files_info = {}
                try:
                    for name in sorted(os.listdir(self.storage_dir)):
                        fp = os.path.join(self.storage_dir, name)
                        if os.path.isfile(fp):
                            files_info[name] = {
                                "version": self.files.get(name, {}).get("version", 0),
                                "timestamp": datetime.fromtimestamp(os.path.getmtime(fp)).isoformat(),
                                "size": os.path.getsize(fp)
                            }
                except FileNotFoundError:
                    pass
                return jsonify({
                    "server_info": {
                        "host": self.host,
                        "port": self.port,
                        "start_time": self.stats["start_time"],
                        "uptime": str(datetime.now() - datetime.fromisoformat(self.stats["start_time"]))
                    },
                    "connections": {
                        "total": self.stats["total_connections"],
                        "active": len(self.stats["active_clients"]),
                        "active_clients": list(self.stats["active_clients"])
                    },
                    "operations": {
                        "total": self.stats["total_operations"],
                        "recent": self.stats["operation_history"][-20:]
                    },
                    "files": {
                        "count": len(files_info),
                        "files": files_info
                    },
                    "locks": {
                        "count": len(self.locks),
                        "locks": {name: {
                            "type": info["type"],
                            "holders": list(info["holders"]),
                            **({"remaining_seconds": max(0, int(info.get("expires_at", 0) - datetime.now().timestamp()))} if info.get("expires_at") else {})
                        } for name, info in self.locks.items()}
                    }
                })

        @self.admin_app.route('/api/files')
        def list_files():
            with self.lock:
                try:
                    files = [name for name in os.listdir(self.storage_dir) if os.path.isfile(os.path.join(self.storage_dir, name))]
                except FileNotFoundError:
                    files = []
                return jsonify({"files": files, "count": len(files)})

        @self.admin_app.route('/api/files/<path:filename>')
        def get_file_content(filename):
            with self.lock:
                file_path = os.path.join(self.storage_dir, filename)
                if os.path.isfile(file_path):
                    with open(file_path, "r", encoding="utf-8") as f:
                        content = f.read()
                    info = self.files.get(filename, {"version": 0, "timestamp": datetime.fromtimestamp(os.path.getmtime(file_path)).isoformat()})
                    return jsonify({
                        "status": "ok",
                        "filename": filename,
                        "content": content,
                        "version": info.get("version", 0),
                        "timestamp": info.get("timestamp"),
                        "size": os.path.getsize(file_path),
                    })
                return jsonify({"status": "error", "message": "file not found"}), 404

        @self.admin_app.route('/api/files/<path:filename>/download')
        def download_file(filename):
            with self.lock:
                file_path = os.path.join(self.storage_dir, filename)
                if os.path.isfile(file_path):
                    return send_from_directory(self.storage_dir, filename, as_attachment=True)
                return jsonify({"status": "error", "message": "file not found"}), 404

        @self.admin_app.route('/api/clear-files', methods=['POST'])
        def clear_files():
            with self.lock:
                cleared = 0
                try:
                    for name in os.listdir(self.storage_dir):
                        fp = os.path.join(self.storage_dir, name)
                        if os.path.isfile(fp):
                            try:
                                os.remove(fp)
                                cleared += 1
                            except OSError:
                                pass
                except FileNotFoundError:
                    pass
                self.files.clear()
                return jsonify({"status": "success", "message": f"Cleared {cleared} files"})

    # ---------------- Lock Admin Flask App (Locks + Clients + Recent operations) ----------------
    def create_lock_admin_app(self):
        self.lock_admin_app = Flask(__name__, template_folder='admin_templates', static_folder='admin_static')

        @self.lock_admin_app.route('/')
        def locks_dashboard():
            return render_template('admin_locks.html')

        @self.lock_admin_app.route('/api/locks')
        def list_locks():
            self._cleanup_expired_locks()
            with self.lock:
                return jsonify({
                    "locks": {name: {
                        "type": info["type"],
                        "holders": list(info["holders"]),
                        **({"remaining_seconds": max(0, int(info.get("expires_at", 0) - datetime.now().timestamp()))} if info.get("expires_at") else {})
                    } for name, info in self.locks.items()},
                    "count": len(self.locks)
                })

        @self.lock_admin_app.route('/api/clear-locks', methods=['POST'])
        def clear_locks():
            with self.lock:
                cleared_count = len(self.locks)
                self.locks.clear()
                return jsonify({"status": "success", "message": f"Cleared {cleared_count} locks"})

        @self.lock_admin_app.route('/api/clients')
        def list_clients():
            with self.lock:
                return jsonify({
                    "total_connections": self.stats["total_connections"],
                    "active": len(self.stats["active_clients"]),
                    "active_clients": list(self.stats["active_clients"])
                })

        @self.lock_admin_app.route('/api/operations')
        def recent_operations():
            with self.lock:
                recent = self.stats["operation_history"][-50:]
                return jsonify({"recent": recent, "count": len(recent)})

    # ---------------- Start admin servers ----------------
    def start_admin_interface(self):
        if not self.admin_app:
            self.create_admin_app()

        def run_admin():
            self.admin_app.run(host='0.0.0.0', port=self.admin_port, debug=False, use_reloader=False)

        self.admin_thread = threading.Thread(target=run_admin, daemon=True)
        self.admin_thread.start()
        print(f"[Server] Main Admin interface started on http://{self.host}:{self.admin_port}")

    def start_lock_admin_interface(self):
        if not self.lock_admin_app:
            self.create_lock_admin_app()

        def run_lock_admin():
            self.lock_admin_app.run(host='0.0.0.0', port=self.lock_admin_port, debug=False, use_reloader=False)

        self.lock_admin_thread = threading.Thread(target=run_lock_admin, daemon=True)
        self.lock_admin_thread.start()
        print(f"[Server] Lock Admin interface started on http://{self.host}:{self.lock_admin_port}")

    # ---------------- Start socket server ----------------
    def start(self):
        print(f"[Server] Starting socket server on {self.host}:{self.port}")
        self.start_admin_interface()
        self.start_lock_admin_interface()

        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind((self.host, self.port))
            s.listen()
            while True:
                conn, addr = s.accept()
                threading.Thread(target=self.handle_client, args=(conn, addr), daemon=True).start()

if __name__ == "__main__":
    server = DFSServer()
    server.start()
