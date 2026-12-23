import os, shutil, subprocess, sys, time

SRC = r'D:\模电课程设计\sim'
OUT = r'D:\模电课程设计\sim\preview'
WORK = r'C:\Users\ZZT19\AppData\Local\Temp\ms_work\v8'
PS = r'C:\Windows\SysWOW64\WindowsPowerShell\v1.0\powershell.exe'
SCRIPT = r'C:\Users\ZZT19\AppData\Local\Temp\ms_work\getimage.ps1'
os.makedirs(OUT, exist_ok=True)
os.makedirs(WORK, exist_ok=True)

names = sys.argv[1:] or ['filter_8th', 'filter_9th', 'preamp', 'summer',
                         'poweramp', 'sinegen', 'system']
log = open(os.path.join(WORK, 'export_log.txt'), 'w', encoding='utf-8')
for n in names:
    src = os.path.join(SRC, n + '.ms14')
    w = os.path.join(WORK, n + '.ms14')
    png_w = os.path.join(WORK, n + '.png')
    shutil.copyfile(src, w)
    if os.path.exists(png_w):
        os.remove(png_w)
    subprocess.run(['taskkill', '/F', '/IM', 'multisim.exe'], capture_output=True)
    r = subprocess.run([PS, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', SCRIPT,
                        '-ms14', w, '-png', png_w], capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    ok = os.path.exists(png_w)
    log.write('%s -> %s\n' % (n, ok))
    log.flush()
    if ok:
        shutil.copyfile(png_w, os.path.join(OUT, n + '.png'))
    subprocess.run(['taskkill', '/F', '/IM', 'multisim.exe'], capture_output=True)
log.write('DONE\n')
log.close()
print('done')
