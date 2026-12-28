/* The fixes: corrections of the original game's faults (docs/CODE_REVIEW.md's critical
 * findings), each off unless the player turns it on (--fixes, or fixes= in u6port.cfg). Off,
 * the port plays exactly as DOS does: the game's code tests them only in port-only lines of
 * SRC (SRC/u6port.h's U6_FIX, under !__TURBOC__), so the DOS builds never see them. The set is
 * chosen before the game starts and never changes while it runs; a session played with fixes
 * is recorded with them (replay.c's format 5) and replays with them. docs/port/FIXES.md.
 *
 * Ultima VI's list: the bits here, the table in fixes.c (rt_flags); the parsing, the names and
 * the recording's list are the runtime's (runtime/sys/rtfixes.h). */
#ifndef PORT_FIXES_H
#define PORT_FIXES_H
#include "rtfixes.h"

/* bit i of enhance_on: the fix in entry i of the table (fixes.c) */
enum {
	FIX_VORTEX_CUBE,        /* CR-001 */
	FIX_INVENTORY_SCROLL,   /* CR-002 */
	FIX_CAST_TARGET,        /* CR-003 */
	FIX_KEG_FUSE,           /* CR-004 */
	FIX_HEALER_BODY,        /* CR-005 */
	FIX_LENS_BEAM,          /* CR-006 */
	FIX_FULL_OBJECT_TABLE,  /* CR-007 */
	FIX_FOUNTAIN_WISH,      /* CR-008 */
	FIX_MAP_SEAM,           /* CR-010 */
	/* the high findings */
	FIX_THIEF_STEAL,        /* CR-011 */
	FIX_SHRINE_EGGS,        /* CR-012 */
	FIX_ARCHER_AMMO,        /* CR-013 */
	FIX_WEIGHT_255,         /* CR-014 */
	FIX_PAGE_CAST,          /* CR-015 */
	FIX_PICKPOCKET_KARMA,   /* CR-016 */
	FIX_DISMISS_ACTIVE,     /* CR-017 */
	FIX_SEANCE_LOOK,        /* CR-018 */
	FIX_CACHE_REBUILD,      /* CR-019 */
	FIX_DROP_STACK,         /* CR-022 */
	/* smaller findings that Nuvie fixes too (docs/NUVIE_DEVIATIONS.md, section 8) */
	FIX_FISHING_WATER,      /* CR-057 */
	FIX_EXPLOSION_AREA,     /* FINDINGS.md, AfterExplosion */
	FIX_EGG_MODES,          /* CR-047 */
	FIX_SUBMISSION_AMULET,  /* FINDINGS.md, EGG_hatches */
	FIX_COUNT,
	/* the enhancements: changes to what the original does by design (--enhance, enhance= in
	 * u6port.cfg), off by default like the fixes, recorded and replayed the same way */
	ENH_MOONSTONE_GUARD = FIX_COUNT,   /* ask before burying a moonstone */
	ENH_GROUPED_FINDS,      /* a search lists identical items once: "throwing axes (8x)" */
	ENH_CHOOSE_GET,         /* Get: the arrow keys choose among a tile's objects */
	ENH_LOOK_TILE,          /* Look: every object on the tile, repeats grouped */
	/* a recording names the flags it was played with, so new behaviour gets a new name: changing
	 * what an old one does would break the recordings made with it */
	ENH_GET_LIST,           /* choose-get with whole names, immovable objects left out */
	ENH_CLICK_KEYS,         /* a key clicked in the inventory is used, not readied */
	ENH_BUMP_DOORS,         /* walking into a door opens it, with the party's key if locked */
	ENH_GET_TO_BAG,         /* Get puts the item in the container shown in the inventory */
	ENH_CLICK_USE,          /* click-keys for every item with a use that can't be readied */
	FLAG_COUNT              /* 32, all that enhance_on holds (RT_FLAG_MAX) */
};

#endif
