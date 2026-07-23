# Vision-Auth 🔐
### Computer Vision Laptop Security System

> A Python-based two-factor authentication system that uses your smartphone camera and computer vision to secure laptop access through QR code scanning and PIN verification.

---

## What Is This?

Vision-Auth is a custom security layer built entirely in Python that sits on top of the Windows login system. Upon startup, it displays a fullscreen lock screen that blocks all standard escape routes — keyboard shortcuts, window closing, and system key combinations.

The user can unlock via two methods:
- 📱 **QR Code** — scan a session-specific QR code using a smartphone camera over WiFi
- 🔢 **PIN** — enter a numeric PIN directly on the lock screen

---

## Features

- 🖥️ **Fullscreen Lock Screen** — blocks Win key, Alt+F4, and all standard escape routes
- 📷 **Live QR Detection** — connects to phone camera via IP Webcam (MJPEG stream over WiFi)
- 🔍 **Computer Vision Pipeline** — grayscale → Gaussian blur → adaptive thresholding → multiscale QR decode
- 🔢 **PIN Authentication** — numeric fallback with lockout after 3 wrong attempts
- ⏱️ **10-Second Lockout** — after 3 consecutive wrong PINs
- 📋 **Attempt Logging** — wrong attempts logged with timestamps
- ⚙️ **JSON Config** — all settings (IP, port, token, password, cooldown) loaded from config file
- 🧵 **Multithreaded** — GUI and camera run on separate threads simultaneously

---

## Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.13 |
| GUI | tkinter |
| Computer Vision | OpenCV (cv2) |
| QR Detection | PyZbar |
| QR Generation | qrcode + Pillow |
| Networking | IP Webcam (Android) over WiFi — MJPEG stream |
| Threading | Python `threading` module |
| Automation | PyAutoGUI, ctypes Windows API |
| Config | JSON |
| Security | pynput / ctypes low-level keyboard hooks |

---

## Architecture

```
┌─────────────────────────────────────────────┐
│              vision_auth.py                 │
│                                             │
│  ┌─────────────────┐  ┌──────────────────┐  │
│  │   Main Thread   │  │  Camera Thread   │  │
│  │                 │  │                  │  │
│  │  tkinter GUI    │  │  IP Webcam       │  │
│  │  PIN input      │  │  → cap.read()    │  │
│  │  Clock update   │  │  → preprocess()  │  │
│  │  Lockout timer  │  │  → multiscale()  │  │
│  │  check_unlock() │  │  → decode()      │  │
│  │       ↑         │  │       ↓          │  │
│  │  reads flag     │  │  sets flag       │  │
│  └────────┬────────┘  └──────────────────┘  │
│           │                                 │
│      unlock_flag[0]  ←  shared variable     │
│                                             │
└─────────────────────────────────────────────┘
         ↓                    ↑
   config.json           phone stream
   secret_token     192.168.x.x:8080/video
   password
   phone_ip
```

---

## How It Works

**1. Startup**
- Config loaded from `config.json`
- Session-specific QR code generated containing secret token
- Fullscreen lock screen launched
- Camera thread starts connecting to phone stream

**2. QR Authentication**
- Android phone runs IP Webcam app on local WiFi
- Camera thread continuously captures MJPEG frames
- Each frame goes through preprocessing pipeline:
  - Grayscale conversion
  - Gaussian blur
  - Adaptive thresholding
  - Multiscale detection (100%, 75%, 50%)
- PyZbar decodes QR → token compared to secret
- Match → `unlock_flag[0] = True` → main thread unlocks

**3. PIN Authentication**
- User types PIN directly on lock screen
- 3 wrong attempts → 10-second lockout timer
- Correct PIN → unlock

**4. Unlock**
- Lock screen closes
- Desktop access restored

---

## Setup & Installation

**1. Clone the repository**
```bash
git clone https://github.com/Atul-Verma-Dev/vision-auth.git
cd vision-auth
```

**2. Install dependencies**
```bash
pip install opencv-python pyzbar qrcode pillow pyautogui pynput
```

**3. Install IP Webcam on your Android phone**

Download **IP Webcam** from the Play Store → Start Server → note the IP address shown

**4. Configure `config.json`**
```json
{
    "phone_ip": "192.168.x.x",
    "port": 8080,
    "secret_token": "your_secret_token_here",
    "password": "your_pin_here",
    "cooldown": 10
}
```

**5. Run**
```bash
python vision_auth.py
```

---

## Key Engineering Decisions

**Why tkinter over a web interface?**
Tkinter runs natively without a browser dependency. For a lock screen that needs to be always-on and lightweight, native GUI is more reliable than a web stack.

**Why a shared flag instead of direct thread communication?**
Tkinter is not thread-safe. The camera thread must never call GUI functions directly. The `unlock_flag[0]` pattern lets the camera thread signal the main thread without touching the GUI — the main thread polls the flag and handles all GUI updates.

**Why adaptive thresholding over simple thresholding?**
Simple thresholding uses one global cutoff value. Uneven lighting means parts of the QR code appear too dark or too bright. Adaptive thresholding calculates a local threshold per region — dramatically improving detection under real-world lighting conditions.

**Why multiscale detection?**
PyZbar needs to see all three finder patterns fully. When the QR fills the entire frame (too close), patterns get cut off. Running detection at 100%, 75%, and 50% scale handles both normal and close-range scanning distances.

**Why `grab_set()` + `overrideredirect()` + key hooks?**
Three layers of escape prevention working together:
- `grab_set()` — forces all input events to the lock screen window
- `overrideredirect(True)` — removes title bar and close button
- Key hooks — blocks Win key and Alt combinations at system level

---

## Known Limitations

```
Ctrl+Alt+Del    — cannot be blocked (Windows Secure Attention Sequence)
Windows PIN     — Windows 11 LogonUI is isolated from user-level input
Network         — requires phone and laptop on same WiFi network
IP address      — changes on network reconnect (use router static IP assignment)
Platform        — Windows only (ctypes Windows API calls)
```

---

## Screenshots

> <img width="1366" height="768" alt="image" src="https://github.com/user-attachments/assets/bb766c69-a5ad-450f-9e75-dbbd0523f0ff" />


---

## Disclaimer

Vision-Auth is a portfolio/learning project and is not intended as a primary security solution. It operates at the application level and cannot replace OS-level authentication. Use responsibly.

---

## Author

**Atul Verma**
— Built as a portfolio project to demonstrate computer vision, multithreading, system-level programming, and GUI development in Python.

---

*Part of a two-project portfolio alongside [Lumina](https://github.com/Atul-Verma-Dev/AI-code-reviewer) — an AI-powered code reviewer with parallel threading and SQLite history.*
