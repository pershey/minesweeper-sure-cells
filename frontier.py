"""Solve one connected group of unknown cells under its digit constraints."""

def solve_group(cells, cons):
    """cells: list of cell ids; cons: list of (cell tuple, need).

    Returns (reach, run) where reach is the mask of reachable mine counts and
    run(allowed) returns (sure_mines, sure_safe) for the allowed counts."""
    n = len(cells)
    # Pick the cell order with the smaller frontier: by row or by column.
    best = None
    for key in (lambda c: c, lambda c: ((c & 15), c >> 4)):
        order = sorted(cells, key=key)
        pos = {c: i for i, c in enumerate(order)}
        cost = 0
        for cs, _ in cons:
            ps = [pos[c] for c in cs]
            cost += max(ps) - min(ps)
        if best is None or cost < best[0]:
            best = (cost, order, pos)
    _, order, pos = best

    inc = [0] * n
    guard = [0] * n
    add0 = [0] * n
    s0 = 0
    for j, (cs, need) in enumerate(cons):
        sh = 5 * j
        s0 |= need << sh
        ps = sorted(pos[c] for c in cs)
        k = len(ps)
        for idx, t in enumerate(ps):
            after = k - 1 - idx
            inc[t] += 1 << sh
            guard[t] |= 16 << sh
            add0[t] += (15 - after) << sh

    layers = [{s0: 1}]
    cur = layers[0]
    for t in range(n):
        a = add0[t]
        g = guard[t]
        d = inc[t]
        nxt = {}
        get = nxt.get
        for s, f in cur.items():
            if not ((s + a) & g):
                nxt[s] = get(s, 0) | f
            if ((s | g) - d) & g == g:
                s1 = s - d
                nxt[s1] = get(s1, 0) | (f << 1)
        layers.append(nxt)
        cur = nxt
    reach = cur.get(0, 0)

    def run(allowed):
        can_mine = [False] * n
        can_safe = [False] * n
        back = {0: allowed}
        for t in range(n - 1, -1, -1):
            a = add0[t]
            g = guard[t]
            d = inc[t]
            nb = {}
            bget = back.get
            cm = False
            cz = False
            for s, f in layers[t].items():
                b = 0
                if not ((s + a) & g):
                    bb = bget(s, 0)
                    if bb:
                        b = bb
                        if f & bb:
                            cz = True
                if ((s | g) - d) & g == g:
                    bb = bget(s - d, 0)
                    if bb:
                        b |= bb >> 1
                        if (f << 1) & bb:
                            cm = True
                if b:
                    nb[s] = b
            can_mine[t] = cm
            can_safe[t] = cz
            back = nb
        sm = 0
        ss = 0
        for t in range(n):
            if not can_safe[t]:
                sm += 1
            elif not can_mine[t]:
                ss += 1
        return sm, ss

    return reach, run
