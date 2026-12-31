import socket
import json
import os

HOST = '127.0.0.1'
PORT = 5000


def receive_line(client):
    data = b""

    while not data.endswith(b"\n"):
        part = client.recv(1)

        if not part:
            raise ConnectionError("Server disconnected")

        data += part

    return json.loads(data.decode())


def send_request(client, request):
    data = json.dumps(request) + "\n"
    client.sendall(data.encode())


def send_file(client, filename):
    size = os.path.getsize(filename)

    send_request(client, {
        "command": "UPLOAD",
        "filename": os.path.basename(filename),
        "size": size
    })

    with open(filename, "rb") as file:
        while True:
            data = file.read(4096)

            if not data:
                break

            client.sendall(data)

    response = receive_line(client)
    print(response["message"])


def download_file(client, filename):
    send_request(client, {
        "command": "DOWNLOAD",
        "filename": filename
    })

    response = receive_line(client)

    if response["status"] == "ERROR":
        print(response["message"])
        return

    size = response["size"]
    received = 0

    os.makedirs("downloads", exist_ok=True)

    path = os.path.join("downloads", os.path.basename(filename))

    with open(path, "wb") as file:
        while received < size:
            data = client.recv(min(4096, size - received))

            if not data:
                raise ConnectionError("Download interrupted")

            file.write(data)
            received += len(data)

    print("File downloaded successfully:", path)


client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

client.connect((HOST, PORT))

print("Connected to TCP File Sharing Server")

while True:

    print("\n----- FILE SHARING MENU -----")
    print("1. Send Text Message")
    print("2. Upload File")
    print("3. Download File")
    print("4. View Shared Files")
    print("5. Exit")

    choice = input("Enter your choice: ")

    if choice == "1":

        message = input("Enter message: ")

        send_request(client, {
            "command": "TEXT",
            "message": message
        })

        response = receive_line(client)
        print(response["message"])

    elif choice == "2":

        filename = input("Enter file path: ")

        if os.path.isfile(filename):
            send_file(client, filename)
        else:
            print("File not found")

    elif choice == "3":

        filename = input("Enter filename to download: ")
        download_file(client, filename)

    elif choice == "4":

        send_request(client, {
            "command": "LIST"
        })

        response = receive_line(client)

        print("\nAvailable Shared Files:")

        for file in response["files"]:
            print(file)

    elif choice == "5":

        send_request(client, {
            "command": "EXIT"
        })

        print("Disconnected from server")
        break

    else:
        print("Invalid choice")

client.close()