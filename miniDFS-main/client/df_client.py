import socket
import json
import uuid

class ClientSession:
    def __init__(self, host="127.0.0.1", port=5001):
        self.host = host
        self.port = port
        self.client_id = str(uuid.uuid4())  # unique ID per client

    def send_request(self, request):
        request["client_id"] = self.client_id
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.connect((self.host, self.port))
            s.send(json.dumps(request).encode("utf-8"))
            response = s.recv(4096)
            return json.loads(response.decode("utf-8"))

    # ---------------- Locking ----------------
    def acquire_lock(self, filename, lock_type="shared"):
        return self.send_request({"action": "acquire_lock", "filename": filename, "lock_type": lock_type})

    def release_lock(self, filename):
        return self.send_request({"action": "release_lock", "filename": filename})

    # ---------------- File Ops ----------------
    def write(self, filename, content):
        return self.send_request({"action": "write", "filename": filename, "content": content})

    def read(self, filename):
        return self.send_request({"action": "read", "filename": filename})


if __name__ == "__main__":
    client = ClientSession()

    # Example usage
    print(client.acquire_lock("doc.txt", "exclusive"))
    print(client.write("doc.txt", "Hello with exclusive lock!"))
    print(client.release_lock("doc.txt"))

    print(client.acquire_lock("doc.txt", "shared"))
    print(client.read("doc.txt"))
    print(client.release_lock("doc.txt"))
