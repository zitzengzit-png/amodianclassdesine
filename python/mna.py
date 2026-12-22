"""mna.py - small modified nodal analysis (MNA) AC solver.

Supports R, C, independent AC voltage sources and VCVS (with frequency
dependent gain).  Used to simulate the analog filter/amplifier circuits
with an ideal op-amp and with a non-ideal LM324 model.
"""
import numpy as np


class Circuit:
    def __init__(self):
        self.names = []
        self.index = {}
        self.elems = []

    # ---------------------------------------------------------------
    def node(self, name):
        if name in (0, '0', 'gnd', 'GND'):
            return -1
        if name not in self.index:
            self.index[name] = len(self.names)
            self.names.append(name)
        return self.index[name]

    def R(self, a, b, value):
        self.elems.append(('R', self.node(a), self.node(b), float(value)))

    def C(self, a, b, value):
        self.elems.append(('C', self.node(a), self.node(b), float(value)))

    def V(self, a, b, ac=0.0):
        self.elems.append(('V', self.node(a), self.node(b), complex(ac)))

    def VCVS(self, outp, outn, cp, cn, gain):
        """V(outp)-V(outn) = gain * (V(cp)-V(cn)); gain may be callable(f)."""
        self.elems.append(('E', self.node(outp), self.node(outn),
                           self.node(cp), self.node(cn), gain))

    # ---------------------------------------------------------------
    def _solve(self, f):
        n = len(self.names)
        ne = sum(1 for e in self.elems if e[0] in ('V', 'E'))
        size = n + ne
        A = np.zeros((size, size), dtype=complex)
        b = np.zeros(size, dtype=complex)
        k = n
        w = 2 * np.pi * f
        for e in self.elems:
            kind = e[0]
            if kind == 'R':
                _, i, j, val = e
                g = 1.0 / val
                if i >= 0:
                    A[i, i] += g
                if j >= 0:
                    A[j, j] += g
                if i >= 0 and j >= 0:
                    A[i, j] -= g
                    A[j, i] -= g
            elif kind == 'C':
                _, i, j, val = e
                y = 1j * w * val
                if i >= 0:
                    A[i, i] += y
                if j >= 0:
                    A[j, j] += y
                if i >= 0 and j >= 0:
                    A[i, j] -= y
                    A[j, i] -= y
            elif kind == 'V':
                _, i, j, val = e
                if i >= 0:
                    A[i, k] += 1
                if j >= 0:
                    A[j, k] -= 1
                if i >= 0:
                    A[k, i] += 1
                if j >= 0:
                    A[k, j] -= 1
                b[k] = val
                k += 1
            elif kind == 'E':
                _, op, on, cp, cn, gain = e
                g = gain(f) if callable(gain) else gain
                if op >= 0:
                    A[op, k] += 1
                if on >= 0:
                    A[on, k] -= 1
                if op >= 0:
                    A[k, op] += 1
                if on >= 0:
                    A[k, on] -= 1
                if cp >= 0:
                    A[k, cp] -= g
                if cn >= 0:
                    A[k, cn] += g
                k += 1
        x = np.linalg.solve(A, b)
        return {self.names[i]: x[i] for i in range(n)}

    def ac(self, freqs):
        """Return dict node -> complex array over frequencies."""
        freqs = np.asarray(freqs, dtype=float)
        out = {nm: np.zeros(len(freqs), dtype=complex) for nm in self.names}
        for idx, f in enumerate(freqs):
            sol = self._solve(f)
            for nm in self.names:
                out[nm][idx] = sol[nm]
        return out


# -------------------------------------------------------------------
# op-amp models
# -------------------------------------------------------------------
IDEAL = dict(a0=1e9, gbw=1e9, ro=1e-3, name='ideal')
LM324 = dict(a0=1e5, gbw=1.0e6, ro=100.0, name='LM324')
LM324_TYP = dict(a0=1e5, gbw=1.2e6, ro=100.0, name='LM324(1.2MHz)')
LM324_BAD = dict(a0=3e4, gbw=1.0e6, ro=100.0, name='LM324(Aol=90dB)')


def opamp(c, inp, inn, out, model=LM324):
    """Add a VCVS based op-amp.  A(s)=a0/(1+s/(2*pi*fp)), fp=gbw/a0."""
    a0, gbw, ro = model['a0'], model['gbw'], model['ro']
    fp = gbw / a0
    wp = 2 * np.pi * fp

    def gain(f):
        return a0 / (1.0 + 1j * 2 * np.pi * f / wp)

    e = out + '$e'
    c.VCVS(e, '0', '0', inn, gain)   # e = A(s) * (0 - V(inn)) = -A*V(inn)
    # note: inp is ground for the inverting configurations used here; for a
    # non-inverting input we use a separate helper below.
    c.R(e, out, ro)
    return inp


def opamp_diff(c, inp, inn, out, model=LM324):
    """Op-amp with differential input: V(e) = A(s)*(V(inp)-V(inn))."""
    a0, gbw, ro = model['a0'], model['gbw'], model['ro']
    fp = gbw / a0
    wp = 2 * np.pi * fp

    def gain(f):
        return a0 / (1.0 + 1j * 2 * np.pi * f / wp)

    e = out + '$e'
    c.VCVS(e, '0', inp, inn, gain)
    c.R(e, out, ro)
