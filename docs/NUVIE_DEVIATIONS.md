# Nuvie vs the original: gameplay deviations

Where Nuvie's Ultima VI plays differently from the original DOS game (version 4.5), found by
reading the decompiled `GAME.EXE` in `SRC/` side by side with Nuvie's source. Two Nuvie versions
were compared:

* **ScummVM** master at `ed86657` (2026-12-01): C++ in `engines/ultima/nuvie/`, the Ultima VI
  Lua scripts in `devtools/create_ultima/files/ultima6/scripts/` (shipped inside `ultima.dat`).
* **Standalone Nuvie**, github.com/nuvie/nuvie at `759cc0c` (last code commit `350c89b`,
  2019-09-04; the repository now points to ScummVM).

This is a source-level comparison; nothing here was confirmed by playing either game.

Conventions:
* The original is the authority: `SRC/` rebuilds byte-identical to `GAME.EXE`. **`SRC/` line
  numbers are those of the `main` branch at `39aaf8c`**, where the comparison was made; the port
  edits on this branch shift some of them, so the function name is given too.
* Nuvie paths are relative to `engines/ultima/nuvie/` (C++) or to
  `devtools/create_ultima/files/ultima6/scripts/` (Lua, `u6/...`, `common/...`), as of `ed86657`.
* ✔ marks the items whose code was re-read on both sides for this document. The others come from
  a systematic pass, subsystem by subsystem, that cites both sides; their *confidence* says how
  sure that reading is.
