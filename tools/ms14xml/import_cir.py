import sys, time, subprocess, os
import gui, win32gui, win32process

EXE = r'C:\Program Files (x86)\National Instruments\Circuit Design Suite 14.3\multisim.exe'


def run(cir, out, extra=2.5):
    base = os.path.splitext(os.path.basename(cir))[0]
    subprocess.Popen([EXE, cir])
    h = None
    for _ in range(70):
        time.sleep(0.5)
        hs = gui.find_ms()
        if hs:
            t = win32gui.GetWindowText(hs[0])
            if base in t and 'Multisim' in t:
                h = hs[0]
                break
    if h is None:
        print('ERROR: window did not appear')
        subprocess.run(['taskkill', '/F', '/IM', 'multisim.exe'], capture_output=True)
        return False
    pid = win32process.GetWindowThreadProcessId(h)[1]
    print('window:', win32gui.GetWindowText(h))

    def mydlgs():
        return [(w, t) for (w, t) in gui.dialog_texts(0)
                if win32process.GetWindowThreadProcessId(w)[1] == pid]

    # wait until the import is really finished: all dialogs of multisim gone
    # for 5 s in a row.  Never press a key while the progress dialogs are up
    # (Enter would hit their Cancel button and abort the wiring step!).
    t0 = time.time()
    quiet = 0
    while time.time() - t0 < 200:
        if mydlgs():
            quiet = 0
            time.sleep(1.0)
            continue
        quiet += 1
        if quiet >= 5:
            break
        time.sleep(1.0)
    print('  import wait: %.1f s' % (time.time() - t0))
    time.sleep(extra)

    gui.focus(h)
    time.sleep(0.3)
    gui.tap(0x53, ('ctrl',))
    dlgs = []
    for _ in range(25):
        time.sleep(0.3)
        dlgs = mydlgs()
        if dlgs:
            break
    print('dialogs:', [(w, t) for w, t in dlgs])
    if not dlgs:
        print('ERROR: no save dialog')
        subprocess.run(['taskkill', '/F', '/IM', 'multisim.exe'], capture_output=True)
        return False
    gui.tap(0x41, ('ctrl',))
    time.sleep(0.2)
    gui.type_text(out)
    time.sleep(0.4)
    gui.tap(0x0D)
    time.sleep(1.2)
    for _ in range(3):
        left = mydlgs()
        if not left:
            break
        print('confirm dialog:', [(w, t) for w, t in left])
        gui.tap(0x0D)
        time.sleep(1.2)
    time.sleep(1.5)
    left = mydlgs()
    if left:
        print('dialogs after enter:', [(w, t) for w, t in left])
    ok = os.path.exists(out)
    print('saved:', ok, out, os.path.getsize(out) if ok else 0)
    subprocess.run(['taskkill', '/F', '/IM', 'multisim.exe'], capture_output=True)
    time.sleep(0.5)
    return ok


if __name__ == '__main__':
    run(sys.argv[1], sys.argv[2])
