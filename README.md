# Chat Application
### Oasis Infobyte - Python Programming Internship

## About
A real-time multi-user Chat Application built with 
Python using Socket Programming and Tkinter GUI.

## Features
- Real-time multi-user messaging
- Private direct messages (/dm)
- Join and leave notifications
- Color-coded message bubbles
- Online users list (/list)
- Server side message logging
- CLI fallback mode

## How to Run

### Step 1 - Start the Server
```bash
python server.py
```

### Step 2 - Start the Client (open new terminal)
```bash
python client.py
```

### Step 3 - Connect more users
Open more terminals and run:
```bash
python client.py
```

## Chat Commands
| Command | Description |
|---------|-------------|
| /list | Show online users |
| /dm username message | Private message |
| /help | Show all commands |
| /quit | Disconnect |

## Tech Stack
- Python 3
- Socket Programming
- Threading
- Tkinter (GUI)
```
