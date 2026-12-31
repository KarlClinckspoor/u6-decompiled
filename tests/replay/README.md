# Replay sessions

What the replay DOS build's runs read (docs/replay.md):

- `sessions.toml`: key scripts for `tools/rp.py record` and `check`, and `[_chargen]`, the
  character creation every run starts from (below).
- `sounds.toml`: sessions beside the sound emitters and in combat, for `tools/soundcmp.py`, which
  compares the PC speaker's waveforms in DOS and in the port. They have no goldens.
- `first.rec`: the first real session's recording (`[first]`; Exhume's layout, `NAME.rec` in
  `[replay] sessions`). `python tools/rp.py check OUT --rec tests/replay/first.rec` replays it
  twice and compares.
- `smoke.rec`: `[smoke]`'s recording (sha1 38457496...). `python tools/rp.py port-check OUT --rec
  tests/replay/smoke.rec --all` checks it against the port, like first.rec.
- `setup.rec`: `[setup]`'s recording (sha1 bc9cc110...), from its edited saved game; replay it
  with `--session setup`. Likewise `shrine.rec` (`[shrine]`, 484d23bc...), `drake.rec`
  (`[drake]`, 3e4fb65e...) and `endgame.rec` (`[endgame]`, b7a8df86...). first.rec is
  e01afca1....
- The critical findings of docs/CODE_REVIEW.md each have a session: potions (CR-001), invhang
  (CR-002, not a test: it hangs), cr003, keg (CR-004), cr005, cr006 and cr006b, cr007, fountain
  (CR-008), shop (CR-009), cr010. cr003.rec was recorded in the port (`python tools/rp.py
  port-record OUT cr003`: its `port_keys` click the map, which DOS's key feeder cannot) and
  replayed in DOS; the others in DOS. `rp.py port-check ... --fixes all` replays them in the
  port with its fixes on (docs/port/FIXES.md): each then differs from DOS where its fault is,
  and every other session stays identical.
- `quest.rec` is the whole quest, played in the port from `quest.keys` (`[quest]`'s `keys_file`: a
  line GAP:AX for each key, and `#` notes that say what is done; the only cheat is the game's own
  debug teleport) with DOS's seed, free memory and CPU speed, and replayed in DOS. Its dump is
  2.9 GB, so check it alone.
- The sessions from `[move]` on were drafted from docs/COVERAGE.md's "Never run" lists. With
  `--fixes all`, move-pack (CR-022), thief (CR-011), dig-deep (CR-047, eggs near that cave) and
  cast-click (`explosion-area`) differ from DOS where that one fix acts, and quest where three do
  (`submission-amulet`, `egg-modes`, `cache-rebuild`; each other fix alone leaves it identical);
  the others stay identical.
- Videos: `python tools/rp.py port-check OUT --rec tests/replay/NAME.rec --session NAME --video
  build/videos` (or `rp.py port ... --video FILE`) writes the port's replay of a session as an
  .mp4. It is DOS's run, since the port's replay is identical to DOS's. The videos stay out of
  git (`build*/`).
- All of them were made with the replay build as it is: a change to that build's code size
  changes the far memory GAME records (farcoreleft), so the recordings are made again
  (`python tools/rp.py check OUT --session NAME`, then copy OUT/rec/RECORD.OUT here).
- A session's `setup` in sessions.toml: `tools/u6save.py` commands (teleport, give, npc, set)
  applied to the character's saved game, the stage every run of that session starts from, in
  `build/dos/stage-NAME` (`python tools/rp.py stage NAME` makes and shows it). Replaying its
  recording takes `--session NAME` too, for the same stage. A test set-up goes through the saved
  game rather than a cheat at run time, so DOS and the port start from the same files.
