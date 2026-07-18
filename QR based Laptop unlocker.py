import tkinter as tk
from tkinter import messagebox
from PIL import ImageTk,Image
import qrcode
import json
import requests
import PIL
import time
import threading
from pynput import keyboard as kb
import ctypes
import ctypes.wintypes

WH_KEYBOARD_LL = 13
WM_KEYDOWN = 0x0100
WM_SYSKEYDOWN = 0x0104
VK_LWIN = 0x5B
VK_RWIN = 0x5C

user32 = ctypes.windll.user32

HOOKPROC = ctypes.WINFUNCTYPE(
    ctypes.c_long,
    ctypes.c_int,
    ctypes.wintypes.WPARAM,
    ctypes.wintypes.LPARAM
)

# topic = "nature"

# url = f"https://source.unsplash.com/600x400/?{topic}"

# img_data = requests.get(url).content

# with open("image.jpg", "wb") as f:
#     f.write(img_data)
#     print("Saved")

def keyboard_hook(nCode, wParam, lParam):
    if nCode >= 0:
        vk_code = ctypes.cast(lParam,
                  ctypes.POINTER(ctypes.c_ulong))[0]
        if wParam in (WM_KEYDOWN, WM_SYSKEYDOWN):
            if vk_code in (VK_LWIN, VK_RWIN):
                return 1
    return user32.CallNextHookEx(None, nCode, wParam, lParam)

hook_callback = HOOKPROC(keyboard_hook)

def start_hook():
    hook = user32.SetWindowsHookExW(
        WH_KEYBOARD_LL,
        hook_callback,
        None,
        0
    )
    if not hook:
        return
    msg = ctypes.wintypes.MSG()
    while user32.GetMessageW(ctypes.byref(msg), None, 0, 0):
        user32.TranslateMessage(ctypes.byref(msg))
        user32.DispatchMessageW(ctypes.byref(msg))

def stop():
    window.destroy()


def update_clock():
    current_time = time.strftime("%H:%M:%S")  # "14:35:22"
    clock_label.config(text=current_time)
    window.after(1000, update_clock)  # call again after 1 second


def on_key_press(key):
    # Block Windows key only
    if key in (kb.Key.cmd, kb.Key.cmd_r):
        return False  # suppress

def start_key_blocker():
    listener = kb.Listener(on_press=on_key_press)
    listener.daemon = True
    listener.start()
    return listener


with open("config.json") as f:
    loaded = json.load(f)
    token = loaded["secret_token"]
    password = loaded["password"]

def re_enable():
    num1.config(state='normal')

def get_em():
    val1 = num1.get()   
    num1.delete(0,tk.END)
    # print(val1)
    global x
    if val1 == password:
        status_label.config(text="ACCESS GRANTED",fg="green")
        window.after(1000,stop)
    else:
        x += 1
        if x > 2:
            status_label.config(text="SYSTEM LOCKED FOR 10 SECONDS",fg="red")
            num1.config(state='disabled')
            window.after(10000,re_enable)
            x = 0
            return #so now access denied wont be shown
        status_label.config(text="ACCESS DENIED",fg="red")

def qr_generator(data):
    qr = qrcode.QRCode(
        version = None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size = 10,
        border = 4
    )

    qr.add_data(data)

    qr.make(fit = True)

    img = qr.make_image(fill_color = "black",back_color = "white")
    return img

def cam_thread():
    import cv2
    import time
    import os
    import json
    import subprocess
    from pyzbar.pyzbar import decode

