import subprocess, sys, time, os
import win32gui, win32process

mode, src, dst = sys.argv[1], sys.argv[2], sys.argv[3]
outpath = sys.argv[4] if len(sys.argv) > 4 else None
log = open(sys.argv[5] if len(sys.argv) > 5 else 'cw_log.txt', 'w', encoding='utf-8')
p = subprocess.Popen([r'C:\Users\ZZT19\AppData\Local\Temp\ms_work\xmltool\cw.exe', mode, src, dst],
                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
pid = p.pid
t0 = time.time()
clicked = 0
while p.poll() is None and time.time() - t0 < 120:
    time.sleep(0.4)
    # dismiss any dialog owned by the process
    digs = []
    def cb(w, pp):
        try:
            _, wpid = win32process.GetWindowThreadProcessId(w)
            if wpid == pid and win32gui.GetClassName(w) == '#32770':
                digs.append(w)
        except Exception:
            pass
    win32gui.EnumWindows(cb, None)
    for d in digs:
        kids = []
        def cb2(w, pp):
            try:
                if win32gui.GetClassName(w) == 'Button':
                    kids.append(w)
            except Exception:
                pass
        win32gui.EnumChildWindows(d, cb2, None)
        for b in kids:
            win32gui.PostMessage(b, 0x00F5, 0, 0)
        clicked += 1
try:
    out = p.communicate(timeout=20)[0]
except Exception:
    p.kill()
    out = b''
log.write((out or b'').decode('gbk', 'replace'))
log.write('\nclicked dialogs: %d\n' % clicked)
log.close()
print('exit', p.returncode, 'dialogs', clicked, 'dst exists', os.path.exists(dst))
