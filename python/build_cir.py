"""build_cir.py - generate the SPICE netlists (.cir) that Multisim imports
to draw the schematics (sim/cir/*.cir).

NOTE: Multisim's SPICE-netlist importer has a quirk: several instances of
the *same* op-amp model overwrite each other.  Giving every LM324 section a
different LM324-family part name (LM324, LM324D, LM324AD, LM324N, LM324AN,
LM324A, LM324J, LM324M, LM324P) works around it - electrically identical
parts.  Op-amp pin order of the Multisim LM324 symbol is:
    X<name> <IN-> <IN+> <OUT> <VS+> <VS-> <model>
"""
import os

OUT = os.path.join(os.path.dirname(__file__), '..', 'sim', 'cir')
os.makedirs(OUT, exist_ok=True)

HDR = ["VCC vcc 0 DC 12", "VEE vee 0 DC -12"]


SWAP_MODELS = {'LM324D', 'LM324N', 'LM324J', 'LM324M'}


def fix_pin_order(lines):
    """Multisim LM324D/N/J/M have pin order (IN+, IN-, VS+, VS-, OUT) while
    LM324/A/AD/AN/P use (IN-, IN+, OUT, VS+, VS-).  All lines below are
    written as:  X<name> <IN-> <IN+> <OUT> vcc vee <model>  -> re-order for
    the swapped family so that the schematic ends up correctly wired."""
    out = []
    for l in lines:
        p = l.split()
        if len(p) == 7 and p[0].startswith('X') and p[6] in SWAP_MODELS:
            l = ' '.join([p[0], p[2], p[1], p[4], p[5], p[3], p[6]])
        out.append(l)
    return out


def write(name, title, lines):
    lines = fix_pin_order(lines)
    path = os.path.join(OUT, name)
    with open(path, 'w', encoding='ascii') as f:
        f.write(title + '\n')
        f.write('\n'.join(lines) + '\n.END\n')
    print('written', path)


# ---------------------------------------------------------------------
# 8th order Butterworth LPF (MFB), 4 stages, LM324
# ---------------------------------------------------------------------
L8 = ["V1 in 0 AC 1"] + HDR + [
    "R11 in a1 7.8k", "R12 o1 a1 7.8k", "R13 a1 b1 3.9k",
    "C11 b1 o1 10n", "C12 a1 0 20.79n",
    "XU1 b1 0 o1 vcc vee LM324",
    "R21 o1 a2 6.62k", "R22 o2 a2 6.62k", "R23 a2 b2 3.31k",
    "C21 b2 o2 10n", "C22 a2 0 28.93n",
    "XU2 b2 0 o2 vcc vee LM324D",
    "R31 o2 a3 4.42k", "R32 o3 a3 4.42k", "R33 a3 b3 2.21k",
    "C31 b3 o3 10n", "C32 a3 0 64.8n",
    "XU3 b3 0 o3 vcc vee LM324AD",
    "R41 o3 a4 1550", "R42 o4 a4 1550", "R43 a4 b4 776.3",
    "C41 b4 o4 10n", "C42 a4 0 525.43n",
    "XU4 b4 0 o4 vcc vee LM324N",
    "RL o4 0 100k",
]
write('filter_8th.cir', '8th-order Butterworth LPF, MFB, f0=2kHz, LM324', L8)

# ---------------------------------------------------------------------
# 9th order Butterworth LPF (MFB): 1st order RC + buffer + 4 MFB, LM324
# ---------------------------------------------------------------------
L9 = ["V1 in 0 AC 1"] + HDR + [
    "R01 in n0 8.2k", "C01 n0 0 10n",
    "XU1 o0 n0 o0 vcc vee LM324",
    "R11 o0 a1 7.5k", "R12 o1 a1 7.5k", "R13 a1 b1 3.9k",
    "C11 b1 o1 10n", "C12 a1 0 22n",
    "XU2 b1 0 o1 vcc vee LM324D",
    "R21 o1 a2 6.2k", "R22 o2 a2 6.2k", "R23 a2 b2 3.0k",
    "C21 b2 o2 10n", "C22 a2 0 33n",
    "XU3 b2 0 o2 vcc vee LM324AD",
    "R31 o2 a3 3.3k", "R32 o3 a3 3.3k", "R33 a3 b3 2.4k",
    "C31 b3 o3 10n", "C32 a3 0 82n",
    "XU4 b3 0 o3 vcc vee LM324N",
    "R41 o3 a4 1.2k", "R42 o4 a4 1.2k", "R43 a4 b4 750",
    "C41 b4 o4 10n", "C42 a4 0 680n",
    "XU5 b4 0 o4 vcc vee LM324AN",
    "RL o4 0 100k",
]
write('filter_9th.cir', '9th-order Butterworth LPF, MFB, f0=2kHz, LM324', L9)

# ---------------------------------------------------------------------
# audio pre-amplifier: 3 x inverting 6.7 = 300, 20 Hz - 20 kHz
# ---------------------------------------------------------------------
PRE = ["V1 in 0 AC 1"] + HDR + [
    "C11 in p1 22u", "R11 p1 n1 2k", "R12 n1 o1 13.4k",
    "XU1 0 n1 o1 vcc vee LM324",
    "C21 o1 p2 22u", "R21 p2 n2 2k", "R22 n2 o2 13.4k",
    "XU2 0 n2 o2 vcc vee LM324D",
    "C31 o2 p3 22u", "R31 p3 n3 2k", "R32 n3 o3 13.4k",
    "XU3 0 n3 o3 vcc vee LM324AD",
    "RL o3 0 100k",
]
write('preamp.cir', 'audio pre-amplifier, 3 x 6.7 = 300, LM324', PRE)

