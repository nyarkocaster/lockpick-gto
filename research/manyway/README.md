# Many-way theory experiments (24 December 2026)

Experiment code from the theory chat. Nothing here is built into the app or the engines.
The findings are in three project notes dated 2026-12-24 ("many-way theory, ...").

| File | What it is |
|---|---|
| `nvec.c` | River solver for 2 to 6 players (equal stacks). Whole ranges at once; pair-by-pair correction for opponents' card clashes (`NV_NOPAIR=1` gives the shortcut); exact check for 3 and 4 players (`NV_ENUM=1 NV_TRUE=1`), sampled check beyond (`NV_TRUE=<samples>`); features for the network (`NV_FEAT=<file>`); labels (`NV_OUT=<file>`). Build: `gcc -O3 -march=native -fopenmp -o nvec nvec.c -lm`. Run: `./nvec spot.txt <steps> [runs] [pull] [raises]`. |
| `nriver.c` | Fully sampled river solver (every card clash counted), used as the reference. |
| `mkspot.py` | Writes a spot file: `mkspot.py <players> <board> <pot> <stack> wide|narrow out.txt`. |
| `gen.py`, `feats.py` | Make random river examples and their plain-computation features (expects the binary as `nvec_lab` / `nvec_feat`). |
| `train2.py` | The hand-by-hand value network for any number of players (JAX, processor only). `train.py` is the first design that did not work. |
| `nturn.c` | Turn-and-river solver for 2 to 6 players; with a weights file it also solves the turn alone with the network at the river and grades it in the full game. `NT_DUMP=<file>` writes training records from a full solve. Run: `NT_RIVERS=13 ./nturn spot.txt <steps> netR1.bin`. |
| `gen_turn.py`, `train3.py` | Make records from random turn spots; train the network on them. |
| `net64.bin`, `netR1.bin` | Network weights: trained on made-up river ranges, and retrained on river starts from real turn solves. |
| `mwspread.rs` | Run-to-run test on the three-player engine; goes in `multiway/src/bin/`. With a pull it needs `engine_pull_experiment.diff` applied to `multiway/src/game.rs`. |
| `kuhn3.c` | Three-player Kuhn poker from random starts, with and without a pull. |
| `trees.py`, `plur_count.py` | One-street tree sizes for 2 to 6 players; players left by street in the public Pluribus hands. |
| `results/` | Raw output of the runs quoted in the notes. |

The training examples (about 1 GB) are not in the repository; `gen.py` remakes them.
