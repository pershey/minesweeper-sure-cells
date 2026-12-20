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
import gc
import os
import sys

gc.disable()


def conv(a, b):
    """Sum-set of two bit masks of counts."""
    r = 0
    while a:
        low = a & -a
        r |= b << (low.bit_length() - 1)
        a ^= low
    return r


def greedy(cells, cons, cof, start):
    """Next comes, among the unplaced cells of the open digits, the one that
    opens the fewest new digits and closes the most."""
    left = [len(cs) for cs, _ in cons]
    opened = [False] * len(cons)
    rem = set(cells)
    cand = set()
    order = []
    rest = sorted(cells)
    ri = 0
    best = start
    while True:
        rem.discard(best)
        cand.discard(best)
        order.append(best)
        for j in cof[best]:
            left[j] -= 1
            if not opened[j]:
                opened[j] = True
                for x in cons[j][0]:
                    if x in rem:
                        cand.add(x)
        if not rem:
            return order
        if cand:
            bk = None
            for c in cand:
                k = 0
                w = 0
                for j in cof[c]:
                    if not opened[j]:
                        k += 1
                    else:
                        w -= 1
                        if left[j] == 1:
                            k -= 1
                key = (k, w, c)
                if bk is None or key < bk:
                    bk = key
                    best = c
        else:
            while rest[ri] not in rem:
                ri += 1
            best = rest[ri]


def estimate(order, cof, need, size, cap):
    """Sum over positions of the product, over open digits, of the number of
    mine counts the digit's placed cells can hold."""
    placed = [0] * len(need)
    val = [1] * len(need)
    prod = 1
    tot = 0
    for c in order:
        for j in cof[c]:
            p = placed[j] + 1
            placed[j] = p
            L = size[j]
            if p < L:
                v = min(p, need[j], L - need[j], L - p) + 1
            else:
                v = 1
            prod = prod // val[j] * v
            val[j] = v
        tot += prod
        if cap is not None and tot >= cap:
            return None
    return tot


def solve_group(cells, cons):
    """cells: list of cell ids; cons: list of (cell tuple, need).

    Returns (reach, run) where reach is the mask of reachable mine counts and
    run(allowed) returns (sure_mines, sure_safe) for the allowed counts."""
    n = len(cells)
    cof = {}
    for j, (cs, _) in enumerate(cons):
        for c in cs:
            if c in cof:
                cof[c].append(j)
            else:
                cof[c] = [j]
    if n <= 14:
        order = sorted(cells)
    else:
        # Candidate orders: by row, by column, and two greedy ones (next the
        # cell that closes the most digits and opens the fewest). The one with
        # the fewest estimated states is used.
        byrow = sorted(cells)
        bycol = sorted(cells, key=lambda c: ((c & 15), c >> 4))
        cands = [byrow, bycol, greedy(cells, cons, cof, byrow[0]),
                 greedy(cells, cons, cof, byrow[-1]), greedy(cells, cons, cof, bycol[0])]
        need = [v for _, v in cons]
        size = [len(cs) for cs, _ in cons]
        best = None
        for od in cands:
            e = estimate(od, cof, need, size, best)
            if e is not None and (best is None or e < best):
                best = e
                order = od
    pos = {c: i for i, c in enumerate(order)}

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


def no_sure(allowed):
    return 0, 0


def solve(R, C, M, rows):
    # Cell id: (r + 1) * 16 + (c + 1); a border of '#' all round, so the
    # eight neighbours of a cell never need a bounds check.
    pad = b'#' * 16
    flat = pad + b''.join(b'#' + row + b'#' * (15 - C) for row in rows) + pad
    unknown = []
    digits = []
    for i, ch in enumerate(flat):
        if ch == 63:
            unknown.append(i)
        elif 48 <= ch <= 56:
            digits.append(i)
    if not unknown:
        return 0, 0
    state = dict.fromkeys(unknown, -1)
    cons = []
    for x in digits:
        nb = [q for q in (x - 17, x - 16, x - 15, x - 1, x + 1, x + 15, x + 16, x + 17)
              if flat[q] == 63]
        if nb:
            cons.append((nb, flat[x] - 48))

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
        gc_ = gcons[root]
        if len(gc_) == 1:
            # One digit, 0 < need < its cells: every cell can be either.
            solved.append((1 << gc_[0][1], no_sure))
        else:
            solved.append(solve_group(cells, gc_))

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
        rows = tok[p:p + R]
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
        sys.stdout.flush()
    # Skip the interpreter's teardown: every file is written and closed.
    os._exit(0)


if __name__ == "__main__":
    main()