# ── Load config ─────────────────────────────────────────
    if os.path.exists("config.json"):
        with open("config.json", "r") as f:
            config = json.load(f)
            PHONE_IP      = config["phone_ip"]
            PORT          = config["port"]
            SECRET_TOKEN  = config["secret_token"]
            PASSWORD      = config["password"]
            COOLDOWN      = config["cooldown"]  
    else:
        print("config.json not found. Exiting.")
        exit()

    # ── Stream URL ───────────────────────────────────────────
    stream_url = f"http://{PHONE_IP}:{PORT}/video"

    # ── State tracking ───────────────────────────────────────
    state = "SCANNING"
    last_unlock_time = 0

    # ── Colours (BGR) ────────────────────────────────────────
    GREEN  = (0, 255, 0)
    RED    = (0, 0, 255)
    YELLOW = (0, 255, 255)
    WHITE  = (255, 255, 255)

    # ────────────────────────────────────────────────────────
    # FUNCTIONS
    # ────────────────────────────────────────────────────────

    def connect(url):
        print(f"Connecting to {url}...")
        cap = cv2.VideoCapture(url)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        if cap.isOpened():
            print("Connected!")
            return cap
        print("Failed to connect")
        return None

    def get_latest_frame(cap):
        for _ in range(4):
            cap.grab()
        ret, frame = cap.retrieve()
        return ret, frame

    def preprocess(frame):
        gray    = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        thresh  = cv2.adaptiveThreshold(blurred, 255,
                                        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                        cv2.THRESH_BINARY, 11, 2)
        return thresh

    def multiscale(frame):
        for i in [1.0, 0.75, 0.5]:
            w = int(frame.shape[1] * i)
            h = int(frame.shape[0] * i)
            resized   = cv2.resize(frame, (w, h), interpolation=cv2.INTER_AREA)
            processed = preprocess(resized)
            results   = decode(processed)
            if results:
                return results
        return []


    import time

    def unlock_windows():
        unlock_flag[0] = True


    def try_unlock():
        # """Returns True if unlock fired, False if cooldown active"""
        # global last_unlock_time
        # elapsed = time.time() - last_unlock_time

        # if elapsed < COOLDOWN:
        #     remaining = COOLDOWN - elapsed
        #     print(f"Cooldown active — {remaining:.1f}s remaining")
        #     return False
        unlock_windows()
        # last_unlock_time = time.time()
        return True

    # def draw_status(frame, text, color):
    #     """Draw status text at top of frame"""
    #     cv2.putText(frame, text, (20, 40),
    #                 cv2.FONT_HERSHEY_SIMPLEX, 1.0, color, 2)

    def draw_box(frame, obj, color):
        """Draw bounding box around detected QR"""
        l = obj.rect.left
        t = obj.rect.top
        w = obj.rect.width
        h = obj.rect.height
        cv2.rectangle(frame, (l, t), (l+w, t+h), color, 3)

    # ────────────────────────────────────────────────────────
    # MAIN
    # ────────────────────────────────────────────────────────

    cap = connect(stream_url)
    while cap is None:
        print("Could not connect. Check IP and WiFi.")
        print("Retrying....")
        cap = connect(stream_url)

    while True:
        ret, frame = get_latest_frame(cap)

        # ── Handle disconnection ─────────────────────────────
        if not ret:
            state = "DISCONNECTED"
            print("Stream lost. Reconnecting in 3s...")
            cap.release()
            time.sleep(3)
            cap = connect(stream_url)
            if cap is None:
                print("Reconnect failed. Exiting.")
                break
            continue

        # ── QR Detection ─────────────────────────────────────
        decoded_objects = multiscale(frame)

        if not decoded_objects:
            # Nothing detected — reset to scanning
            state = "SCANNING"
            # draw_status(frame, "SCANNING...", WHITE)

        for obj in decoded_objects:
            text = obj.data.decode("utf-8")

            if text == SECRET_TOKEN:
                # Correct token — attempt unlock
                unlocked = try_unlock()

                if unlocked:
                    state = "GRANTED"
                    draw_box(frame, obj, GREEN)
                    # draw_status(frame, "ACCESS GRANTED", GREEN)
                else:
                    state = "COOLDOWN"
                    elapsed   = time.time() - last_unlock_time
                    remaining = COOLDOWN - elapsed
                    draw_box(frame, obj, YELLOW)
                    # draw_status(frame, f"COOLDOWN {remaining:.1f}s", YELLOW)
            else:
                # Wrong token
                state = "DENIED"
                draw_box(frame, obj, RED)
                # draw_status(frame, "ACCESS DENIED", RED)

        # ── Display ──────────────────────────────────────────
        # cv2.imshow("Vision Auth", frame)

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()


