# G1G — Environmental incorporation and borrowed physical computation

Can a computing system temporarily use the dynamics of an existing passive structure — a transmission line, a
building's thermal mass, a structural resonator — to do part of a task with less internal computation or storage, once
coupling, observation, calibration, interference with the structure's own function, maintenance, verification and
release are counted?

Digital simulation only; all costs are modeled counts and prices are illustrative.

* `PREREGISTRATION.md` — structures, tasks, methods, criteria, seeds (committed before held-out runs).
* `docs/DESIGN.md` — system boundary, accounting perspectives, ledgers, break-even.
* `core/` — `structures.py` (line, ladder, resonator), `tasks.py` (tasks and internal implementations),
  `borrow.py` (encoding, calibration, decoding, offloading).
* `scripts/` — `run_a.py` … `run_e.py`, `criteria.py` (F is computed there).

Reproduce (from `simulations/`; minutes on 2 cores):
```
python3 -m pytest g1g/tests -q
python3 g1g/scripts/run_a.py --out g1g/results/A
python3 g1g/scripts/run_b.py --out g1g/results
python3 g1g/scripts/run_c.py --out g1g/results
python3 g1g/scripts/run_d.py --out g1g/results
python3 g1g/scripts/run_e.py --out g1g/results      # needs B and C
python3 g1g/scripts/criteria.py --res g1g/results
```
