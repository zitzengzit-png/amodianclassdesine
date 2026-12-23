"""spice_lines.py - re-insert line breaks into a flattened SPICE .SUBCKT text.

The SPICE importer stores a whole sub-circuit as ONE line (fields separated by
blanks, comments glued inline).  Multisim's "check SPICE netlist" then reads the
model body as the node list ("Duplicate subckt node name '3'",
"Illegal node name found ':'" ...).  reformat() rebuilds one card per line.
"""


def _isint(t):
    try:
        int(t)
        return True
    except Exception:
        return False


def _is_card_start(toks, i):
    n = len(toks)
    t = toks[i]
    if t.startswith('.'):
        return True
    return bool(t[0].isalpha() and i + 2 < n and _isint(toks[i + 1]) and _isint(toks[i + 2]))


def reformat(text):
    toks = text.replace('\r', ' ').replace('\n', ' ').split()
    toks = [t[1:] if len(t) > 1 and t.startswith('+') else t for t in toks]
    out = []
    i = 0
    n = len(toks)
    while i < n:
        t = toks[i]
        if t.startswith('.'):
            u = t.upper()
            if u.startswith('.SUBCKT'):
                out.append(toks[i:i + 7])          # .SUBCKT name n1..n5
                i += 7
            elif u.startswith('.ENDS'):
                out.append([t])
                i += 1
            elif u.startswith('.MODEL'):
                j = i + 2
                while j < n and not _is_card_start(toks, j):
                    j += 1
                card = [x for x in toks[i:j] if x != '+']
                out.append(card)
                i = j
            else:
                out.append([t])
                i += 1
            continue
        # a device card starts with "<letter><name>" followed by two node numbers
        if not (t[0].isalpha() and i + 2 < n and _isint(toks[i + 1]) and _isint(toks[i + 2])):
            i += 1                                  # comment junk -> drop
            continue
        L = t[0].lower()
        if L in 'rcl':
            card, i = toks[i:i + 4], i + 4
        elif L in 'vi':
            j = i + 4
            if j < n and toks[i + 3].lower() in ('dc', 'ac'):
                j = i + 5
            card, i = toks[i:j], j
        elif L == 'd':
            j = i + 4
            if j < n and not _is_card_start(toks, j) and not toks[j].startswith('*'):
                j += 1                      # optional area / off parameter
            card, i = toks[i:j], j
        elif L == 'q':
            card, i = toks[i:i + 5], i + 5
        elif L in 'efgh' and i + 3 < n and toks[i + 3].lower().startswith('poly'):
            k = int(toks[i + 3][toks[i + 3].find('(') + 1:toks[i + 3].find(')')])
            ln = 4 + k + (k + 1)
            card, i = toks[i:i + ln], i + ln
        elif L in 'eg':
            card, i = toks[i:i + 6], i + 6
        else:                                       # f/h
            card, i = toks[i:i + 5], i + 5
        while i < n and toks[i].startswith('+'):    # "+..." continuation chunk
            card.append(toks[i][1:])
            i += 1
        out.append(card)
    return '\n'.join(' '.join(c) for c in out)
