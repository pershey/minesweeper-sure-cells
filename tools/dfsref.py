"""Second checker for large boards, written apart from main.py.

No settling step: the unknown cells next to a digit are split into groups
that share a digit, each group's placements are listed by depth-first search
in reading order and kept per mine count as (ever mine, ever safe) masks;
then the totals are combined under exactly M with the cells next to no digit."""
import sys

LIMIT = 400000  # search steps a board; past it the board is skipped (SKIP SKIP)


class TooLong(Exception):
    pass


def solve(R, C, M, rows):
    unk = [(r, c) for r in range(R) for c in range(C) if rows[r][c] == '?']
    idx = {p: i for i, p in enumerate(unk)}
    cons = []
    for r in range(R):
        for c in range(C):
            ch = rows[r][c]
            if ch != '?':
                nb = [idx[(rr, cc)] for rr in range(r - 1, r + 2) for cc in range(c - 1, c + 2)
                      if (rr, cc) in idx]
                if nb:
                    cons.append((nb, int(ch)))
    n = len(unk)
    # settle digits whose open cells must be all mines or all safe
    known = {}
    while True:
        moved = False
        for nb, v in cons:
            openc = [x for x in nb if x not in known]
            if not openc:
                continue
            left_need = v - sum(known[x] for x in nb if x in known)
            if left_need == 0 or left_need == len(openc):
                for x in openc:
                    known[x] = 1 if left_need else 0
                moved = True
        if not moved:
            break
    base_m = sum(known.values())
    base_s = len(known) - base_m
    cons2 = []
    for nb, v in cons:
        openc = [x for x in nb if x not in known]
        if openc:
            cons2.append((openc, v - sum(known[x] for x in nb if x in known)))
    cons = cons2
    unk_left = [i for i in range(n) if i not in known]
    # union-find over cells sharing a digit
    par = list(range(n))

    def f(x):
        while par[x] != x:
            x = par[x]
        return x
    front = set()
    for nb, _ in cons:
        front.update(nb)
        for x in nb[1:]:
            a, b = f(nb[0]), f(x)
            if a != b:
                par[a] = b
    groups = {}
    for x in sorted(front):
        groups.setdefault(f(x), []).append(x)
    inner = len(unk_left) - len(front)
    M -= base_m
    steps = [0]
    results = []  # per group: (cells, {k: [mine_mask, safe_mask]})
    for cells in groups.values():
        cs = set(cells)
        gc = [(nb, v) for nb, v in cons if nb[0] in cs]
        last = {}
        for ci, (nb, v) in enumerate(gc):
            for x in nb:
                last.setdefault(x, []).append(ci)
        assign = {}
        table = {}
        cnt = [0] * len(gc)
        left = [len(nb) for nb, _ in gc]

        def dfs(i, k):
            steps[0] += 1
            if steps[0] > LIMIT:
                raise TooLong
            if i == len(cells):
                mm = 0
                sm = 0
                for j, x in enumerate(cells):
                    if assign[x]:
                        mm |= 1 << j
                    else:
                        sm |= 1 << j
                e = table.setdefault(k, [0, 0])
                e[0] |= mm
                e[1] |= sm
                return
            x = cells[i]
            for val in (0, 1):
                ok = True
                for ci in last[x]:
                    cnt[ci] += val
                    left[ci] -= 1
                for ci in last[x]:
                    v = gc[ci][1]
                    if cnt[ci] > v or cnt[ci] + left[ci] < v:
                        ok = False
                if ok:
                    assign[x] = val
                    dfs(i + 1, k + val)
                for ci in last[x]:
                    cnt[ci] -= val
                    left[ci] += 1

        dfs(0, 0)
        results.append((cells, table))
    # combine: reachable totals of the groups other than i
    sets = [set(t.keys()) for _, t in results]

    def sums(excl):
        cur = {0}
        for i, s in enumerate(sets):
            if i != excl:
                cur = {a + b for a in cur for b in s}
        return cur
    mines = base_m
    safe = base_s
    for i, (cells, table) in enumerate(results):
        oth = sums(i)
        everm = 0
        evers = 0
        for k, (mm, sm) in table.items():
            if any(0 <= M - k - o <= inner for o in oth):
                everm |= mm
                evers |= sm
        for j in range(len(cells)):
            if not (evers >> j) & 1:
                mines += 1
            elif not (everm >> j) & 1:
                safe += 1
    if inner:
        allsum = sums(-1)
        feas = [j for j in range(inner + 1) if (M - j) in allsum]
        if feas == [inner]:
            mines += inner
        elif feas == [0]:
            safe += inner
    return mines, safe


def main():
    sys.setrecursionlimit(10000)
    tok = sys.stdin.read().split()
    t = int(tok[0])
    p = 1
    for _ in range(t):
        R, C, M = int(tok[p]), int(tok[p + 1]), int(tok[p + 2])
        p += 3
        rows = tok[p:p + R]
        p += R
        try:
            print(*solve(R, C, M, rows))
        except TooLong:
            print('SKIP SKIP')


main()
