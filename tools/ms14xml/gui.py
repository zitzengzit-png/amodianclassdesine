import time, ctypes
import win32gui, win32con, win32api, win32clipboard, win32process

VK = {'ctrl': 0x11, 'shift': 0x10, 'alt': 0x12, 'enter': 0x0D, 'esc': 0x1B,
      'tab': 0x09, 'f12': 0x7B, 'delete': 0x2E}


def find_ms():
    found = []

    def cb(w, p):
        if win32gui.GetClassName(w) == 'Multisim14.3':
            found.append(w)
    win32gui.EnumWindows(cb, None)
    return found


def focus(h):
    u = ctypes.windll.user32
    win32gui.ShowWindow(h, 9)
    time.sleep(0.3)
    fg = win32gui.GetForegroundWindow()
    ft = win32process.GetWindowThreadProcessId(fg)[0]
    my = win32api.GetCurrentThreadId()
    try:
        u.AttachThreadInput(my, ft, True)
        u.BringWindowToTop(h)
        u.SetForegroundWindow(h)
        u.AttachThreadInput(my, ft, False)
    except Exception as e:
        print('fg err', e)
    time.sleep(0.5)


def tap(vk, mods=()):
    for m in mods:
        win32api.keybd_event(VK[m], 0, 0, 0)
    time.sleep(0.05)
    win32api.keybd_event(vk, 0, 0, 0)
    time.sleep(0.05)
    win32api.keybd_event(vk, 0, win32con.KEYEVENTF_KEYUP, 0)
    for m in reversed(mods):
        win32api.keybd_event(VK[m], 0, win32con.KEYEVENTF_KEYUP, 0)
    time.sleep(0.2)


def set_clip(s):
    win32clipboard.OpenClipboard()
    win32clipboard.EmptyClipboard()
    win32clipboard.SetClipboardText(s, win32con.CF_UNICODETEXT)
    win32clipboard.CloseClipboard()


def type_text(s):
    set_clip(s)
    tap(0x56, ('ctrl',))


def dialog_texts(h=0):
    out = []

    def cb(w, p):
        try:
            if win32gui.IsWindowVisible(w):
                if win32gui.GetClassName(w) == '#32770':
                    out.append((w, win32gui.GetWindowText(w)))
        except Exception:
            pass
    win32gui.EnumWindows(cb, None)
    return out


def child_edits(h):
    out = []

    def cb(w, p):
        try:
            out.append((w, win32gui.GetClassName(w), win32gui.GetWindowText(w),
                        win32gui.GetWindowRect(w)))
        except Exception:
            pass
    win32gui.EnumChildWindows(h, cb, None)
    return out