- `dosbox-x.conf`: the DOSBox-X configuration of every recording and replay (exhume.toml's
  `[replay] dosbox_conf`). It is `exhume/tools/replaydos.mjs`'s own default, as a file: js-dos's
  hardware (a Sound Blaster 16 with an OPL3, an MPU-401, 16 MB), no sound output, the dynamic
  core at a fixed 300000 cycles with turbo, so a replay runs as fast as the host can. replaydos
  starts DOSBox-X with `-defaultconf`, so no user configuration is read. `tools/rp.py record`
  runs the same file with the same switches and the same kind of start-up batch, so that a
  recording and its replays load the program at the same segment (the user's DOSBox-X settings,
  or another start-up, moved it by a paragraph).
  Its `[dos]` settings load the program where js-dos does, with the same environment block
  (docs/replay.md, "js-dos and DOSBox-X").

Nothing from the game is in this folder: the saved game is made from your copy of the game by
the real U.EXE at every run (or taken from the cache).

## Goldens (golden/)

`golden/NAME/golden.json` is session NAME's reference from DOS, so the port can be checked
without running DOS at all:

    python tools/rp.py golden [NAME ... | all] [--check]     # make DOS's references: needs DOSBox-X
    python tools/rp.py verify [NAME ... | all] [--all]       # the port against them: no DOS
    make golden / make verify                                # the same, SESSIONS=, VARIANTS=

- **Making one:** `rp.py golden` replays the recording in DOS twice from the session's stage,
  requires the two runs identical (dumps and saved games), then `tools/u6golden.py` writes the
  golden. `--check` compares new DOS runs with the committed golden instead, writing nothing.
- **With an enhancement on:** a session with an `enhance` (`enh-...`) has a second recording and
  golden, `enhanced/NAME/session.rec` and `golden/enhanced/NAME`, made by `rp.py enhanced NAME`
  in the port, since DOS has no such run. `verify` replays both, and fails if the second has
  DOS's digests: the enhancement would then have done nothing. Look at the second's screens
  before committing it, as nothing else says it is right.
- **What it holds:** digests, no game data and no dump, as Exhume's (exhume/tools/golden.py):
  - a BLAKE2b-64 digest of each dump section at each checkpoint, taken as replay.py compares
    DOS with the port (the masks, the string junk, far segments replaced by the block they
    name);
  - the SHA-256 of the recording, of the replay DOS build (a golden made by another build is
    flagged), of every file of the session's stage, and of every file of DOS's SAVEGAME, with
    the names of those the session changed.
- **Stale:** a golden fails, and must be made again, when any of these has changed:
  - its recording;
  - its stage (the setup, the character, u6save.py);
  - the `golden/segslots*.json` it was made with.
