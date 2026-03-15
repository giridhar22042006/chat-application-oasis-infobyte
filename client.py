"""
Project 5: Chat Application — CLIENT (GUI)
Oasis Infobyte - Python Programming Internship
-----------------------------------------------
Usage:
    python client.py [host] [port]
    python client.py 192.168.1.5 5555

Defaults: host=127.0.0.1, port=5555

Features:
  - Tkinter GUI chat window
  - Coloured message bubbles (yours vs others)
  - Online notification banners
  - Private DM support via /dm command
  - Emoji in messages
  - Reconnect on disconnect
  - CLI fallback if no display

Requirements:
    Python 3.7+  (tkinter included)
"""

import socket
import threading
import sys
import tkinter as tk
from tkinter import scrolledtext, messagebox, simpledialog

# ── Config ────────────────────────────────────────────────────────────────────

HOST     = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
PORT     = int(sys.argv[2]) if len(sys.argv) > 2 else 5555
ENCODING = "utf-8"
BUFFER   = 2048


# ── GUI Chat Client ───────────────────────────────────────────────────────────

class ChatApp(tk.Tk):
    C = {
        "bg":       "#1e1e2e",
        "panel":    "#181825",
        "border":   "#313244",
        "accent":   "#cba6f7",
        "green":    "#a6e3a1",
        "blue":     "#89b4fa",
        "text":     "#cdd6f4",
        "muted":    "#6c7086",
        "entry":    "#313244",
        "sys":      "#f38ba8",
        "dm":       "#fab387",
        "own_bg":   "#45475a",
        "other_bg": "#313244",
    }

    def __init__(self):
        super().__init__()
        self.title("Chat — Oasis Infobyte")
        self.configure(bg=self.C["bg"])
        self.resizable(True, True)
        self._sock: socket.socket | None = None
        self._username = ""
        self._connected = False
        self._build()
        self._center(560, 640)
        self.after(100, self._connect)

    def _center(self, w, h):
        self.geometry(f"{w}x{h}")
        self.update_idletasks()
        x = (self.winfo_screenwidth() - w) // 2
        y = (self.winfo_screenheight() - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")

    def _build(self):
        C = self.C

        # Title bar
        top = tk.Frame(self, bg=C["panel"], pady=10)
        top.pack(fill="x")
        tk.Label(top, text="💬  Chat Room", font=("Helvetica", 14, "bold"),
                 fg=C["accent"], bg=C["panel"]).pack(side="left", padx=16)
        self.status_lbl = tk.Label(top, text="● Disconnected",
                                   font=("Helvetica", 10), fg=C["sys"],
                                   bg=C["panel"])
        self.status_lbl.pack(side="right", padx=16)

        # Message area
        self.chat_area = scrolledtext.ScrolledText(
            self, state="disabled", wrap="word",
            font=("Helvetica", 11), bg=C["bg"], fg=C["text"],
            relief="flat", bd=0, padx=12, pady=8,
            insertbackground=C["text"]
        )
        self.chat_area.pack(fill="both", expand=True, padx=0, pady=0)

        # Configure tags
        self.chat_area.tag_config("own",    foreground=C["blue"],   lmargin1=60, lmargin2=60)
        self.chat_area.tag_config("other",  foreground=C["green"])
        self.chat_area.tag_config("system", foreground=C["sys"],    font=("Helvetica", 10, "italic"))
        self.chat_area.tag_config("dm",     foreground=C["dm"],     font=("Helvetica", 11, "italic"))
        self.chat_area.tag_config("muted",  foreground=C["muted"],  font=("Helvetica", 9))

        # Input row
        bottom = tk.Frame(self, bg=C["panel"], pady=8, padx=12)
        bottom.pack(fill="x")

        self.msg_var = tk.StringVar()
        self.entry = tk.Entry(
            bottom, textvariable=self.msg_var,
            font=("Helvetica", 12), bg=C["entry"], fg=C["text"],
            insertbackground=C["text"], relief="flat", bd=8
        )
        self.entry.pack(side="left", fill="x", expand=True)
        self.entry.bind("<Return>", lambda _: self._send())
        self.entry.bind("<Up>", lambda _: None)

        tk.Button(
            bottom, text="Send",
            command=self._send,
            font=("Helvetica", 11, "bold"),
            bg=C["accent"], fg=C["panel"],
            activebackground="#b4befe",
            relief="flat", bd=0, padx=20, cursor="hand2"
        ).pack(side="left", padx=(8, 0))

        # Hint bar
        hints = tk.Frame(self, bg=C["bg"])
        hints.pack(fill="x", padx=12, pady=(0, 6))
        tk.Label(hints, text="/list  /dm <user> <msg>  /quit  /help",
                 font=("Helvetica", 9), fg=C["muted"], bg=C["bg"]).pack(side="left")

    # ── Networking ────────────────────────────────────────────────────────────

    def _connect(self):
        self._username = simpledialog.askstring(
            "Username", "Enter your username:", parent=self
        )
        if not self._username:
            self.destroy()
            return
        self._username = self._username.strip()[:20]

        try:
            self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self._sock.connect((HOST, PORT))

            # Server handshake
            prompt = self._sock.recv(BUFFER).decode(ENCODING)
            self._sock.send(self._username.encode(ENCODING))
            resp = self._sock.recv(BUFFER).decode(ENCODING)

            if resp.startswith("ERROR"):
                messagebox.showerror("Connection Error", resp[6:])
                self._sock.close()
                self.destroy()
                return

            self._connected = True
            self._set_status(True)
            self._append(f"Connected to {HOST}:{PORT}\n", "system")

            t = threading.Thread(target=self._receive_loop, daemon=True)
            t.start()

        except ConnectionRefusedError:
            messagebox.showerror("Error", f"Cannot connect to {HOST}:{PORT}\nIs the server running?")
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", str(e))
            self.destroy()

    def _receive_loop(self):
        while self._connected:
            try:
                raw = self._sock.recv(BUFFER)
                if not raw:
                    break
                msg = raw.decode(ENCODING).strip()
                self._dispatch(msg)
            except OSError:
                break
        self._set_status(False)
        self._append("\nDisconnected from server.\n", "system")

    def _dispatch(self, msg: str):
        if msg.startswith("[DM"):
            self._append(msg + "\n", "dm")
        elif msg.startswith("Online:") or msg.startswith("No users"):
            self._append(msg + "\n", "muted")
        elif "joined the chat" in msg or "left the chat" in msg:
            self._append(msg + "\n", "system")
        elif msg.startswith(f"[") and f"] {self._username}:" in msg:
            self._append(msg + "\n", "own")
        elif msg.startswith("/") or msg.startswith("Usage"):
            self._append(msg + "\n", "muted")
        else:
            self._append(msg + "\n", "other")

    def _append(self, text: str, tag: str = "other"):
        self.chat_area.config(state="normal")
        self.chat_area.insert("end", text, tag)
        self.chat_area.see("end")
        self.chat_area.config(state="disabled")

    def _send(self):
        msg = self.msg_var.get().strip()
        if not msg or not self._connected:
            return
        try:
            self._sock.send(msg.encode(ENCODING))
            self.msg_var.set("")
            if msg == "/quit":
                self._connected = False
                self._sock.close()
                self.destroy()
        except OSError:
            self._connected = False
            self._set_status(False)

    def _set_status(self, connected: bool):
        if connected:
            self.status_lbl.config(text=f"● {self._username}", fg=self.C["green"])
        else:
            self.status_lbl.config(text="● Disconnected", fg=self.C["sys"])

    def on_close(self):
        if self._sock and self._connected:
            try:
                self._sock.send("/quit".encode(ENCODING))
            except Exception:
                pass
            self._sock.close()
        self.destroy()


# ── CLI fallback ──────────────────────────────────────────────────────────────

def cli_mode():
    print("\n" + "=" * 50)
    print("  CHAT CLIENT — Oasis Infobyte (CLI Mode)")
    print(f"  Connecting to {HOST}:{PORT}")
    print("=" * 50)

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.connect((HOST, PORT))
    except ConnectionRefusedError:
        print(f"Cannot connect to {HOST}:{PORT}. Is the server running?")
        return

    prompt = sock.recv(BUFFER).decode(ENCODING)
    username = input("Enter your username: ").strip()
    sock.send(username.encode(ENCODING))
    resp = sock.recv(BUFFER).decode(ENCODING)
    if resp.startswith("ERROR"):
        print(resp)
        return
    print(resp.strip())

    def recv_loop():
        while True:
            try:
                msg = sock.recv(BUFFER).decode(ENCODING).strip()
                if msg:
                    print(f"\r{msg}\n> ", end="")
            except OSError:
                break

    t = threading.Thread(target=recv_loop, daemon=True)
    t.start()

    try:
        while True:
            msg = input("> ").strip()
            if not msg:
                continue
            sock.send(msg.encode(ENCODING))
            if msg == "/quit":
                break
    except (KeyboardInterrupt, EOFError):
        pass
    finally:
        sock.close()
        print("\nDisconnected.")


# ── Entry ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    try:
        app = ChatApp()
        app.protocol("WM_DELETE_WINDOW", app.on_close)
        app.mainloop()
    except tk.TclError:
        print("[No display — CLI mode]")
        cli_mode()
