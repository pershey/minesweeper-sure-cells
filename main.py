"""Minesweeper sure-cell counter.

For each partial board, count the unknown cells that are a mine in every
valid placement of exactly M mines, and those that are a mine in none.

Method:
  1. Settle digits whose unknown neighbours must be all safe or all mines.
  2. Split the remaining unknown cells next to a digit into groups that share
     no digit.
  3. For each group, run a dynamic program over its cells in a fixed order.
     A state is the remaining mine need of every digit of the group, packed
     5 bits a digit into one integer; equal states merge, so the work is the
     number of distinct states, not the number of placements. Each state
     carries the set of mine counts that reach it, as a bit mask.
  4. Combine the groups' reachable mine counts with the cells next to no
     digit under exactly M, giving the counts each group may take.
  5. A backward pass over the stored layers marks, for each cell, whether it
     can be a mine and whether it can be safe in some placement whose group
     count is allowed.
"""
import os
import sys


def conv(a, b):
    """Sum-set of two bit masks of counts."""
    r = 0
    while a:
        low = a & -a
        r |= b << (low.bit_length() - 1)
        a ^= low
    return r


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


def solve(R, C, M, rows):
    # Cell id: r * 16 + c.
    state = {}
    digits = []
    for r in range(R):
        row = rows[r]
        for c in range(C):
            ch = row[c]
            if ch == '?':
                state[r * 16 + c] = -1
            else:
                digits.append((r, c, ord(ch) - 48))
    unknown_total = len(state)
    if not unknown_total:
        return 0, 0
    cons = []
    for r, c, v in digits:
        nb = []
        for rr in (r - 1, r, r + 1):
            if 0 <= rr < R:
                base = rr * 16
                for cc in (c - 1, c, c + 1):
                    if 0 <= cc < C:
                        cid = base + cc
                        if cid in state:
                            nb.append(cid)
        if nb:
            cons.append((nb, v))

    # 1. Settle the forced digits until nothing changes.
    fixed_mines = 0
    fixed_safe = 0
    active = cons
    changed = True
    while changed:
        changed = False
        nxt = []
        for cs, need in active:
            und = []
            for x in cs:
                v = state[x]
                if v < 0:
                    und.append(x)
                elif v:
                    need -= 1
            if not und:
                continue
            if need == 0:
                for x in und:
                    state[x] = 0
                fixed_safe += len(und)
                changed = True
            elif need == len(und):
                for x in und:
                    state[x] = 1
                fixed_mines += len(und)
                changed = True
            else:
                nxt.append((und, need))
        active = nxt

    # Remaining constraints, deduplicated.
    seen = set()
    rem = []
    for cs, need in active:
        und = tuple(x for x in cs if state[x] < 0)
        need -= sum(1 for x in cs if state[x] == 1)
        key = (und, need)
        if key not in seen:
            seen.add(key)
            rem.append(key)

    # 2. Groups that share no digit (union-find over cells).
    parent = {}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for cs, _ in rem:
        for x in cs:
            if x not in parent:
                parent[x] = x
        r0 = find(cs[0])
        for x in cs[1:]:
            rx = find(x)
            if rx != r0:
                parent[rx] = r0
    groups = {}
    for x in parent:
        groups.setdefault(find(x), []).append(x)
    gcons = {}
    for key in rem:
        gcons.setdefault(find(key[0][0]), []).append(key)

    interior = sum(1 for x, v in state.items() if v < 0 and x not in parent)
    target = M - fixed_mines

    solved = []
    for root, cells in groups.items():
        solved.append(solve_group(cells, gcons[root]))

    k = len(solved)
    pre = [1] * (k + 1)
    for i in range(k):
        pre[i + 1] = conv(pre[i], solved[i][0])
    suf = [1] * (k + 1)
    for i in range(k - 1, -1, -1):
        suf[i] = conv(suf[i + 1], solved[i][0])

    lo = target - interior
    if lo < 0:
        lo = 0
    window = ((1 << (target + 1)) - 1) ^ ((1 << lo) - 1) if target >= 0 else 0

    mines = fixed_mines
    safe = fixed_safe
    for i in range(k):
        reach, run = solved[i]
        others = conv(pre[i], suf[i + 1])
        allowed = 0
        a = reach
        while a:
            low = a & -a
            kk = low.bit_length() - 1
            if (others << kk) & window:
                allowed |= low
            a ^= low
        sm, ss = run(allowed)
        mines += sm
        safe += ss

    if interior:
        total = pre[k]
        jmin = None
        jmax = None
        for j in range(interior + 1):
            rest = target - j
            if rest >= 0 and (total >> rest) & 1:
                if jmin is None:
                    jmin = j
                jmax = j
        if jmin == interior:
            mines += interior
        elif jmax == 0:
            safe += interior
    return mines, safe


def solve_all(data):
    tok = data.split()
    t = int(tok[0])
    p = 1
    out = []
    for _ in range(t):
        R = int(tok[p])
        C = int(tok[p + 1])
        M = int(tok[p + 2])
        p += 3
        rows = [tok[p + i].decode() for i in range(R)]
        p += R
        m, s = solve(R, C, M, rows)
        out.append("%d %d\n" % (m, s))
    return "".join(out)


def main():
    ind = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    outd = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        names = [x for x in os.listdir(ind) if x.endswith(".in")]
    except OSError:
        names = []
    if names:
        for name in names:
            with open(os.path.join(ind, name), "rb") as fh:
                data = fh.read()
            res = solve_all(data)
            with open(os.path.join(outd, name[:-3] + ".out"), "w") as fh:
                fh.write(res)
    else:
        sys.stdout.write(solve_all(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