* Unless an item says otherwise, **standalone Nuvie behaves the same**: almost all of these come
  from the original Nuvie code, not from ScummVM. The few ScummVM changes in these areas are
  listed in [ScummVM's changes](#scummvms-changes-to-these-systems).
* `1dN` is a uniform roll from 1 to N, as in [GAME_MECHANICS.md](GAME_MECHANICS.md). Original
  bugs are in [FINDINGS.md](../FINDINGS.md); where Nuvie behaves differently because it does not
  have one of them, the item says *Nuvie fixes an original bug*.

Contents
1. [The most noticeable ones](#the-most-noticeable-ones)
2. [Monster loot and death](#monster-loot-and-death)
3. [Combat](#combat)
4. [Magic](#magic)
5. [Objects and commands](#objects-and-commands)
6. [NPCs, party and conversation](#npcs-party-and-conversation)
7. [World, time, rest and eggs](#world-time-rest-and-eggs)
8. [Where Nuvie fixes an original bug](#where-nuvie-fixes-an-original-bug)
9. [Checked and matching](#checked-and-matching)
10. [ScummVM's changes to these systems](#scummvms-changes-to-these-systems)
11. [Not covered](#not-covered)
12. [Reproducing, and reporting upstream](#reproducing-and-reporting-upstream)

## The most noticeable ones

| | Original | Nuvie (ScummVM) |
|---|---|---|
| ✔ Spell resistance | target resists if INT(target)/2 + 15 − INT(caster) > 1d30 | caster and target swapped |
| ✔ Killing a neutral | −5 karma, and −5 more plus guards when a human yells for help | no karma; −5 when a *party member* dies |
| ✔ Hitting a sleeper | every hit wakes it | never wakes it |
| ✔ To-hit | hit if 1d30 ≥ threshold | hit if 1d30 > threshold (1/30 worse) |
| ✔ Move cost of an attack | 10 | 20 (30 with two weapons) |
| ✔ Rest and inns | restore magic points; time runs (poison, timers, hourly mana) | no magic restored; only the clock moves |
| ✔ Camping ambushes | 1 in 64 per check, guard wakes the party | none |
| ✔ Conversation keywords | match the start of any typed word, `?` wildcard | only the start of the whole line |
| ✔ Midnight moongate | any blue gate at 0:00–0:09 leads to the Shrine of Spirituality | missing |
| ✔ Yellow potion | heals 1d30 | heals fully |
| ✔ Locked doors and chests | the key must be used on them | open on "use" if the player carries the key |
| ✔ Monster weapons | n-th weapon of the list with chance 1/2ⁿ | every weapon, in standalone Nuvie and ScummVM before 2.8.0 |
| ✔ Looting a corpse | everything in it is ok to take | armour, meat, lute flagged not ok: "Stealing!!!" on the surface |
| ✔ Summon | the daemon may resist and turn hostile | always friendly |
| ✔ Dispel Magic | cures paralysis | never does (misspelt field) |

## Monster loot and death

The monster tables themselves agree: `tools/nuvie_monsters.py` compares Nuvie's `actor_tbl`
(`u6/actor.lua:70`) with `SRC/monsdata.c` for all 64 monster classes (STR, DEX, INT, HP, damage,
armour, alignment, the 15 ability flags, the spell, weapon, armour and treasure lists) and finds
one difference, the first in this list. Everything else below is in the code that uses the tables:
the original's `EGG_GivePossessions` (`SRC/egg.c:77`) and Nuvie's `actor_init` (`u6/actor.lua:519`).

1. ✔ **Guard STR is 9 instead of 30** in both Nuvie versions (`u6/actor.lua:120`; the original's
   `MonsterStr` in `SRC/monsdata.c`). It looks like the INT value copied in. Only guards spawned
   in play use the table. Guards have the STR-attack flag, so it weakens their to-hit when unarmed.
2. ✔ **Every weapon on the list is given** (standalone Nuvie; ScummVM before 2.8.0). The original
   gives the n-th weapon with chance 1/2ⁿ (`egg.c:91`), as it does for armour and treasure.
   Standalone Nuvie had no roll for weapons, so a troll always carried 6–12 throwing axes, 6–12
   spears, a sword, a bow with arrows and a club, and dropped all of it. ScummVM fixed it in
   `f10023f2c4` (2023-03-23, "Fix Ultima 6 spawned NPC weapon loadout", issue 13530), first
   released in 2.8.0 (December 2023); 2.7.1 does not have it.
3. ✔ **Too much food from the "random loot" entry.** Mages, reapers and winged gargoyles (the
   classes with `OBJ_SPELL` in their treasure list) get 1–100 food items in Nuvie, 1–10 in the
   original (`egg.c:136`; `u6/actor.lua:689-693`).
4. ✔ **Plain treasure items get quality 49 and no status.** For a treasure that is not a chest,
   gold or `OBJ_SPELL` (portions of meat, the musician's lute) the Lua writes `obj.quality = 49`
   where it means `obj.status = 49` (`u6/actor.lua:710`). The original creates them with
   quantity 1, quality 0, `LOCAL|INVEN|OWNED` (`egg.c:142`).
5. ✔ **Monster armour lacks the "ok to take" bit.** Nuvie sets status 57, then overwrites it with
   56 (`LOCAL|EQUIP`, no `OWNED`; `u6/actor.lua:628-633`). The original gives `LOCAL|EQUIP|OWNED`
   (`egg.c:112`).
6. ✔ **Looting corpses can count as stealing.** When an actor dies the original puts its whole
   inventory in the body and sets `OWNED` on every item (`OBJ_MakeDeadBody`, `object.c:997`).
   Nuvie's `U6Actor::die` moves the items with `all_items_to_container` (`actors/u6_actor.cpp:1474`,
   `actors/actor.cpp:1159`), which does not set ok-to-take, and `actor_get_obj`
   (`u6/actor.lua:2287`) treats taking an item without it as theft. With items 4 and 5, taking
   armour from a dead troll, fighter, cyclops or gargoyle, meat from a dead deer or the lute from a
   dead musician on the surface (z = 0) should give "Stealing!!!" and −1 karma, and call the guards
   if a neutral NPC is near. Monsters that leave no body drop their items with
   `inventory_drop_all`, which does set the bit, so their loot is safe.
7. ✔ **Corpse and blood differences** (cosmetic, but they move loot). In the original
   (`SetTypeUnconscious`, `combat.c:342`) a creature that is neither in the `DeadShape` list nor
   flagged no-corpse/vanishes keeps its own shape as the body, with its loot inside: sheep, snakes
   and giant spiders do. Nuvie gives them a pool of blood instead (`dead_obj_n` in
   `actors/u6_actor_types.h`), and their loot falls on the ground. Nuvie also leaves blood for
   gazers, gremlins, hydras, corpsers and rot worms, which do not bleed in the original, and adds a
   second pool for bleeding creatures whose body is blood.
8. ✔ **Berserk gargoyles from eggs are not doubled.** The original doubles STR, DEX and INT of a
   gargoyle hatched in berserk mode (`egg.c:393`); nothing does that in Nuvie
   (`core/egg_manager.cpp`, `actors/actor_manager.cpp`).

Matching: stat randomisation (`actor_randomise_stat` = `mkRandom`), chest contents and trap chance,
6–12 throwing weapons, arrows and bolts with bows and crossbows, the gold amount, no gold for winged
gargoyles from random loot, spells as invisible charges, inventory left on the ground by monsters
without a body, and loot being temporary (the original's `LOCAL`) in both.

## Combat

1. ✔ **Spell resistance is inverted.** Original `COMBAT_ResistsSpell` (`combat.c:248`): the
   target resists if INT(target)/2 + 15 − INT(caster) > 1d30. Nuvie `actor_int_check`
   (`u6/actor.lua:226`): INT(attacker)/2 + 15 − INT(defender). Avatar INT 30 against a monster with
   INT 10: never resists in the original, 63% in Nuvie; a smarter caster makes targets resist
   *more*. It gates Sleep, Mass Sleep, Harm, Disable, Charm, Kill, Mass Kill, Slime, Fear, Confuse
   and Repel Undead, for monsters' spells too. Confidence high.
2. ✔ **Killing a neutral costs no karma; losing a companion does.** `LoseHP` takes 5 karma when a
   NEUTRAL actor dies (`combat.c:849`), and the hit still calls `COMBAT_ProvokeNeutral`, so a human
   victim yells for help and `COMBAT_RaiseAlarm` takes 5 more and sends the guards (`combat.c:1081`,
   `1198`). Nuvie's `actor_hit` subtracts 5 only when a party member dies (`u6/actor.lua:1066`), and
   `actor_yell_for_help` returns at once when the defender has 0 HP (`u6/actor.lua:2226`). One-hit
   murders of townsfolk are free. Confidence high.
3. ✔ **Being hit does not wake a sleeper.** `COMBAT_showHit` clears Asleep on every hit
   (`combat.c:801`). Nuvie never does on a hit; only the 1/16 per-turn wake roll
   (`u6/actor.lua:2151`). Sleep becomes much stronger, against the party as well. Confidence high.
4. ✔ **To-hit is 1/30 worse for everyone.** Original: hit if 1d30 ≥ (DEX(def) + 30 − stat)/2
   (`__AttackTest`, `combat.c:1004`). Nuvie misses if `floor(...) >= roll` (`u6/actor.lua:508`).
   With equal stats, 15/30 instead of 16/30. Confidence high.
5. ✔ **An attack costs 20 move points, not 10.** `COMBAT_attack` subtracts 10 once
   (`combat.c:1580`). Nuvie's `Actor::attack` subtracts 10 per weapon (`actors/actor.cpp:659-664`)
   and `Events::try_next_attack` 10 more at the end (`core/events.cpp:735`). Enemies get about
   twice as many actions per player attack. Confidence high.
6. **Melee "interference" is missing.** An actor whose melee opponent is still adjacent and able
   cannot use a ranged attack in the original (`COMBAT_IsEngagedInMelee`, `combat.c:542`, message
   at `1342`). Nuvie's `combat_range_check_target` body is commented out and returns true
   (`u6/actor.lua:1298-1320`). Archers, wands and casters shoot point-blank. Confidence high.
7. **Time Stop drops the party's DEX to 1 too.** `GetDex` returns 1 only for actors not under
   player control (`combat.c:229`); Nuvie's `actor_dex_adj` for everyone (`u6/actor.lua:448`). The
   party's hit chance against frozen foes falls from about 28/30 to 15/30. Confidence high.
8. **Retreating actors use Level instead of max HP.** The original heals a retreating actor 1 HP
   (chance 1/4) while HP < MaxHP (= Level × 30) and sends it back to its mode once
   HP × 4 / MaxHP > 0 (`COMBAT_AI_Retreat`, `combat.c:2153-2157`). Nuvie compares with `level`
   (`u6/actor.lua:3275-3280`): fleeing creatures hardly ever heal and turn back almost at once.
   Confidence high.
9. **Thrown weapons left on the ground disappear.** The original moves a thrown dagger, axe or
   spear to the impact tile as a normal object (`combat.c:684`). Nuvie marks the copy temporary
   (`u6/actor.lua:1668`), so it is deleted when the party is 20+ tiles away
   (`core/obj_manager.cpp:1649`). Confidence medium.
10. **Side-stepping a blocked line of fire goes the wrong way.** The original steps perpendicular
    to the target (`combat.c:1715-1722`, and in Flank and Berserk). Nuvie's formulas have sign
    errors and aim at a far point to the north-west (`u6/actor.lua:3210`, `2882`, `2974`).
    Confidence high.
11. **Cutting a grown tangle vine does not kill the pod.** The original stores the pod's number in
    each vine segment's quality (`combat.c:2277`) and kills the pod when a segment is hit
    (`combat.c:939`). Nuvie stores 0 (`u6/actor.lua:2505`) and only prints "Tangle vine killed!"
    (`u6/actor.lua:1116`). Confidence high.
12. **Farm tools cannot be used with the player's Attack command.** The original attacks with any
    equipped item that has a damage value, scythe and pitchfork included (`combat.c:728`, `1528`).
    Nuvie has no combat type for them (`u6combat_objects`, `actors/u6_actor_types.h:240-302`), so
    the player fights bare-handed. Confidence medium-high.
13. **NPCs may fight with weapons from their packs.** `__PickWeapon` only looks at equipped items
    (`combat.c:1625`); Nuvie's `actor_get_weapon` takes any inventory weapon for non-party actors
    (`u6/actor.lua:1706`). Confidence medium.
14. Smaller (confidence medium): adjacent spear, dagger and ship attacks are ranged in Nuvie, so a
    miss drifts and is re-rolled (the original treats them as melee, `combat.c:1328`); Zu Ylem is
    used up only when something is on the impact tile (`u6/actor.lua:1607`, original always,
    `combat.c:705`); Nuvie provokes every neutral hit, not just the chosen target (`combat.c:1198`).

## Magic

Every spell script and spell helper is the same in standalone Nuvie, apart from whitespace.

1. ✔ **Spell resistance is inverted**: see [Combat](#combat), item 1.
2. ✔ **Summon never makes a hostile daemon.** The original places it on a random free tile within
   ±5 and turns it CHAOTIC ("Hostile daemon summoned") if it resists (`spell.c:1881`). Nuvie
   always creates it at (x, y − 1) with the caster's alignment, with no roll and no free-tile check
   (`u6/magic/circle_08/summon.lua:3`). Confidence high.
3. ✔ **Dispel Magic and Mass Dispel never cure paralysis.** `SPELL_DispelTarget` clears sleep,
   poison, paralysis and charm (`spell.c:1036`). Nuvie tests `actor.paralysed` (`u6/magic.lua:339`);
   the actor binding only knows `paralyzed` (`script/script_actor.cpp:234`), so the test is never
   true. Confidence high.
4. ✔ **Confuse makes enemies allies; four spells reach less far.** Confuse sets NEUTRAL (with
   assault mode, and neutrals pick no opponent, so they are pacified) in the original
   (`spell.c:1809-1832`); Nuvie sets ALIGNMENT_GOOD, so they fight for the party
   (`u6/magic/circle_06/confuse.lua:18`). Confuse, Fear, Repel Undead and Reveal cover ±7 tiles
   around the screen centre in the original, ±5 around the caster in Nuvie. Confidence high.
5. ✔ **Chain Bolt jumps 7 times instead of 6** (`spell.c:1000` `hop < 6`;
   `u6/magic/circle_07/chain_bolt.lua:18` `for i=0,6`), and Nuvie's next target need not be in
   sight of the previous one, so the bolt jumps through walls. Confidence high.
6. **Resurrect does not refill magic points, and has a narrower range of NPCs.** The original
   revives with 1 HP and full MAGIC and clears ailments (`spell.c:1322-1327`), for any body of an
   NPC below 0xE0 (`spell.c:1398`). Nuvie's `Actor::resurrect` sets HP 1 only
   (`actors/actor.cpp:1522`), and `resurrect.lua:11` accepts only NPCs below 203 (Nuvie treats
   203+ as temporary, `actors/actor_manager.cpp:106`). Confidence high for both.
7. **Help clears less.** The original's `PartyResurrect` (`map.c:437`) also removes curse, charm
   and invisibility, sets alignment GOOD, zeroes all spell timers and calls off guards and
   vigilantes. Nuvie's `help.lua` and `party_heal` (`u6/init.lua:256`) only heal and clear sleep,
   poison, paralysis and charm. Confidence medium-high.
8. **Party members never cast from a readied spellbook.** `__PickWeapon` can choose an equipped
   spellbook (1/4 chance), which casts its selected spell for its MP and level without reagents
   (`combat.c:1619-1625`, `1371-1376`). Nuvie's `actor_get_weapon` only considers charges
   (`u6/actor.lua:1707`). Confidence medium.
9. **Locate is wrong underground.** The original multiplies the coordinates by 4 when not on the
   surface (`spell.c:2500`); `locate.lua:5` does not. Confidence high.
10. **Wing Strike reaches ±4, not ±5** (`spell.c:2435` inclusive; `wing_strike.lua:20` strict).
    Confidence high.
11. **Spell range is 7, and applies to every targeted spell.** The original lets a missile fly
    while the range table gives ≤ 8 (`gfx.c:429`) and exempts Detect Magic, Detect Trap, Trap,
    Untrap, Lock and Unlock Magic (`spell.c:1475`). Nuvie rejects range > 7 for all
    (`u6/magic.lua:286`). Confidence medium-high.
12. **Three 4th-circle reagent lists are swapped on purpose.** The original's masks are Mass
    Dispel = SS|BP|NS, Poison Field = GS|SS|BP, Sleep Field = GS|GA; Nuvie uses GS|GA, SS|BP|NS
    and GS|SS|BP, with a comment that the original differs (`u6/magic.lua:505-507`). Confidence
    high.
13. **Pickpocket checks the victim's load instead of the caster's** (`spell.c:2082`;
    `pickpocket.lua:13`), so the caster can steal past the weight limit. Its karma loss is
    clamped in Nuvie (see [fixes](#where-nuvie-fixes-an-original-bug)). Confidence high.
14. Smaller (confidence medium): Detect Trap succeeds when INT ≥ 1d30 instead of 1d30 < INT
    (`spell.c:1554`, `detect_trap.lua:14`); Magic Arrow's dodge uses float division, about 1/30
    more often (`spell.c:785`, `magic_arrow.lua:8`); Douse and Ignite ignore campfires
    (`spell.c:930`); Conjure, Clone, Insect Swarm and Tremor centre on the caster rather than the
    screen centre (the same spot when the Avatar casts).

## Objects and commands

1. ✔ **Yellow potions heal fully.** The original heals 1d30 (`objcmd.c:1906` →
   `SPELL_DoHeal`, `spell.c:1019`); Nuvie calls `heal()`, which sets HP to the maximum
   (`usecode/u6_usecode.cpp:1619`). Confidence high.
2. ✔ **Locked doors and chests unlock themselves when the player carries the key.** "Use" on a
   locked door says "locked" and on a locked chest "No effect" in the original
   (`objcmd.c:1445`, `1505`); the key has to be used on the lock (`objcmd.c:1535-1584`). Nuvie's
   `use_door` and `use_container` look for the key in the inventory and unlock
   (`usecode/u6_usecode.cpp:450-457`, `665-673`). Confidence high.
3. **Readied items weigh their whole stack and contents.** The original's equip weight counts one
   unit of each equipped item, without quantity or contents (`STAT_ComputeWeights`,
   `status.c:236-246`), and the carry checks use it. Nuvie counts everything with its quantity
   (`Actor::get_inventory_weight`, `actors/actor.cpp:880`). A party with readied arrows or bolts
   gets "The total is too heavy" much sooner. Confidence high.
4. **The silver horn summons serpents next to the party.** The original refuses while a temporary
   silver serpent exists, then tries to hatch up to 3 serpents from eggs in free spaces just
   outside the screen, each with `rand(4,8)` + 1 body segments, and says "None generated!" if it
   cannot (`objcmd.c:3046-3099`). Nuvie refuses only if a live serpent is within 8 tiles, and
   always creates 3 at 2d7 − 8 around the player, with no free-space test
   (`u6/usecode.lua:42-62`). Confidence high.
5. **Fishing has no hourly limit.** The original catches at most one fish per game hour
   (`CaughtFish`, reset at `gameloop.c:985`) with a 1-in-5 roll (`objcmd.c:2565-2599`). Nuvie has
   no limit and catches on 21% (`usecode/u6_usecode.cpp:1150-1198`). A fish too heavy to carry is
   lost in the original, put on land in Nuvie. Confidence high.
6. **Digging.** The original digs a hole only at one surface spot (0x2C3, 0x343) and, on levels
   1–4 on tiles 0x6C–0x6F, finds a fountain 1 time in 32 or else a nugget 1 in 10
   (`objcmd.c:2669-2716`). Nuvie gives 10% for a find, then 50/50 fountain or nugget, accepts
   tile 540, and digs a hole on any dungeon level above an up-ladder
   (`usecode/u6_usecode.cpp:1225-1350`). Confidence high.
7. **Drawbridges and portcullises never refuse.** The original says "Can't close the drawbridge"
   with anything on the bridge, "Can't open" when the path is blocked, and will not close a
   portcullis on an NPC (`objcmd.c:2156-2214`, `2289`, `2320`). Nuvie checks nothing
   (`usecode/u6_usecode.cpp:557-618`, `883-1011`). Confidence high.
8. **No skiff aboard ships.** Boarding a ship from a skiff stows the skiff, and leaving a ship
   away from land puts the party in it (`objcmd.c:2759`, `2780`; `npctrack.c:735-799`). Nuvie
   only says "Only next to land." (`usecode/u6_usecode.cpp:1782-1797`). Confidence high.
9. **Edible items differ.** In the original a bucket of milk can be drunk (the bucket is used up)
   and garlic and dragon eggs cannot be used (`objcmd.c:141-150`, `3328-3342`). Nuvie lets you eat
   garlic (a reagent) and dragon eggs, and milk is not usable (`usecode/u6_object_types.h:126-143`).
   Confidence high.
10. **Cannon damage is fixed.** The original does 1d60 to whatever is hit (`objcmd.c:1982`); Nuvie
    32 to actors, nothing to objects except −20 to a ship's hull (`core/effect.cpp:182`).
    Confidence high.
11. **Stealing a container ignores what is inside.** The original's `IsOkToGet` checks the
    container and everything in it, and `SetOkToGet` marks them all (`objcmd.c:117-136`). Nuvie
    tests and sets only the container (`u6/actor.lua:2284-2309`). Confidence medium-high.
12. Smaller (confidence high unless noted): well and cow have no "too heavy" check
    (`objcmd.c:1801`, `1822`; `fill_bucket`, `usecode/u6_usecode.cpp:2133`); the fountain wish
    accepts "Mead" instead of "Meat", succeeds 25% instead of 20%, and swaps the "Failed" and "No
    effect" messages (`objcmd.c:2625-2667`; `usecode/u6_usecode.cpp:1386-1412`); lockpick breaks
    and crystal-ball harm are 1/30 more likely (`objcmd.c:1523-1531`; `usecode/u6_usecode.cpp:1685`,
    `1468`); the powder keg damages only actors, and a frame-12 magically locked door can be blown
    open (`objcmd.c:2068`; `u6/init.lua:499-545`); bomb and gas traps are centred on the actor
    instead of the chest (`objcmd.c:1361`; `u6/actor.lua:3683`, medium); runes do not need the
    matching moonstone next to the force field (`objcmd.c:2539-2552`; `usecode/u6_usecode.cpp:736`,
    medium).

## NPCs, party and conversation

1. ✔ **Keywords match only the start of the whole input.** The original's `str_i_compare`
   (`talkdr.c:161`) splits what the player typed into words and matches a keyword against the start
   of any of them, with `?` as a wildcard. Nuvie's `check_keywords`
   (`core/converse_interpret.cpp:1184`) cuts the whole input to the keyword's length and compares
   once. "where is the healer" finds "heal" in the original and gets the default answer in Nuvie.
   Confidence high.
2. ✔ **Inn sleep does not restore magic points.** The original's inn rest heals on-screen members
   by 1d(missing/2) + missing/2, sets MAGIC to the maximum (`HealPartyMember`, `rest.c:208-227`;
   `talkdr.c:975`) and runs `PassTime(60)` until 5:00. Nuvie's `SleepEffect`
   (`core/effect.cpp:898-907`) heals every member, never to the top on an even deficit, does not
   touch magic, and only moves the clock (see [World](#world-time-rest-and-eggs), item 2).
   Confidence high.
3. **Stats raised by conversations are not capped at 30.** `OP_ADDSTR`, `OP_ADDINT` and
   `OP_ADDDEX` cap at 30 (`talkdr.c:483-508`); Nuvie's opcodes add without a cap
   (`core/converse_interpret.cpp:1079`). Repeated level-ups at the shrines can go past 30.
   Confidence high.
4. **Most preset conversation variables are never set.** `TALK_initTalk` sets DEX, day,
   experience, hour, INT, month, STR and year (`talk.c:24-47`), and the letter variables keep their
   values between conversations; `#N` counts the party members on screen. Nuvie's `init_variables`
   sets only G, K, L, N, O, P, Q and W, resets everything at each talk, and makes `#N` the party
   size − 1 (`core/converse.cpp:233-253`). Scripts that test these read 0. Confidence high on the
   code; which NPC scripts test them was not checked.
5. **Party tests in scripts ignore distance and state.** The original's in-party test requires the
   member on screen and not dead, asleep or paralysed (`talkdr.c:552`); its party-member count,
   "who has it" and "is on screen" also look only at what is on screen (`talkdr.c:510`, `537`,
   `542`). Nuvie tests membership only, searches the whole party, and checks ±5 squares from the
   NPC (`core/converse_interpret.cpp:993`, `997`, `1039`, `1055`). NPCs react to companions who are
   far away or out cold. Confidence high.
6. **Giving an item through a conversation makes a new one.** The original moves the real object
   with its stack and contents (`talkdr.c:916`); Nuvie deletes 1 and creates 1 fresh item
   (`core/converse_interpret.cpp:661`). Confidence high on the code.
7. **Schedules override hostility and arrests; weekdays are ignored.** The original's hourly
   `UpdateSchedules` (`npctrack.c:2607-2630`) only changes NPCs in a schedule mode or retreating,
   so hostile townsfolk and arresting guards keep their mode, and it calms vigilantes every hour.
   It also honours weekday entries. Nuvie sets the schedule's mode on any non-party actor when the
   entry changes, never resets vigilantes, and has the weekday commented out
   (`actors/actor_manager.cpp:627`, `actors/actor.cpp:1218-1268`). Confidence high, medium for the
   weekday part.
8. **Guards arrest even before Lord British has spoken to you.** `GuardArrest` sends the guard
   back to its schedule unless Lord British's flag 0x80 is set (`npctrack.c:1911-1918`); Nuvie has
   that check commented out (`caught_by_guard`, `u6/actor.lua:2397`). Confidence high.
9. **Beggars chase from the wrong place.** Mode 0x96 approaches only while its schedule spot is
   within 4 squares of the party (`npctrack.c:2066`); Nuvie's `actor_wt_beg` measures from the
   NPC and has an and/or precedence slip (`u6/actor.lua:3396`). Mode 0x97 has no Nuvie entry.
   Confidence high.
10. Smaller (confidence high, minor): tavern brawlers use the player's position instead of their
    brawl spot (`npctrack.c:2045`; `u6/actor.lua:3408`); a tangle vine never tries its second
    direction because `move_tanglevine(...) == 0` compares a boolean with 0
    (`u6/actor.lua:3032`, `3043`; original `combat.c:2291`).

## World, time, rest and eggs

1. ✔ **Camping never restores magic points, and heals differently.** The original's
   `HealPartyMember` (`rest.c:208-227`) heals 1d(missing/2) + missing/2, so a full heal is possible,
   and sets MAGIC to the maximum. It runs only after 4 hours or more, if the 12-hour counter is 0
   and the rest was not interrupted (`rest.c:495`), and only for members before the first one who
   had no food. Nuvie's `TimedRest::~TimedRest` (`core/timed_event.cpp:747-768`) heals after any
   length of rest, heals the first N members where N is how many ate, never fully on an even
   deficit, and never touches magic. Confidence high.
2. ✔ **No world processing during rest or inn sleep.** The original calls `PassTime(10)` per rest
   step (`rest.c:449`) and `PassTime(60)` at inns, which runs poison, status wear-off, spell timers,
   torches, the regeneration ring, terrain damage, schedules and the hourly mana gain
   (`gameloop.c:969-978`). Nuvie's `TimedAdvance` only calls `inc_minute`
   (`core/timed_event.cpp:597`). No poison damage while camping, timers and torches do not run down
   over 9 hours, sleep, paralysis and charm do not wear off, no mana per hour. Confidence high.
3. ✔ **No night ambushes.** The original rolls 1 in 64 on some rest steps for 1–8 wolves, snakes,
   giant rats or gremlins outside the view; with a guard: "You hear something!" and the party
   wakes, without one the party stays asleep and is not healed (`rest.c:156-200`, `455-490`).
   Nuvie has `// FIXME: chance for random enemies to attack` (`core/timed_event.cpp:795`).
   Confidence high.
4. ✔ **The midnight moongate is missing.** Any blue moongate entered at 0:00–0:09 leads to the
   Shrine of Spirituality (0x18, 0x1D, level 1) (`npctrack.c:853-860`). Nuvie has no such rule
   (`enter_moongate`, `usecode/u6_usecode.cpp:2577-2645`). Confidence high.
5. ✔ **A moon in phase 0 makes the gate keep you in place.** The original goes to moonstone
   `phase`, 0–7 (`npctrack.c:863-877`). Nuvie asks for moonstone `8 − phase`
   (`usecode/u6_usecode.cpp:2634`, `2637`); for phase 0 that is 8, out of range, and the party
   "stays put" (`core/weather.cpp:70-75`). Moon phases and gate visibility otherwise match. Also,
   when both moons are equally placed the original decides by the half-hour, Nuvie always picks
   Felucca. Confidence high.
6. **No natural eclipse.** The original also has an eclipse on day 1 of months 3, 6, 9 and 12
   (`gameloop.c:1017-1019`); Nuvie only has the spell's (`core/weather.cpp:150-155`). Confidence
   high.
7. **Fire terrain hurts fire-immune creatures.** Lava, fires and fire fields do not damage
   monsters immune to fire in the original (`gameloop.c:574-577`); Nuvie's `actor_tile_dmg` checks
   poison and sleep immunity but not fire (`u6/actor.lua:370-381`). Skeletons, ghosts, wisps and
   hydras can be killed with fire fields. Confidence high.
8. **Wind changes about four times as often.** 1 in 64 per minute in the original
   (`gameloop.c:738-751`), a new wind every 1–30 minutes in Nuvie (`core/weather.cpp:190-223`).
   Confidence high.
9. **No "I hear something" warning from eggs.** When hostile creatures hatch off-screen, Shamino
   says where 3 times in 4, once (`egg.c:397-409`). Nuvie has no warning. The original also places
   extra creatures off-screen and deletes those it cannot place (`egg.c:351-356`,
   `COMBAT_TryTeleport`), and leaves a day or night egg checked at the wrong hour unhatched, so it
   is tried again at the next area load (`egg.c:263-272`); Nuvie tosses creatures around the egg
   with no off-screen rule and marks such an egg as done (`core/egg_manager.cpp:190-201`).
   Confidence high for the warning, medium for the rest.
10. Smaller (confidence medium): rest is refused for different reasons (the original looks for
    building walls in the 11×11 view, wet tiles, and any evil or chaotic actor in the loaded area,
    invisible ones included, `rest.c:88-101`; Nuvie `core/party.cpp:854-900` uses visible walls
    within 5 tiles, a range of 24, and skips invisible actors); Protection does not shield from a
    damaging object you try to pick up (`objcmd.c:942`; `core/obj_manager.cpp:1012`).

## Where Nuvie fixes an original bug

These follow [FINDINGS.md](../FINDINGS.md) rather than the original's behaviour. The native port
has all five as fixes, off by default ([port/FIXES.md](port/FIXES.md): `pickpocket-karma`,
`fishing-water`, `explosion-area`, `egg-modes`, `submission-amulet`):
* Pickpocket's karma loss is clamped (the original subtracts 5 without a clamp and can wrap).
* Fishing tests the four orthogonal neighbours for water (the original tests the diagonals).
* The powder keg blast is 5×5 (the original's area is off by a row).
* Each egg embryo uses its own combat mode (the original applies the first embryo's to all).
* The Amulet of Submission check looks at the whole party (the original tests the Avatar once per
  member).

## Checked and matching

* **Monsters:** all table values but Guard STR; stat randomisation; loot rules apart from the items
  above; XP = (STR+DEX+INT+ARM+DMG+HP)/4 for evil and chaotic kills, capped at 9999.
* **Combat:** weapon damage, armour values and ranges; damage 1d(dmg) − 1d(armour); undead half
  damage and its exemptions; glass sword; poison 1 in 4; acid slug and gremlin item lists; corpser
  drag; wound messages and the critical-flee rule; Lord British immortal; skiff, raft and ship
  damage; breakable objects; arrows, bolts, triple crossbow spread, wand vanish chance, boomerang,
  oil; ranged miss drift (since ScummVM `611986a9c2`); guard and vigilante alarm rules; opponent
  choice; the other combat AI modes.
* **Magic:** level and MP cost, move cost, no random failure, Negate Magic; the other 77 reagent
  lists and all incantations; damage of every attack spell; durations of Light, Great Light,
  Infravision, Negate Magic, Time Stop and Eclipse; Heal, Great Heal, Create Food, Conjure, Insect
  Swarm, Web, Clone, Replicate, Enchant, Wizard Eye, the mass spells, Death and Poison Wind,
  Armageddon, Gate Travel, Seance; monster spell choice; staffs; potion colours.
* **Objects:** keys and lockpicks; torches; gems; moonstones; the orb; crystal ball limits; sextant
  (since ScummVM `1782054d05`); balloon; churn; beehive; horses; deeds; breaking thrown items; carry
  limit 2 × STR; theft karma and guards; pushing NPCs (since ScummVM `8bae961208`); the four trap
  types; the powder keg fuse; sundial; vortex cube; telescope; secret doors.
* **NPCs and conversation:** joining and leaving the party (8 at most); karma 0–99; healing and
  curing; experience cap; refusal to talk; wander, graze, loiter, farm, patrol, guard, like,
  unfriendly and stationary behaviour; retreat distances; the alarm; the jail sequence; experience
  lost on resurrection.
* **World:** status wear-off rolls; torches; regeneration ring; the 1/1001 vanishing of rings and
  the storm cloak; terrain damage values; hourly mana for the Avatar, mages, swashbucklers and
  bards; the 12-hour rest counter; turns and movement points; moon phases and gate visibility;
  daylight; hull repair; ladders; egg hours, chance and counts (since ScummVM `e35c10c4a8` and
  `0543594c38`); gargoyle grazing.

## ScummVM's changes to these systems

The U6 Lua scripts differ between standalone Nuvie and ScummVM only in these gameplay commits
(`git log -- devtools/create_ultima/files/ultima6/scripts/u6/actor.lua`):

| commit | date | change |
|---|---|---|
| `2556e4d936` | 2023-03-08 | throwing weapons stay readied |
| `f10023f2c4` | 2023-03-23 | monster weapon loot rolled (issue 13530) |
| `611986a9c2`, `12da032467`, `0c5f74b1b4`, `de64a96598`, `1b26c60841` | 2023-12-12 | ranged attack rework: collision, miss re-roll, triple crossbow targets, boomerang, thrown weapon placement |
| `cfa91ad190`, `cf736c2f36` | 2024-02-12 | flask of oil fire placement; thrown weapon placement |

On the C++ side the relevant ones found are the egg hatching odds and counts (`e35c10c4a8`,
`0543594c38`), pushing NPCs (`8bae961208`) and the sextant in the gargoyle land (`1782054d05`).
All of them bring Nuvie closer to the original.

## Not covered

Party formation and follower movement, path finding, the hand-over of the active member, the light
and line-of-sight flood fill (`visible.c`) against Nuvie's light model, and anything presentational
(graphics, sound, interface). Savage Empire and Martian Dreams were not looked at.

## Reproducing, and reporting upstream

To get the sources:

    git clone https://github.com/nuvie/nuvie
    git clone --filter=blob:none --sparse https://github.com/scummvm/scummvm
    git -C scummvm sparse-checkout set engines/ultima/nuvie devtools/create_ultima

The monster table check:

    python3 tools/nuvie_monsters.py SRC nuvie/data/scripts/u6/actor.lua \
        scummvm/devtools/create_ultima/files/ultima6/scripts/u6/actor.lua

These findings were made with AI assistance. ScummVM's `AI-GUIDELINES.md` asks that AI help be
disclosed in pull requests, that commits, pull requests and their messages be written by people,
and that AI never be an author of submitted code. An issue or fix sent upstream should be written
by the person sending it, from the evidence here, and say that AI helped.
