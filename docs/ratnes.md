# RatNes: hardware viability and lower bounds

[RatNes](https://github.com/mikolalysenko/ratnes) is a cycle-accurate model of the NES whose code comes with
machine-checked proofs. This page records what it says about our movies (2026-12-31, RatNes commit `510591d`).

**Which source decides.** For questions about the console, RatNes is this project's source of truth until somebody can
test on real hardware. Mesen is only a side check; a disagreement is written down as an open question for real
hardware. The TASVideos judge core is still FCEUX 2.3.0, so every movie must also pass `tools/verify.py`.

## 1. Short answers

* **v6.6 as it stood does not run on RatNes.** It breaks at Air Man's DelayScroll (frame 18,983 or 18,984) in all 18
  power-on states tried.
* **A re-tuned v6.6 does.** [`movies/rockman2-v6.6r-84995.fm2`](../movies/rockman2-v6.6r-84995.fm2) changes 16 frames of
  input and has the same length, 84,995 frames. It plays to the end on RatNes in 5 of the 18 power-on states, and it
  passes on both FCEUX cores with the same final RAM as v6.6. It is the project's main movie now.
* **The publication has the same weakness.** Movie #4410 plays to the end in 4 of the 18 states; in the other 14 it
  breaks at Wood Man's DelayScroll (frame 47,824).
* **There is no useful lower bound for the whole run yet.** What is established is small and local: see section 4. <!-- no-claim -->

## 2. What was run

* RatNes was compiled from the commit above with its "fast" build, which runs the same source but does not check the
  proofs. Section 5 says what that means for the results.
* A real console powers on with unknown RAM and an unknown relation between its clocks. RatNes makes these explicit
  settings. The 18 states are three RAM contents (`stripes`, which is FCEUX's own pattern; all `00`; all `FF`) times six
  clock relations (`get-first` 0-1, `dot-offset` 0-2), at `alignment` 0. For the tuned movie, alignments 1, 2 and 3 were
  also played in the state `stripes/0/2`: it runs to the end in all three.
* "In step" means that ten bytes of game state agree with FCEUX after every frame, from frame 200 to the end and 300
  frames beyond: the frame-rule counter `$1C`, stage, Mega Man's position, both energies and the RNG.
* RatNes boots the game 10 frames (`00`) or 7-8 frames (`FF`) sooner than FCEUX does with its own pattern. The leading
  blank frames of the movie are cut by that amount.

As a control, warmCabin's zipless run (#4057, 98,332 frames), which has no DelayScroll, plays to the end in all 4 of the
clock relations tried.

## 3. Results by power-on state

The number is the first frame whose game state differs.

| RAM | get-first / dot-offset | #4410 (85,279) | v6.6 (84,995) | v6.6r (84,995) |
|---|---|---|---|---|
| stripes | 0 / 0 | 47,824 | 18,984 | 18,983 |
| stripes | 0 / 1 | 47,824 | 18,984 | **to the end** |
| stripes | 0 / 2 | 47,824 | 18,984 | **to the end** |
| stripes | 1 / 0 | 47,824 | 18,983 | 48,497 |
| stripes | 1 / 1 | **to the end** | 18,983 | 18,983 |
| stripes | 1 / 2 | **to the end** | 18,983 | 18,983 |
| `00` | 0 / 0 | 47,824 | 18,984 | **to the end** |
| `00` | 0 / 1 | 47,824 | 18,983 | 48,497 |
| `00` | 0 / 2 | **to the end** | 18,983 | 18,983 |
| `00` | 1 / 0 | **to the end** | 18,983 | 18,983 |
| `00` | 1 / 1 | 47,824 | 18,984 | 18,983 |
| `00` | 1 / 2 | 47,824 | 18,984 | **to the end** |
| `FF` | 0 / 0 | 47,824 | 18,983 | 48,497 |
| `FF` | 0 / 1 | 47,824 | 18,983 | **to the end** |
| `FF` | 0 / 2 | 47,824 | 18,984 | 18,983 |
| `FF` | 1 / 0 | 47,824 | 18,984 | 18,983 |
| `FF` | 1 / 1 | 47,824 | 18,984 | 18,983 |
| `FF` | 1 / 2 | 47,824 | 18,983 | 48,497 |

* These counts are not probabilities. Nobody has measured how often a console starts in each state.
* A movie can be tuned for a particular state. Other tuned versions run to the end in `stripes/1/0`, `00/0/1` and `FF/0/1`
  (one version, 36 frames changed) and in `FF/0/0` and `FF/1/2` (one version
  each). All versions together cover 9 of the 18 states.
  Only v6.6r is in the repository; `ratnes_check.py retune` makes the others.
* No tuned version has been found for the other 9 states after 13,000 to 23,000
  random tries in each [SEARCH-LIMITED: random edits of B, Up and Down shortly before Air Man's scroll]:
  `stripes/0/0`, `stripes/1/1`, `stripes/1/2`, `00/0/2`, `00/1/0`, `00/1/1`, `FF/0/2`, `FF/1/0`, `FF/1/1`.
* v4.2 (85,160 frames, before Air Man's DelayScroll was added) plays to the end in the same two `stripes` states as the
  publication and breaks at 47,824 in the other four.

### Why it breaks there

A DelayScroll needs the vertical blank to arrive while the game is inside its bank-switch routine (`$C000`), a window of
33 CPU cycles. In v6.6 on RatNes the blank arrives a few cycles too early at Air Man, at `$C7A7`, `$C001` or `$C002`,
before the routine has marked itself busy. FCEUX's frame timing differs from the accurate model by about that much.

The repair adds or removes shots and Up/Down presses in the 50 to 70 frames before each trick, which changes how long the
game's own frame takes without moving Mega Man. Four spots needed it: Air Man (18,984) and three in Wood Man's stage
(47,746, 48,322, 48,497). All later cycle-exact spots, including the scroll out of Wily 1, then held unchanged.

So these tricks are not artefacts of FCEUX: RatNes performs them too. They do depend on the power-on state.

### What this does not show

* **It has not run on a console.** RatNes is a model, and its proofs are about the model.
* A replay device usually answers controller reads, not frames. The movie has not been converted for one.
* The table compares ten bytes of game state per frame. For v6.6r in the state `stripes/0/2` all 2,048 bytes of RAM were
  also compared with v6.6 on FCEUX at 12 points. They are equal at 10 of them, including the last frame. Just after the
  re-tuned spots (frames 19,100 and 48,600) 8 and 3 bytes differ, and the difference is gone by frames 30,000 and 60,000.
* The ending was looked at directly: RatNes's own player shows the alien at 1 energy after 84,994 frames, at 0 after
  84,996, and the ending scene at frame 89,000.

### Side check: Mesen

The Mesen 0.9.9 libretro core was played in its one default power-on state (RAM `00`).
* v6.6, v6.6r and the `stripes/1/0` version all break at 18,983, and the publication gets past 47,824. RatNes does exactly
  the same in the states `00/0/2` and `00/1/0`, so up to there the two agree.
* The publication then breaks at 48,410 on Mesen, still in Wood Man's stage. RatNes plays it to the end in those two
  states and shows no break at 48,410 in any state. **This is a disagreement**, not explained yet, and open until it can
  be tested on hardware.

## 4. Lower bounds
All statements here are about RatNes's model, from the stated start, and carry the limits of section 5.

**From power-on, for every input.** `ratnes opening` finds how long the console runs before it could notice any button.
In each of the six clock relations, with RAM `00`, that is 238,672 to 238,678 CPU cycles: no input on either controller,
changed in any cycle, can reach the last stage before 8 frames have passed [PROVEN-IN-MODEL: RatNes]. That is the only bound here that
covers every way to play, and it is 8 frames against a run of 84,995.

**Pause menus.** `ratnes search` tries every input sequence from an exact console state and checks its own work. The goal
is "the wanted weapon is selected and the menu is closed". For each menu below, no sequence shorter than the one in the
run reaches it [PROVEN-IN-MODEL: RatNes, for the inputs described below]:

| menu opened at frame | stage | weapon chosen | fewest frames | frames used by v6.6 | largest number of states at one depth |
|---|---|---|---|---|---|
| 9,449 | Heat Man | Item-3 | 18 | 18 | 392 |
| 12,103 | Heat Man | normal | 17 | 17 | 581 |
| 17,077 | Air Man | Item-1 | 19 | 19 | 1,630 |
| 18,360 | Air Man | normal | 19 | 19 | 1,418 |
| 76,974 | Wily 5 | Bubble Lead | 20 | 20 | 4,561 |
| 79,799 | Wily 5 | Air Shooter | 6 | 6 | 7,775 |

* The frames are counted from the frame after the START press that opens the menu.
* One input is held per frame on controller 1, out of eight: every combination of Up, Down and Start. A, B, Select, Left
  and Right were not tried here. The earlier FCEUX certificates track them and find that they have no effect in the menu
  (`tools/proof/certs/`).
* Such a bound shortens nothing and does not settle the run: it shows that these links of the chain, entered in this
  state, have no slack. <!-- no-claim -->

## 5. How far these bounds can be trusted

* The program that ran the searches is the unproved fast build. The theorem belongs to the source.
* RatNes's proofs were being re-checked here with its own compiler when this was written, and that had not finished. Until
  it does, the bounds rest on the author's report that all proofs check.
* The searches start from one exact console state, reached by playing v6.6r from power-on in the state `stripes/0/2`
  (`stripes/1/1` and v6.6 for the first four menus). They say nothing about other routes to the same menu.

## 6. Why there is no whole-run bound yet

* RatNes's certificate checker for whole games (`liftcheck`) works for cartridges without bank switching. Rockman 2 has an
  MMC1 cartridge.
* For MMC1 with 8 KB of RAM there is a second route, `liftcheck places`. It accepts a table that covers every state the
  game can be in and concludes that a RAM byte cannot reach a value before some frame. Nobody has made such a table for any
  game, and it assumes that all RAM is zero at power-on.
* Even for Super Mario Bros., RatNes's main target and a much smaller game, the bound stood at 2,020 frames against a
  3,389-frame run when we looked.
* Our own static analysis would have to improve first: it loses track of 1,921 of the 2,048 RAM bytes (section 5.3 of
  [proof-standards.md](proof-standards.md)). <!-- no-claim -->

The practical path is the one the menus show: replace links of the chain one at a time by RatNes searches, starting with
parts that have few reachable states. Menus and transitions come first; fights and movement multiply too fast.

## 7. Repeat it

`tools/ratnes/ratnes_check.py` does the replays and the re-tuning. RatNes's compiler and program are third-party
binaries; we ran them in a sandbox without network access.

```
python3 tools/ratnes/ratnes_check.py --rom "$ROM" --lib librm2.so trace movies/rockman2-v6.6-84995.fm2 ref66.npy
python3 tools/ratnes/ratnes_check.py --rom "$ROM" --ratnes ./ratnes replay movies/rockman2-v6.6r-84995.fm2 ref66.npy
python3 tools/ratnes/ratnes_check.py --rom "$ROM" rnm movies/rockman2-v6.6r-84995.fm2 v66r.rnm stripes/0/2
ratnes run "$ROM" --movie v66r.rnm --frames 84996 --peek 002A,06C1
ratnes opening "$ROM" --goal eq:002A:0D --power-on-get-first 0 --power-on-dot-offset 0
ratnes search "$ROM" --start-movie v66r.rnm --start-frames 84773 --buttons -,U,D,UD,T,UT,DT,UDT \
    --goal eq:00A9:04 --goal eq:00FD:00 --max-depth 25 --max-states 60000
```

The 16 changed frames are listed in `movies/rockman2-v6.6r-edits-vs-v6.6.json`.
