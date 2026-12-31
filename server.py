import socket
import os
import json

HOST = '0.0.0.0'
PORT = 5000

os.makedirs("shared_files", exist_ok=True)


def receive_line(conn):
    data = b""
    while not data.endswith(b"\n"):
        part = conn.recv(1)
        if not part:
            raise ConnectionError("Connection closed")
        data += part
    return json.loads(data.decode())


def receive_file(conn, filename, size):
    path = os.path.join("shared_files", filename)

    with open(path, "wb") as file:
        remaining = size

        while remaining > 0:
            data = conn.recv(min(4096, remaining))

            if not data:
                raise ConnectionError("File transfer interrupted")

            file.write(data)
            remaining -= len(data)

    return path


def send_file(conn, path):
    size = os.path.getsize(path)

    conn.sendall((json.dumps({
        "status": "OK",
        "size": size
    }) + "\n").encode())

    with open(path, "rb") as file:
        while True:
            data = file.read(4096)

            if not data:
                break

            conn.sendall(data)


def handle_client(conn, address):
    print("Connected to:", address)

    try:
        while True:
            request = receive_line(conn)
            command = request["command"]

            if command == "TEXT":
                print("Client Message:", request["message"])

                response = {
                    "status": "OK",
                    "message": "Message received successfully"
                }

                conn.sendall((json.dumps(response) + "\n").encode())

            elif command == "UPLOAD":
                filename = os.path.basename(request["filename"])
                size = request["size"]

                if size < 0:
                    raise ValueError("Invalid file size")

                receive_file(conn, filename, size)

                print("File uploaded:", filename)

                response = {
                    "status": "OK",
                    "message": "File uploaded successfully"
                }

                conn.sendall((json.dumps(response) + "\n").encode())

            elif command == "DOWNLOAD":
                filename = os.path.basename(request["filename"])
                path = os.path.join("shared_files", filename)

                if os.path.isfile(path):
                    send_file(conn, path)
                    print("File downloaded:", filename)
                else:
                    response = {
                        "status": "ERROR",
                        "message": "File not found"
                    }

                    conn.sendall((json.dumps(response) + "\n").encode())

            elif command == "LIST":
                files = os.listdir("shared_files")

                response = {
                    "status": "OK",
                    "files": files
                }

                conn.sendall((json.dumps(response) + "\n").encode())

            elif command == "EXIT":
                print("Client disconnected")
                break

    except Exception as e:
        print("Error:", e)

    finally:
        conn.close()


server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

server.bind((HOST, PORT))
server.listen(5)

print("TCP File Sharing Server Started")
print("Waiting for client connection...")

while True:
    conn, address = server.accept()
    handle_client(conn, address)