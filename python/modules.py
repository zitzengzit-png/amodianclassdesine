"""modules.py - AC models of the other blocks of the audio chain.

  * preamp   : LM324 3-stage x300 adjustable amplifier (20 Hz-20 kHz)
  * summer   : LM324 inverting summing amplifier (voice + 4 kHz noise)
  * poweramp : LM324 + BD139/BD140 class-AB, 8 ohm / 0.5 W, gain 0-20
"""
import numpy as np
from mna import Circuit, opamp_diff, IDEAL, LM324

# ---------------------------------------------------------------------
# 1. preamp : three inverting stages, each gain -6.7  -> total 300
# ---------------------------------------------------------------------
PRE_RIN = 2.0e3
PRE_RF = 13.4e3          # 6.7 x
PRE_CIN = 10e-6


def build_preamp(model=LM324, gain=1.0):
    c = Circuit()
    c.V('src', '0', gain)
    prev = 'src'
    for k in range(3):
        out = 'p%d' % (k + 1)
        a = out + '$in'
        c.C(prev, a, PRE_CIN)          # input coupling
        c.R(a, out + '$B', PRE_RIN)    # Rin
        c.R(out, out + '$B', PRE_RF)   # Rf
        c.R('0', out + '$B', 1e6)      # dc path for input bias current
        opamp_diff(c, '0', out + '$B', out, model)
        prev = out
        c.R(out, '0', 100e3)           # 100k load (next stage)
    return c, prev


# ---------------------------------------------------------------------
# 2. summer : inverting summing amplifier, 2 inputs x 10k, Rf = 10k
# ---------------------------------------------------------------------
SUM_R = 10e3
SUM_RF = 10e3


def build_summer(model=LM324):
    """inverting summer: v1, v2 -> 10k -> virtual ground (vn) ; Rf=10k to out."""
    c = Circuit()
    c.V('v1', '0', 1.0)
    c.V('v2', '0', 1.0)
    c.R('v1', 'vn', SUM_R)
    c.R('v2', 'vn', SUM_R)
    c.R('vn', 'out', SUM_RF)
    opamp_diff(c, '0', 'vn', 'out', model)
    c.R('out', '0', 10e3)
    return c, 'out'


# ---------------------------------------------------------------------
# 3. power amp : LM324 non-inverting x20 + class-AB emitter followers
#    modelled (for AC) as unity follower inside the feedback loop.
# ---------------------------------------------------------------------
PA_RF = 19e3
PA_RG = 1e3          # gain = 1 + Rf/Rg = 20


def build_poweramp(model=LM324, gain=20.0):
    """LM324 non-inverting (Rf=19k, Rg=1k -> x20) + complementary
    emitter followers (BD139/BD140) inside the feedback loop.
    For AC the followers are a unity-gain buffer with ~1 ohm output R.
    """
    c = Circuit()
    c.V('src', '0', 1.0)
    c.V('att', '0', 1.0)        # input potentiometer wiper (0..1)
    c.R('att', 'non', 10e3)
    c.R('non', '0', 1e9)
    c.R('fb', '0', PA_RG)
    c.R('fb', 'o', PA_RF)
    opamp_diff(c, 'non', 'fb', 'b', model)   # 'b' = op-amp output (bases)
    # output stage: unity follower + ~1 ohm (emitter follower, hFE~100)
    c.VCVS('eb', '0', 'b', '0', 1.0)
    c.R('eb', 'o', 1.0)
    c.R('o', '0', 8.0)          # 8 ohm loudspeaker
    return c, 'o'


# ---------------------------------------------------------------------
# helper: frequency response
# ---------------------------------------------------------------------
def freqresp(builder, model, freqs, **kw):
    c, out = builder(model, **kw)
    sol = c.ac(freqs)
    return sol[out]
