# RatNes: hardware viability and lower bounds

[RatNes](https://github.com/mikolalysenko/ratnes) is a detailed model of the NES (its author calls it cycle-accurate)
whose code comes with machine-checked proofs. This page records what it says about our movies (2026-12-31, RatNes commit `510591d`).

**Which source decides.** For questions about the console, RatNes is this project's source of truth until somebody can
test on real hardware. Mesen is only a side check; a disagreement is written down as an open question for real
hardware. The TASVideos judge core is still FCEUX 2.3.0, so every movie must also pass `tools/verify.py`.

## 1. Short answers

* **v6.6 as it stood does not run on RatNes.** It breaks at Air Man's DelayScroll (frame 18,983 or 18,984) in all 18
  power-on states tried.
* **A re-tuned v6.6 can.** [`movies/rockman2-v6.6r-84995.fm2`](../movies/rockman2-v6.6r-84995.fm2) changes 16 frames of
  input and has the same length, 84,995 frames. It plays to the end on RatNes in 9 of the 18 power-on states, and it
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
* "To the end" means that ten bytes of game state equal the reference through the last frame and 300 more: the frame-rule
  counter `$1C`, stage, Mega Man's position, both energies and the random number `$4A`. They are compared after every
  frame from 200 on. A difference that heals is allowed and is noted in the table; "breaks" means that it never healed.
* The reference is FCEUX 2.3.0. For #4410 and v6.6 it is the same movie; for v6.6r it is v6.6, the run it was tuned to
  follow. On FCEUX itself v6.6r differs from v6.6 in the random number on five frames (48,322, 48,323, 48,497-48,499).
* How long this game takes to boot depends on the RAM at power-on. On RatNes it is 10 frames shorter with `00` and 7 or 8
  frames shorter with `FF` than with FCEUX's pattern (FCEUX shows the same effect: 9 and 8). In those rows the same presses
  are played with that many leading blank frames removed. So the `.fm2` file as it stands fits only the `stripes` rows;
  a console that starts with `00` needs the input to start 10 frames sooner.

As a control, warmCabin's zipless run (#4057, 98,332 frames), which has no DelayScroll, plays to the end in all 4 of the
clock relations tried.

## 3. Results by power-on state

The number is the frame at which the run breaks for good.

| RAM | get-first / dot-offset | #4410 (85,279) | v6.6 (84,995) | v6.6r (84,995) |
|---|---|---|---|---|
| stripes | 0 / 0 | 47,824 | 18,984 | 18,983 |
| stripes | 0 / 1 | 47,824 | 18,984 | **to the end** |
| stripes | 0 / 2 | 47,824 | 18,984 | **to the end** |
| stripes | 1 / 0 | 47,824 | 18,983 | **to the end** \* |
| stripes | 1 / 1 | **to the end** | 18,983 | 18,983 |
| stripes | 1 / 2 | **to the end** | 18,983 | 18,983 |
| `00` | 0 / 0 | 47,824 | 18,984 | **to the end** |
| `00` | 0 / 1 | 47,824 | 18,983 | **to the end** \* |
| `00` | 0 / 2 | **to the end** | 18,983 | 18,983 |
| `00` | 1 / 0 | **to the end** | 18,983 | 18,983 |
| `00` | 1 / 1 | 47,824 | 18,984 | 18,983 |
| `00` | 1 / 2 | 47,824 | 18,984 | **to the end** |
| `FF` | 0 / 0 | 47,824 | 18,983 | **to the end** \* |
| `FF` | 0 / 1 | 47,824 | 18,983 | **to the end** |
| `FF` | 0 / 2 | 47,824 | 18,984 | 18,983 |
| `FF` | 1 / 0 | 47,824 | 18,984 | 18,983 |
| `FF` | 1 / 1 | 47,824 | 18,984 | 18,983 |
| `FF` | 1 / 2 | 47,824 | 18,983 | **to the end** \* |

\* In these four states the random number differs for three frames (48,497-48,499). Then everything agrees again.

* These counts are not probabilities. Nobody has measured how often a console starts in each state.
* No tuned version has been found for the other 9 states after 16,000 to 39,000 random tries in each
  [SEARCH-LIMITED: random edits of B, Up, Down and Select shortly before Air Man's scroll]:
  `stripes/0/0`, `stripes/1/1`, `stripes/1/2`, `00/0/2`, `00/1/0`, `00/1/1`, `FF/0/2`, `FF/1/0`, `FF/1/1`.
* v4.2 (85,160 frames, before Air Man's DelayScroll was added) plays to the end in the same two `stripes` states as the
  publication and breaks at 47,824 in the other four.

### Why it breaks there

A DelayScroll needs the vertical blank to arrive while the game is inside its bank-switch routine (`$C000`), a window of
33 CPU cycles. In v6.6 on RatNes the blank arrives a few cycles too early at Air Man, at `$C7A7`, `$C001` or `$C002`,
before the routine has marked itself busy. FCEUX's frame timing differs from RatNes's by about that much.

The repair adds or removes shots and Up/Down presses 2 to 34 frames before the check, which changes how long the game's own
frame takes without moving Mega Man. **Only this one spot needed it.** v6.6 with just the eight Air Man frames changed plays
to the end in the same 9 states. The other eight changes, in Wood Man's stage, only remove differences of one in the random
number that last two or three frames and have no effect; they were made before we knew that they were harmless. All later
cycle-exact spots, including the scroll out of Wily 1, hold unchanged.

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
* v6.6 and v6.6r break at 18,983. The publication plays to the end; only its random number is off, on the single frame
  48,410. RatNes gives the same three results in the states `00/0/2` and `00/1/0`.
* So the two models agree on everything compared here. (An earlier version of this page reported a
  disagreement at 48,410. That was our mistake: the check stopped at the first differing frame and did not look whether the
  game recovered.)

## 4. Lower bounds
All statements here are about RatNes's model, from the stated start, and carry the limits of section 5.

**From power-on, for every input.** `ratnes opening` finds how long the console runs before it could notice any button.
In each of the six clock relations, with RAM `00`, that is 238,672 to 238,678 CPU cycles. So no input on either controller,
changed in any cycle, can reach the last stage before 8 frames have passed [PROVEN-IN-MODEL: RatNes, RAM `00`, no reset].
That is the only bound here that covers every way to play, and it is 8 frames against a run of 84,995.

**Weapon menus.** The run changes weapon in 48 pause menus, 956 frames in all. For a menu, `ratnes search` tries every
sequence of the eight combinations of Up, Down and Start, one per frame on controller 1, from the START press that opens it.
The goal is "the wanted weapon is selected and the menu is closed". Frames are counted from the frame after that press. <!-- no-claim -->

* 47 menus are done; 1 searches are still running. The whole list is in [ratnes-menus.csv](ratnes-menus.csv).
* **33 of them have no slack**: no sequence is shorter than the one in the run [PROVEN-IN-MODEL: RatNes, RAM `00`, clock
  relation 0/0; Up, Down and Start on controller 1 only; controller 2 released, no reset].
* **7 can be closed sooner** [PROVEN-IN-MODEL, as above]:

| START press at frame | stage | weapon chosen | frames used | fewest frames | spare |
|---|---|---|---|---|---|
| 21,182 | Air Man | normal | 21 | 19 | 2 |
| 25,681 | Crash Man | Atomic Fire | 22 | 21 | 1 |
| 31,758 | Quick Man | Time Stopper | 18 | 17 | 1 |
| 42,202 | Bubble Man | Item-1 | 18 | 16 | 2 |
| 44,686 | Bubble Man | Metal Blade | 21 | 19 | 2 |
| 55,602 | Wily 1 | Quick Boomerang | 30 | 23 | 7 |
| 72,202 | Wily 4 | Item-1 | 18 | 17 | 1 |

  None of these spare frames is a saving; each one was known from the FCEUX work. <!-- no-claim -->
  * The six before Wily 1: cut alone, each of them breaks something later in the run ([closures.md](closures.md), entry
    prew1-74) [SEARCH-LIMITED: single cuts only].
  * The one at 72,202 in Wily 4 was put there on purpose in v5.9. It runs the frame counter one higher through room 32, and
    two lag frames disappear. <!-- no-claim -->

* **7 are open.** The number of states grew past the search's limit of 60,000 per depth, so RatNes gives a range: no
  sequence is shorter than the first number [PROVEN-IN-MODEL, as above], and the second is known to work.

| START press at frame | stage | weapon chosen | frames used | fewest frames |
|---|---|---|---|---|
| 59,512 | Wily 2 | Leaf Shield | 26 | 22 to 26 |
| 60,840 | Wily 2 | Item-1 | 25 | 23 to 25 |
| 68,322 | Wily 3 | Quick Boomerang | 23 | 22 to 23 |
| 74,309 | Wily 4 | Crash Bomber | 27 | 22 to 26 |
| 78,837 | Wily 5 | Metal Blade | 23 | 22 to 23 |
| 79,779 | Wily 5 | Air Shooter | 26 | 22 to 25 |
| 80,348 | Wily 5 | Metal Blade | 23 | 22 to 23 |

  Two of them do have a spare frame, and both are there on purpose:
  * 74,309: v6.4 added a blank frame, which removes a lag frame in the Boobeam fight. A search of the last 7 frames of the
    menu shows that 6 are enough. <!-- no-claim -->
  * 79,779: the extra frame keeps the parity of the frame counter that a later fight needs. Played on RatNes, the menu is
    closed after 25 frames if the cursor steps up with Up, Up+Down, nothing, Up. <!-- no-claim -->

  For the menus of Wily 2, 4, 5 and 6, exhaustive searches on FCEUX had already found the second number to be the fewest
  ([closures.md](closures.md), the second list and the entries wily123-30 and wily4-09). <!-- no-claim -->

* A, B, Select, Left and Right were not tried. In tests they changed nothing in the menu except the stored pad bytes (92,256
  sampled steps on FCEUX, 600 replays on RatNes), but that is a test, not a proof [SEARCH-LIMITED].
* Such a bound shortens nothing and does not settle the run. It says that this link of the chain, entered in this state,
  cannot be shorter. <!-- no-claim -->

## 5. How far these bounds can be trusted

* **The program.** RatNes's own proofs were re-checked here with its compiler, without network access: the program and its
  search passed. The bounds of section 4 come from that proof-checked program. The replays of section 3 used the faster
  build, which skips the proof check; they are measurements, not proofs. <!-- no-claim -->
* **The start.** The searches start from one exact console state: v6.6r played from power-on in the state `00/0/0`, to the
  START press that opens the menu. They say nothing about other ways to reach the same menu.
* **What is left out.** Controller 2 is released, the reset button is never pressed, and one input is held for a whole
  frame. The goal is tested when a frame ends. RAM is zero at power-on.
* **The model.** The theorem is about RatNes, not about a console. Whether RatNes matches the hardware is RatNes's claim and
  not something we can check here. <!-- no-claim -->

## 6. Why there is no whole-run bound yet

* RatNes's certificate checker for whole games (`liftcheck`) works only for cartridges without bank switching (NROM).
  Rockman 2 has an MMC1 cartridge.
* There is a second route for MMC1, `liftcheck places`. It accepts a table that covers every state the game can be in before
  some frame and concludes that a RAM byte cannot reach a value sooner. Its header check accepts our ROM. But it refuses two
  addressing modes that Rockman 2 uses, one of them in the sound code from about frame 122, so it would have to be extended
  first. RatNes's repository contains no such table for any game.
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
# replays: the reference is v6.6 on FCEUX 2.3.0 (librm2.so is built as in tools/harness), then v6.6r on RatNes
python3 tools/ratnes/ratnes_check.py --rom "$ROM" --lib librm2.so trace movies/rockman2-v6.6-84995.fm2 ref66.npy
python3 tools/ratnes/ratnes_check.py --rom "$ROM" --ratnes ./ratnes replay movies/rockman2-v6.6r-84995.fm2 ref66.npy
# look for a repair for another power-on state (random search; may find nothing)
python3 tools/ratnes/ratnes_check.py --rom "$ROM" --ratnes ./ratnes retune movies/rockman2-v6.6-84995.fm2 ref66.npy \
    tuned.fm2 fill:00/1/2 --seconds 900
# the ending, with RatNes's own player
python3 tools/ratnes/ratnes_check.py --rom "$ROM" rnm movies/rockman2-v6.6r-84995.fm2 v66r.rnm fill:00/0/0
./ratnes run "$ROM" --movie v66r.rnm --frames 84986 --peek 002A,06C1
# the bound from power-on, and the first menu (START at frame 9,449 of the movie is frame 9,439 here)
./ratnes opening "$ROM" --goal eq:002A:0D --power-on-get-first 0 --power-on-dot-offset 0
./ratnes search "$ROM" --start-movie v66r.rnm --start-frames 9440 --buttons -,U,D,UD,T,UT,DT,UDT \
    --goal eq:00A9:0B --goal eq:00FD:00 --max-depth 18 --max-states 60000
```

Build RatNes from its repository: `make fast` for the replays, `bazel build //:ratnes` for the proof-checked program. <!-- no-claim -->

The 16 changed frames are listed in `movies/rockman2-v6.6r-edits-vs-v6.6.json`.