- **Kept DOS runs:** `rp.py golden` keeps each session's first DOS run
  (build/golden-work/NAME/dos1, about 4 GB in all with the long run's 1.1 GB).
  `rp.py golden --redigest` writes the goldens again from those runs without DOS, for example
  after segslots.json changes. A session with no kept run, or whose recording has changed, is
  replayed as usual.
- **The far segments:** `golden/segslots.json` lists the words of the dump sections that hold a
  far segment: 1,867, most of them the graphics driver's tables of far pointers.
  replay.py's compare finds them by comparing DOS's dump with the port's; a golden has one side
  only, so they are listed. `tools/segslots.py` gathers them from DOS and port runs of every
  session (`rp.py port-check` folders, or DOSRUN+PORTRUN pairs). The long run added 84 that no
  shorter session reaches: a new session that goes somewhere new may need its runs added, which
  shows as a session whose GDRV differs in every build alike. Two adjustments in u6golden.py's
  digest:
  - a pointer to far block 0 counts as 0, because that block's segment is 0 in the port;
  - a checkpoint before the game's far blocks exist (no SEGS) takes the run's first SEGS, as
    replay.py's compare does.
  A change to the list means making every golden made with it again. So the words that the sessions
  of 2026-12-28 added are in a second, longer list, `golden/segslots-2.json`, and the quest's in a
  third, `golden/segslots-3.json`: a golden names the
  list it was made with and is compared with that one, and new goldens are made with the longer.

## The character: U.EXE, scripted

`tools/rp.py chargen` (and every `record`, `replay` and `check` before it runs) copies your game
directory to a scratch C:, runs **U.EXE** there in DOSBox-X with the keys of `[_chargen]`, and
keeps the `SAVEGAME/OBJLIST` it writes in `build/dos/stage/` (beside the replay build, which a rebuild empties), which every run then copies
over the game. It is cached by a sha1 over its inputs (U.EXE, your OBJLIST, the key program, the
DOSBox-X configuration and executable) and checked against `objlist_sha1`: any other result fails.

The keys go through the gypsy's questions, the name and the portrait screen: Escape (the
introduction), C (create), the name `Avatar`, M (male), C (create, with the first portrait),
the woods' and the gypsy's passages, **A** to every one of the seven questions, Escape through
the rest and the moongate introduction. U.EXE then runs GAME.EXE, which in that scratch copy is
a 63-byte program of ours (`rp.py`'s `STUB_EXE`) that exits.

The character: **Avatar, male, the first male portrait** (OBJLIST 1C72h = 7), strength 17,
dexterity 20, intelligence 22 (magic 44), level 3, 370 experience, 90 hit points, karma 75.
OBJLIST sha1 `01572292630827a62cfdfabb0018f7db2f2b2951` (7,539 bytes: U.EXE writes the first
1C73h bytes over the installed file, which is longer).

### Why it is the same every time

U.EXE is not deterministic by itself: `main` seeds rand() with `srand(time(0))`, the gypsy's
questions are shuffled with rand() (`Shuffle`, chargen.c), and from the first answer on her
pattern animation calls rand() once a frame (`DrawPattern`), so the second round's pairs depend on
how many frames passed before each key. Answer A always picks the lower virtue of a pair and B
the higher, but no fixed answers give the same strength, dexterity and intelligence whatever the
pairs (each virtue's gains differ, and the round winners depend on the pairing).

So the keys are typed by `tools/keyfeed.py`'s KEYFEED.COM, a TSR of ours loaded before U.EXE,
in mode `dos`: it answers Turbo C's `kbhit` (int 21h 0Bh) "no key" until it has been asked N
times since the last key (`KEY/N`, default `gap`), then gives the key to `getch` (int 21h 07h);
and it answers `getdate`/`gettime` (int 21h 2Ah, 2Ch) with `date` and `time`. The seed is then
fixed, and every key arrives in the same frame on every host: the same OBJLIST came out at fixed
300000 cycles with turbo, at fixed 60000 without, and at `cycles=max`; a different `time` gives a
different character (strength 18, intelligence 21 at 12:00:07), so the clock really is the seed.

## The title, the menu, character creation and the ending, screen by screen

`U.EXE` and `END.EXE` are not recorded (RECORD.OUT is `GAME.EXE`'s), so their screens are compared
themselves. Seven sessions of sessions.toml, `_title`, `_menu`, `_intro`, `_gypsy`, `_transfer`,
`_transfer5` and `_ending`, run the program in DOSBox-X and in the port with the same keys, and at every
"shot" (every second look at the keyboard) and every key the screen (A000h, 64,000 bytes) and the
palette (768 bytes) are kept. Savage Empire's and Martian Dreams' screen sessions are the model.

    python3 tools/rp.py start-screens OUT --session _title      # DOS and the port, every frame compared;
                                                                # the first four that differ as PNGs
    python3 tools/rp.py golden _title                           # two DOS runs, each frame's digest
    python3 tools/rp.py verify _title                           # the port against them; no DOS

What makes a run the same every time, on both sides (`tools/keyfeed.py`'s `timer`; `port/u/utest.c`,
reached only by the test options `--feed-dos`, `--tick-polls`, `--date`, `--u-segment`, `--start-args`):
- the keys and the shots come at counted calls of `kbhit`, and the clock stands still, as for
  `[_chargen]`;
- the program's timer routine (int 1Ch: the stars, the moongate's light) is called at every second
  `kbhit`, not 18.2 times a second;
- `TIM_calibrate`'s result, the loops the PC does in a tick, is the port's 20000: the animations'
  steps are scaled by it;
- the noise of the bedroom's television and of the gypsy's flask is bytes of `U.EXE`'s own code, and
  DOS relocates some of them: the port relocates its copy to where DOS loads the program (the session's
  `segment`; `start_dos` asks DOS for it at every run). Without this option the port shows the file's bytes: noise too;
- DOS says it has five drives (its default), as the port does; DOSBox-X says 26.

There is no mask and no tolerance: every frame has to be the same. Not seen: what the programs draw between two
looks at the keyboard (the fades, the gypsy's hand pouring a vial: only their results), and anything that
needs the music or the mouse (the sessions run without both).

## The keys of a session: KEYFEED.COM, not AUTOTYPE

A session with `feed` in sessions.toml is typed the same way, by KEYFEED.COM in mode `bios`
(int 16h functions 1/11h and 0/10h, which GAME's `KBD_GetKey` uses, N polls apart), loaded high
(`LH`) so that conventional memory is as in a replay. It also gives GAME the fixed clock, so
`OSI_timeSeed` (RAND.ASM, int 21h 2Ch) makes the same seed: a recording of a script is the same
file every time (the smoke session: five recordings, one RECORD.OUT sha1). It can type what
AUTOTYPE cannot (ctrl+s, the game's save). Two masks in exhume.toml cover the two vectors it
hooks, which a replay does not have.

Recordings typed by DOSBox-X's AUTOTYPE (a session without `feed`) hung now and then: 3 of 37
recordings of the smoke session here (2026-11-26), as in tasks 6 and 7. Two kinds, both in
DOSBox-X, with a trace (`UWRPTRACE=0,1`) and DOSBox-X's `-time-limit 200` for a clean stop that
flushes the files:
- the game was not hung: after its 20th key it went on polling the keyboard (2,484 KEY hook
  calls, all 0, with the mouse polls between) for the remaining 100 s, but none of the last six
  keys, F9 among them, ever reached the BIOS buffer;
- DOSBox-X itself stopped: it ignored its own `-time-limit` and was killed at 260 s.

AUTOTYPE types from a host thread of its own, in real time; what goes wrong inside DOSBox-X was
not traced further. Neither the game nor the harness is involved in what was seen: the game
kept polling, and the harness only reads the BIOS through the game's own int 16h calls. The earlier
reading, that a comment block at the top of this conf caused it, was a coincidence of two
hangs; it did expose a real bug, now fixed: `rp.py record` replaced the first `[cpu]` in the
file's text, so a comment mentioning `[cpu]` received `cycles=max` and the real section lost
its cycles (it now edits the section, `conf_set`). With KEYFEED, the smoke session with such a
comment block recorded five times out of five.

## The long run (longrun.rec)

The session `longrun` is not in sessions.toml: tools/rp.py makes it from the map (`longrun_spots`,
`longrun_session`):
- **The party:** the Avatar, Dupre, Shamino and Iolo, plus Jaana, Gwenno, Julia and Sentri. All
  eight have 255 HP, strength and dexterity 30, and level 8.
- **The spots:** a 5x5 grid over the surface and a 3x3 grid over each of the five levels below.
  Each point moves to the nearest passable tile within 40; points with none are skipped, which
  leaves 67 spots.
- **At each spot:** GAME's own debug teleport (Alt+2 1 4 on the keypad, keyfeed's `altnum+214`;
  then x, y and z in hex, each ended by Enter), then left, down, right, up, five times.

That is 2,078 keys including F9. `U6_LONGRUN_SPOTS=N` makes a short trial.

**Recording:** 1,841 s in DOSBox-X, a STATE.OUT of 1.1 GB, 2,079 checkpoints. The runs need a
longer limit than the default:

    python3 tools/rp.py check OUT --session longrun --timeout 2500
    python3 tools/rp.py port-check OUT --rec tests/replay/longrun.rec --session longrun --all \
        --timeout 3600 [--dos A_CHECKS_REP1]

**Results (2026-11-27):**
- The recording and two DOS replays are identical at every checkpoint, and so are their saves.
- All four port builds equal DOS at every checkpoint, and in the saves.
- A Linux build replays it in about 7 minutes, a Windows build in under 30 s.

A comparison holds two 1.1 GB dumps at once: about 2.2 GB in Python.
