# How accurate is Lockpick? Checks anyone can rerun

A solver is only worth using if its answers are right, and "trust us" is not a check. This page lists tests of Lockpick's answers against answers that are known without it, and how to run every one of them on your own computer.

```
python3 checks/accuracy_checks.py <path to the pontiac program> --markdown
```

The program is the command-line file from the Releases page (`pontiac-windows-x64.exe`, `pontiac-linux-x64`, `pontiac-macos-universal`). The script needs Python 3 and nothing else, takes about two minutes, and prints the tables below. It exits with an error if any check fails.

## What is checked

1. **A river game with a textbook answer.** One player holds either the best hand or the worst (aces or jacks, in equal numbers); the other holds queens, which beat only a bluff. With one bet size and no raises this game has an answer that can be worked out on paper: bet every ace, bluff with the jacks `bet / (pot + bet)` of the time, and call `pot / (pot + bet)` of the time. The solver is asked the same question at three bet sizes, on both of its engines.
2. **Two engines that share no solving code.** Lockpick has a two-player engine and a separate three-player engine. A three-player pot in which one player has already folded, holding unknown cards, is a two-player pot. Both engines solve the same ordinary river spot and should give the same values and the same play.
3. **Prize money (ICM).** The program's figures against a count of every finishing order, written out in the script in a dozen lines.
4. **The same spot twice.** The solver uses no random numbers, so the same spot on the same build and thread count must give the same answer to the last digit.
5. **The accuracy figure means what it says.** Every solve reports how far it is from balanced play, as a percent of the pot ("exploitability": the most an opponent could gain by playing perfectly against it). The same turn spot is solved to a loose, a middling and a tight target. Each solve must reach its target, and its value must not differ from the tightest solve by more than the accuracy it reported.

## What is not checked here

- **Flop spots against other solvers.** Those comparisons were made during development and agree closely, but other products' answers are theirs to publish, so they are not reproduced here.
- **Three players all still in the hand.** With three or more players there is no single "right" answer to compare against: more than one sound strategy can exist. Lockpick reports, for each player, the most that player could gain by changing only their own play. The check above covers the three-player engine where the answer is known (one player folded).
- **Whether the spot matches the real game.** Ranges and bet sizes are inputs. A perfectly solved spot with the wrong ranges is a precise answer to the wrong question.

## Results from the last run

Run on 2026-12-31, Linux x86-64, 2 threads.

Program: `pontiac 0.16.0 (two-player engine: postflop-solver nodelock fork; three-player engine: pontiac multiway; push/fold and ICM calculators)`

**1. A river game with a textbook answer**

| Bet (share of pot) | Engine | Value hands bet | Bluffs: solver | Bluffs: textbook | Calls: solver | Calls: textbook | Caller's value: solver | textbook |
|---|---|---|---|---|---|---|---|---|
| 0.5 | two-player | 100.0% | 33.5% | 33.3% | 66.7% | 66.7% | 3.333 bb | 3.333 bb |
| 0.5 | three-player | 100.0% | 33.4% | 33.3% | 66.8% | 66.7% | 3.333 bb | 3.333 bb |
| 1.0 | two-player | 100.0% | 50.0% | 50.0% | 50.0% | 50.0% | 2.500 bb | 2.500 bb |
| 1.0 | three-player | 100.0% | 49.8% | 50.0% | 50.0% | 50.0% | 2.500 bb | 2.500 bb |
| 2.0 | two-player | 100.0% | 66.6% | 66.7% | 33.3% | 33.3% | 1.667 bb | 1.667 bb |
| 2.0 | three-player | 100.0% | 66.8% | 66.7% | 33.3% | 33.3% | 1.666 bb | 1.667 bb |

**2. Two engines, one ordinary river spot** (each solved to within 0.04% and 0.045% of the pot)

| | Two-player engine | Three-player engine, one seat folded | Gap |
|---|---|---|---|
| first player's value (bb) | 4.468 | 4.468 | 0.000 |
| last player's value (bb) | 7.532 | 7.532 | 0.000 |
| first player, to open: check | 100.0% | 100.0% | 0.0 points |
| first player, to open: bet0.5 | 0.0% | 0.0% | 0.0 points |
| first player, to open: bet1 | 0.0% | 0.0% | 0.0 points |
| last player, checked to: check | 17.8% | 17.8% | 0.0 points |
| last player, checked to: bet0.5 | 55.8% | 55.9% | 0.1 points |
| last player, checked to: bet1 | 26.4% | 26.3% | 0.1 points |

**3. Prize money (ICM) against every finishing order counted out**

| Stacks | Payouts | Largest gap |
|---|---|---|
| 5000, 3000, 2000 | 50, 30, 20 | 0.000043 |
| 8000, 1500, 500 | 50, 30, 20 | 0.000047 |
| 4000, 3000, 2000, 1000 | 50, 30, 20 | 0.000029 |
| 6000, 2500, 900, 400, 200 | 40, 30, 20, 10 | 0.000037 |

**4. The same spot solved twice:** the same answer, to the last digit.

**5. A tighter target**

| Target (% of pot) | Reported accuracy | Last player's value | Moved, against the tightest solve |
|---|---|---|---|
| 1.0 | 0.553% | 10.5550 bb | 0.067% of the pot |
| 0.25 | 0.219% | 10.5480 bb | 0.008% of the pot |
| 0.02 | 0.018% | 10.5470 bb | 0.000% of the pot |

All checks passed.

