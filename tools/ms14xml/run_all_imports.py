import os, shutil, sys, time

SRC = r'D:\模电课程设计\sim\cir'
DST = r'D:\模电课程设计\sim'
WORK = r'C:\Users\ZZT19\AppData\Local\Temp\ms_work\gen'
LOG = r'C:\Users\ZZT19\AppData\Local\Temp\ms_work\import_log.txt'
os.makedirs(WORK, exist_ok=True)
os.chdir(r'C:\Users\ZZT19\AppData\Local\Temp\ms_work')
sys.path.insert(0, r'C:\Users\ZZT19\AppData\Local\Temp\ms_work')
import import_cir

log = open(LOG, 'w', encoding='utf-8')


def L(s):
    log.write(s + '\n')
    log.flush()
    print(s)


names = sys.argv[1:] or [f[:-4] for f in sorted(os.listdir(SRC)) if f.endswith('.cir')]
for name in names:
    cir = os.path.join(WORK, name + '.cir')
    shutil.copyfile(os.path.join(SRC, name + '.cir'), cir)
    out = os.path.join(WORK, name + '.ms14')
    if os.path.exists(out):
        os.remove(out)
    L('=== import ' + name)
    try:
        ok = import_cir.run(cir, out)
    except Exception as e:
        L('EXC ' + repr(e))
        ok = False
    L('%s -> %s' % (name, 'OK' if ok else 'FAIL'))
    if ok:
        dst = os.path.join(DST, name + '.ms14')
        shutil.copyfile(out, dst)
        L('copied to ' + dst + ' (%d bytes)' % os.path.getsize(dst))
L('ALL DONE')
