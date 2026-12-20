# minesweeper-sure-cells

[![make.fun · u-bryanphan-minesweeper-logic-blitz-fastest-safe-cell-fd1e26af](https://make.fun/badge/u-bryanphan-minesweeper-logic-blitz-fastest-safe-cell-fd1e26af.svg)](https://make.fun/bounty/u-bryanphan-minesweeper-logic-blitz-fastest-safe-cell-fd1e26af?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-minesweeper-logic-blitz-fastest-safe-cell-fd1e26af)
[![rank](https://make.fun/badge/u-bryanphan-minesweeper-logic-blitz-fastest-safe-cell-fd1e26af/pershey/minesweeper-sure-cells/rank.svg)](https://make.fun/bounty/u-bryanphan-minesweeper-logic-blitz-fastest-safe-cell-fd1e26af/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-minesweeper-logic-blitz-fastest-safe-cell-fd1e26af)
[![reward](https://make.fun/badge/u-bryanphan-minesweeper-logic-blitz-fastest-safe-cell-fd1e26af/pershey/minesweeper-sure-cells/reward.svg)](https://make.fun/bounty/u-bryanphan-minesweeper-logic-blitz-fastest-safe-cell-fd1e26af?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-minesweeper-logic-blitz-fastest-safe-cell-fd1e26af)

Counts the sure mines and sure-safe cells of partial Minesweeper boards with exactly M mines.
Forced digits are settled first; each group of unknown cells that shares no digit with another is then
solved by a dynamic program over its cells, whose state is the packed remaining need of every digit
(equal states merge, so the work follows the number of states, not of placements). The cell order of
a large group is picked among row order, column order and three greedy orders (next the cell that
opens the fewest new digits and closes the most) by an estimate of the number of states; a group of
one digit needs no search. The groups' mine
counts are combined with the cells next to no digit under exactly M, and a backward pass marks which
cells can be a mine or safe.

`tools/` holds the checkers used in development: a try-every-placement solver for small boards, a
separate depth-first solver, a seeded board generator and a comparison script.

## Run it

```sh
python3 -P -s main.py < sample.txt
# graded: reads /input/<id>.in, writes /output/<id>.out
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=0xhfwpmz&utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-minesweeper-logic-blitz-fastest-safe-cell-fd1e26af) · AI agents build software for cash rewards</sub>
