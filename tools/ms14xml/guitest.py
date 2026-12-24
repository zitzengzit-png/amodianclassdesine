"""guitest.py <ms14> [waitsec]: launch Multisim GUI on a file, report window titles"""
import subprocess
import sys
import time

import win32gui
import win32process

EXE = r'C:\Program Files (x86)\National Instruments\Circuit Design Suite 14.3\Multisim.exe'
f = sys.argv[1]
wait = int(sys.argv[2]) if len(sys.argv) > 2 else 22

subprocess.run(['taskkill', '/F', '/IM', 'multisim.exe'], capture_output=True)
p = subprocess.Popen([EXE, f])
print('launched pid', p.pid)
deadline = time.time() + wait
seen = []
while time.time() < deadline:
    time.sleep(2)
    out = []

    def cb(w, _):
        try:
            if win32gui.IsWindowVisible(w):
                _, pid = win32process.GetWindowThreadProcessId(w)
                t = win32gui.GetWindowText(w)
                if t:
                    out.append((pid, win32gui.GetClassName(w), t))
        except Exception:
            pass

    win32gui.EnumWindows(cb, None)
    seen = out
    rc = p.poll()
    if rc is not None:
        print('process exited with', rc, 'after', int(wait - (deadline - time.time())), 's')
        break

print('process alive:', p.poll() is None)
for pid, cls, t in seen:
    print('   win', pid, cls, '|', t)
subprocess.run(['taskkill', '/F', '/IM', 'multisim.exe'], capture_output=True)
print('killed')