# ---------------------------------------------------------------------
# summing amplifier: voice + 4 kHz noise, 10k/10k/10k
# ---------------------------------------------------------------------
SUM = ["V1 v1 0 AC 1", "V2 v2 0 AC 1"] + HDR + [
    "R11 v1 vn 10k", "R12 v2 vn 10k", "R13 vn out 10k",
    "XU1 0 vn out vcc vee LM324",
    "RL out 0 10k",
]
write('summer.cir', 'summing amplifier (inverting, R=10k), LM324', SUM)

# ---------------------------------------------------------------------
# power amplifier: LM324 x20 + BD139/BD140 class-AB, 8 ohm, 0.5 W
# ---------------------------------------------------------------------
PA = ["V1 in 0 AC 1"] + HDR + [
    "Rbias non 0 100k",
    "Rg fb 0 1k", "Rf fb out 19k",
    "XU1 non fb ob vcc vee LM324",
    "Rup vcc b1 2.2k",
    "D1 b1 ob 1N4148",
    "D2 ob b2 1N4148",
    "Rdn b2 vee 2.2k",
    "Q1 vcc b1 e1 BD139",
    "Q2 vee b2 e2 BD140",
    "RE1 e1 out 0.22", "RE2 e2 out 0.22",
    "RL out 0 8",
]
write('poweramp.cir', 'power amplifier, LM324 + BD139/BD140, 8 ohm 0.5 W', PA)

# ---------------------------------------------------------------------
# 4 kHz Wien-bridge sine generator + output buffer
# ---------------------------------------------------------------------
OSC = ["VCC vcc 0 DC 12", "VEE vee 0 DC -12"] + [
    "Rg fb 0 10k",
    "Rf1 o m1 20k", "Rf2 m1 fb 6.8k",
    "RS o dn 47k",
    "D1 dn d1a 1N4148", "D2 d1a fb 1N4148",
    "D3 fb d2a 1N4148", "D4 d2a dn 1N4148",
    "Rw1 o x 3.9k", "Cw1 x vp 10n",
    "Rw2 vp 0 3.9k", "Cw2 vp 0 10n",
    "XU1 vp fb o vcc vee LM324",
    "XU2 buf o buf vcc vee LM324D",
    "RL buf 0 10k",
]
write('sinegen.cir', '4 kHz Wien-bridge sine generator, LM324', OSC)

# ---------------------------------------------------------------------
# whole system: voice -> preamp x300 -> summer (+4k noise) -> 8th LPF
#               -> power amp -> 8 ohm speaker
# ---------------------------------------------------------------------
SYS = ["V1 vin 0 AC 1", "V2 noise 0 AC 1"] + HDR + [
    # ---- preamp (3 x 6.7) ----
    "CP11 vin p1 22u", "RP11 p1 n1 2k", "RP12 n1 po1 13.4k",
    "XU1 0 n1 po1 vcc vee LM324",
    "CP21 po1 p2 22u", "RP21 p2 n2 2k", "RP22 n2 po2 13.4k",
    "XU2 0 n2 po2 vcc vee LM324D",
    "CP31 po2 p3 22u", "RP31 p3 n3 2k", "RP32 n3 po3 13.4k",
    "XU3 0 n3 po3 vcc vee LM324AD",
    # ---- summing amplifier ----
    "RS1 po3 vn 10k", "RS2 noise vn 10k", "RS3 vn s_out 10k",
    "XU4 0 vn s_out vcc vee LM324N",
    # ---- 8th order LPF ----
    "RF11 s_out a1 7.8k", "RF12 f1 a1 7.8k", "RF13 a1 b1 3.9k",
    "CF11 b1 f1 10n", "CF12 a1 0 20.79n",
    "XU5 b1 0 f1 vcc vee LM324AN",
    "RF21 f1 a2 6.62k", "RF22 f2 a2 6.62k", "RF23 a2 b2 3.31k",
    "CF21 b2 f2 10n", "CF22 a2 0 28.93n",
    "XU6 b2 0 f2 vcc vee LM324A",
    "RF31 f2 a3 4.42k", "RF32 f3 a3 4.42k", "RF33 a3 b3 2.21k",
    "CF31 b3 f3 10n", "CF32 a3 0 64.8n",
    "XU7 b3 0 f3 vcc vee LM324J",
    "RF41 f3 a4 1550", "RF42 f4 a4 1550", "RF43 a4 b4 776.3",
    "CF41 b4 f4 10n", "CF42 a4 0 525.43n",
    "XU8 b4 0 f4 vcc vee LM324M",
    # ---- power amplifier ----
    "Rbias f4 0 100k",
    "Rg fb 0 1k", "Rf fb spk 19k",
    "XU9 f4 fb ob vcc vee LM324P",
    "Rup vcc qb1 2.2k",
    "DS1 qb1 ob 1N4148",
    "DS2 ob qb2 1N4148",
    "Rdn qb2 vee 2.2k",
    "Q1 vcc qb1 qe1 BD139",
    "Q2 vee qb2 qe2 BD140",
    "RE1 qe1 spk 0.22", "RE2 qe2 spk 0.22",
    "RSPK spk 0 8",
]
write('system.cir', 'complete audio chain: preamp+summer+8th LPF+poweramp', SYS)