def check_unlock():
    if unlock_flag[0]:
        unlock_flag[0] = False   # reset flag
        # QR was detected — unlock the window
        status_label.config(text="ACCESS GRANTED",fg="green")
        window.after(1000,stop)
        return
    
    # Check again after 100ms
    window.after(100, check_unlock)

window = tk.Tk()
x = 0
t = threading.Thread(target=start_hook)
t.daemon = True
t.start()
key_listener = start_key_blocker()
# bg = ImageTk.PhotoImage(Image.open("image.jpg"))
# tk.Label(window,image=bg).place(x=0,y=0,relwidth=1,relheight=1)
pil_image = qr_generator(token)
tk_image = ImageTk.PhotoImage(pil_image)
unlock_flag = [False]
thread = threading.Thread(target=cam_thread)
thread.daemon = True
thread.start()
top_frame = tk.Frame(window,bg="black")
top_frame.pack(pady=20,side="top")
top_frame_2 = tk.Frame(window,bg="black")
top_frame_2.pack(pady=20,side="top",anchor="w")
window.attributes('-topmost',True)
heading = tk.Label(top_frame,text="VISION AUTH",fg="white",bg="black",font=('Helvetica', 40, 'bold'))
heading.pack()
author = tk.Label(top_frame,text="by Atul😁",fg="white",bg="black",font=('Helvetica', 15, 'bold'))
author.pack(side="right")
middle_frame = tk.Frame(window,bg="black")
middle_frame.pack(side="top")
instruction = tk.Label(middle_frame,text="Enter PIN or Scan QR with Dev's Phone",fg = "white",bg = "black",font=('Helvetica', 15))
instruction.pack(side="top",pady = 40)
middle_frame_2 = tk.Frame(window,bg="black")
middle_frame_2.pack(side="left")
middle_frame_3 = tk.Frame(window,bg="black")
middle_frame_3.pack(side="right")
bottom_frame = tk.Frame(window,bg="black")
bottom_frame.pack(side="bottom")
status_label = tk.Label(bottom_frame,text="",bg="black",fg="white",font=('Helvetica', 25,'bold'))
status_label.pack()
qr = tk.Label(middle_frame_3,image=tk_image)
qr.pack(padx=40)
PIN_Label = tk.Label(middle_frame_2,text="Enter PIN",fg="white",bg="black",font=('Helvetica', 15))
PIN_Label.pack(side="top",padx=40)
num1 = tk.Entry(middle_frame_2,show='*',font=('Helvetica', 18),width=20)
num1.pack(side="top",padx=60)
num1.focus()
check_unlock()
button = tk.Button(middle_frame_2,text="Submit",command=get_em)
button.pack(side="bottom",pady=20)
# window.bind('<Escape>', lambda e: window.destroy())
window.bind('<Return>', lambda e: get_em())
window.bind('<Alt_L>', lambda e: 'break')
window.bind('<Alt_R>', lambda e: 'break')
window.bind('<Alt-F4>', lambda e: 'break')
window.bind('<Alt-Tab>', lambda e: 'break')
window.bind('<Super_L>', lambda e: 'break')
window.bind('<Super_R>', lambda e: 'break')
window.attributes('-fullscreen', True)
window.configure(bg = "black")
clock_label = tk.Label(top_frame_2,text="",bg="black",fg="white",font=('Helvetica', 20))
clock_label.pack(side="right",padx=10)
update_clock()
window.grab_set()
window.mainloop()