"""probe_run.py: one candidate triple per fresh Multisim COM session, with watchdog"""
import os
import shutil
import subprocess
import sys
import time

WORK = r'C:\Users\ZZT19\AppData\Local\Temp\ms_work'
PS = r'C:\Windows\SysWOW64\WindowsPowerShell\v1.0\powershell.exe'
CAND = os.path.join(WORK, 'cands_db.txt')
BASE = os.path.join(WORK, 'probe_base.ms14')
OUT = os.path.join(WORK, 'probe_result.txt')
TIMEOUT = 55


def ms_pids():
    r = subprocess.run(['powershell', '-NoProfile', '-Command',
                        "(Get-Process multisim -ErrorAction SilentlyContinue).Id -join ','"],
                       capture_output=True, text=True)
    return set(x.strip() for x in r.stdout.strip().split(',') if x.strip())


def kill(pid):
    subprocess.run(['powershell', '-NoProfile', '-Command',
                    'Stop-Process -Id %s -Force -ErrorAction SilentlyContinue' % pid],
                   capture_output=True)


log = open(OUT, 'w', encoding='utf-8', buffering=1)
cands = [l.strip() for l in open(CAND, encoding='utf-8') if l.strip()]
for line in cands:
    one = os.path.join(WORK, 'cand_one.txt')
    src = os.path.join(WORK, 'probe_one.ms14')
    dst = os.path.join(WORK, 'probe_one_out.ms14')
    logf = os.path.join(WORK, 'probe_one_log.txt')
    open(one, 'w', encoding='utf-8').write(line + '\n')
    for p in (src, dst, logf):
        if os.path.exists(p):
            os.remove(p)
    shutil.copyfile(BASE, src)
    before = ms_pids()
    t0 = time.time()
    proc = subprocess.Popen([PS, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                             os.path.join(WORK, 'probe_parts2.ps1'),
                             '-in', src, '-out', dst, '-cands', one, '-log', logf],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    status = 'ok'
    try:
        proc.wait(timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        proc.kill()
        status = 'TIMEOUT'
    for pid in (ms_pids() - before):
        kill(pid)
    time.sleep(1.5)
    txt = ''
    if os.path.exists(logf):
        txt = open(logf, encoding='utf-8', errors='replace').read()
    txt = ' | '.join(x.strip() for x in txt.splitlines() if x.strip())
    log.write('%-45s %-8s %5.0fs  %s\n' % (line, status, time.time() - t0, txt[-260:]))
    log.flush()
log.write('ALL DONE\n')
log.close()

