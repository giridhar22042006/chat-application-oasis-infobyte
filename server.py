"""
Project 5: Chat Application — SERVER
Oasis Infobyte - Python Programming Internship
-----------------------------------------------
Run this first, then run client.py in separate terminals.

Usage:
    python server.py [port]   (default port: 5555)

Features:
  - Multi-client socket server (threading)
  - Username registration on connect
  - Broadcast messages to all clients
  - Private /dm <user> <msg> messaging
  - /list  → show online users
  - /quit  → disconnect
  - Timestamps on every message
  - Server-side message log saved to chat_log.txt
"""

import socket
import threading
import datetime
import sys
from pathlib import Path

# ── Config ────────────────────────────────────────────────────────────────────

HOST = "0.0.0.0"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 5555
LOG_FILE = Path("chat_log.txt")
ENCODING = "utf-8"
BUFFER = 2048

# ── State ─────────────────────────────────────────────────────────────────────

clients: dict[socket.socket, str] = {}   # socket → username
lock = threading.Lock()


# ── Helpers ───────────────────────────────────────────────────────────────────

def timestamp() -> str:
    return datetime.datetime.now().strftime("%H:%M:%S")


def log(msg: str):
    line = f"[{timestamp()}] {msg}"
    print(line)
    with open(LOG_FILE, "a", encoding=ENCODING) as f:
        f.write(line + "\n")


def send(conn: socket.socket, msg: str):
    try:
        conn.send(msg.encode(ENCODING))
    except Exception:
        pass


def broadcast(msg: str, exclude: socket.socket | None = None):
    log(f"BROADCAST: {msg}")
    with lock:
        for conn in list(clients):
            if conn is not exclude:
                send(conn, msg)


def user_list() -> str:
    with lock:
        names = list(clients.values())
    return "Online: " + ", ".join(names) if names else "No users online."


def remove_client(conn: socket.socket):
    with lock:
        name = clients.pop(conn, None)
    if name:
        broadcast(f"⬅  {name} has left the chat.")
        log(f"{name} disconnected.")
    try:
        conn.close()
    except Exception:
        pass


# ── Client Handler ────────────────────────────────────────────────────────────

def handle_client(conn: socket.socket, addr: tuple):
    # Ask for username
    send(conn, "WELCOME Enter your username: ")
    try:
        username = conn.recv(BUFFER).decode(ENCODING).strip()
    except Exception:
        conn.close()
        return

    if not username or len(username) > 20:
        send(conn, "ERROR Invalid username. Disconnecting.")
        conn.close()
        return

    # Check duplicates
    with lock:
        if username in clients.values():
            send(conn, f"ERROR Username '{username}' is already taken.")
            conn.close()
            return
        clients[conn] = username

    log(f"{username} connected from {addr}")
    send(conn, f"OK Welcome, {username}! Type /help for commands.\n")
    broadcast(f"➡  {username} joined the chat.", exclude=conn)

    try:
        while True:
            raw = conn.recv(BUFFER)
            if not raw:
                break
            msg = raw.decode(ENCODING).strip()
            if not msg:
                continue

            # Commands
            if msg.startswith("/quit"):
                break

            elif msg.startswith("/list"):
                send(conn, user_list())

            elif msg.startswith("/dm "):
                # /dm <username> <message>
                parts = msg[4:].split(" ", 1)
                if len(parts) < 2:
                    send(conn, "Usage: /dm <username> <message>")
                    continue
                target_name, dm_msg = parts
                with lock:
                    target_conn = next(
                        (c for c, n in clients.items() if n == target_name), None
                    )
                if target_conn:
                    send(target_conn, f"[DM from {username}] {dm_msg}")
                    send(conn, f"[DM to {target_name}] {dm_msg}")
                else:
                    send(conn, f"User '{target_name}' not found.")

            elif msg.startswith("/help"):
                send(conn,
                     "/list           — show online users\n"
                     "/dm <user> <msg>— private message\n"
                     "/quit           — disconnect\n")

            else:
                broadcast(f"[{timestamp()}] {username}: {msg}", exclude=conn)
                send(conn, f"[{timestamp()}] You: {msg}")

    except (ConnectionResetError, BrokenPipeError, OSError):
        pass
    finally:
        remove_client(conn)


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen(20)
    log(f"Server started on port {PORT}. Waiting for connections...")

    try:
        while True:
            conn, addr = server.accept()
            t = threading.Thread(target=handle_client, args=(conn, addr), daemon=True)
            t.start()
    except KeyboardInterrupt:
        log("Server shutting down.")
    finally:
        server.close()


if __name__ == "__main__":
    main()
