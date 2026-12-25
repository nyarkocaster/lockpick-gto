# Street export: turn and river starts from a three-player solve

Experimental, on the `neural-pilot` branch, asked for by the many-way theory chat (24 December). It writes what a value network for two or three players would be trained on: street starts with three ranges and each hand's value from the finished solve. Nothing here changes a solve's result or the app.

```
pontiac solve spot.json -o out.json --export-rivers FOLDER [--export-turns FOLDER2] [--export-keep 400] [--export-seed 1]
```

- **`--export-rivers`**: a three-player spot that starts on the flop or the turn. One record for every way the turn betting ends with a decision still to come on the river, on every river card dealt in the tree.
- **`--export-turns`** with a three-player spot: a spot that starts on the flop. One record for every way the flop betting ends with a decision still to come on the turn, on every turn card dealt in the tree. (With a two-player spot this flag is the older turn export of `TURN_EXPORT.md`, unchanged.)
- Both may be given in one solve, with two different folders. Each folder must be empty or new.
- **Two players:** give the spot as three players with one seat folded before the spot (`"folded": ["BTN"]`). The folded seat's range is dead cards; give every hand if it is unknown. `--export-rivers` on a spot written for the two-player engine is refused for now.
- **Refused:** habits and node locks, prize money, rake. Refused before the solve starts.
- **Left out:** lines that are all-in before the street starts (nobody has a decision), and starts play never reaches.
- **Kept in, for the reader to filter:** starts where a player holds very little of their range. `range_left` gives each player's share of their starting weight still in the range.
- Only finished-solve records. There are no step records and no label solves here.

**`--export-keep N`** keeps N records chosen at random once the solve is done. A record's chance is in proportion to its `line_reach`, never under a quarter of an even share; its chance is kept as `pick_weight`. The same `--export-seed` gives the same records. The index keeps the count and the total reach before sampling (`found`, `reach_found`).

## The folder

| File | What it holds |
|---|---|
| `index.json` | format `pontiac-street-export-1`; the spot as given; `players` in acting order; who had folded before the spot; the solve (steps, gain from deviating by player); `menu` (the bet and raise sizes of each street, as the solver read them); `cards_dealt`; the conventions in words; one entry per record |
| `starts.bin` | little-endian 32-bit floats. Record `n` starts at float `n * 7956` and holds six rows of 1,326: the weights of players 1, 2 and 3 in acting order, then the values of players 1, 2 and 3 |
| `start.bin` | 3 × 1,326 floats: the three ranges at the start of the spot |

A record in `index.json`:

| Field | Meaning |
|---|---|
| `n` | its place in `starts.bin` |
| `street` | `turn` or `river` |
| `board` | 4 cards for a turn start, 5 for a river start |
| `path` | the line and the cards in the headless path form, e.g. `turn/SB_check/BB_bet0.33/BTN_call/SB_fold/river=8h` |
| `in_hand` | for each player in acting order, whether they are still in |
| `pot_bb` | the pot at the start of the street: everything put in so far, folded players' chips included |
| `behind_bb` | the stack behind for each player (a folded player's is what they had left) |
| `first_to_act` | who acts first on the street |
| `line_reach` | how often play arrives here from the start of the spot |
| `card_stands_for` | 1 when every card is dealt; more when the solve dealt a sample and this card stands for several |
| `range_left` | each player's share of their starting weight still in the range |
| `range_value_bb` | each player's value over their range; `null` for a folded player. Over the players still in these add up to `pot_bb` |
| `pick_weight` | in a sampled export: the chance this record had of being kept |

**Hand order** is that of the turn export: cards numbered rank × 4 + suit (2c = 0, As = 51); the 1,326 hands by their lower card, then their higher card.

**Weights** are not rescaled: a hand's starting weight times how often it takes the line. Zero for a hand that shares a card with the board. A player who has folded keeps the row they folded with, because those cards are out of the deck.

**Values** are in big blinds and count the whole pot at the start of the street. NaN for a folded player's whole row, for a hand that shares a card with the board or was never in the starting range, and for a hand that no pair of the others' hands can sit beside. A hand that never takes the line still has a value (what it would be worth there), with little real play behind it.

**Range values with three players.** A hand's weight in an average is its own weight times the joint weight of the other two players' hands that share no card with it or with each other. `StreetExport.facing(n, player)` computes that; `range_values(n)` uses it.

**`line_reach`** is counted by the joint weight of the three ranges: at a decision, the share of that joint weight taking the action; at a deal, each card in proportion to the joint weight it leaves, times the number of real cards it stands for.

## Reading it in Python

```python
import pontiac
ex = pontiac.read_street_export("FOLDER")    # needs numpy
ex.header["menu"]         # the sizes the solve used
ex.records[0]             # one record's entry
ex.weights[0]             # shape (3, 1326), acting order
ex.values[0]              # shape (3, 1326), NaN where there is none
ex.start_weights          # shape (3, 1326)
ex.range_values(0)        # recomputed from the rows; equal to records[0]["range_value_bb"]
```

Without the package: `numpy.memmap("FOLDER/starts.bin", dtype="<f4").reshape(-1, 6, 1326)`.

## Checks

`checks/street_export_checks.py`:

- `sums FOLDER`: for every record, the range values of the players still in against the pot, recomputed from the rows; and the total reach.
- `against TWO_PLAYER_TURN_EXPORT THREE_PLAYER_TURN_EXPORT`: the same flop spot solved by the two-player engine (`--export-turns`) and by the three-player engine with the third seat folded and holding every hand: range values and hand values, record by record.

## Size

One record is 32 kB. A three-player turn spot with two bet sizes and one raise gives about 900 river starts (29 MB). A flop spot gives thousands; use `--export-keep`.
