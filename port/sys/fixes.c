/* The fixes and the enhancements of Ultima VI (fixes.h, docs/port/FIXES.md): the table the
 * runtime's parsing reads (runtime/sys/rtfixes.c), in the order of fixes.h's bits. */
#include "fixes.h"

const RtFlag rt_flags[FLAG_COUNT] = {
	{"vortex-cube", "CR-001", "the vortex cube counts only moonstones (eight other items no longer end the game)"},
	{"inventory-scroll", "CR-002", "scrolling an open bag's inventory after readying an item no longer hangs the game"},
	{"cast-target", "CR-003", "casting at a map target uses up the spell's own reagent count, not a byte of memory"},
	{"keg-fuse", "CR-004", "a powder keg's fuse goes out with the keg (no longer blows up what takes its place)"},
	{"healer-body", "CR-005", "a healer raises a body the party member carries, and only a person's"},
	{"lens-beam", "CR-006", "the lens beams are drawn at the edge of the view, never outside it"},
	{"full-object-table", "CR-007", "objects that do not fit when an area loads stay in its file (no longer lost)"},
	{"fountain-wish", "CR-008", "a fountain grants only the five wishes it lists (an empty wish no longer matches)"},
	{"map-seam", "CR-010", "objects keep their order where the map wraps around (a ship at each edge)"},
	{"thief-steal", "CR-011", "thieves steal gold, as their mode says (their mode was cleared first, so they only talked)"},
	{"shrine-eggs", "CR-012", "a rune frees a shrine of all its gargoyle eggs, not only the first"},
	{"archer-ammo", "CR-013", "an NPC out of arrows or bolts fights with another weapon (it stood still)"},
	{"weight-255", "CR-014", "only an immovable type weighs \"too much\", not a stack that comes to 255 (51 torches)"},
	{"page-cast", "CR-015", "a spell cast at the map after paging the book needs its reagents (it was free)"},
	{"pickpocket-karma", "CR-016", "Pickpocket lowers karma to 0 at least (it wrapped to 251-255)"},
	{"dismiss-active", "CR-017", "dismissing a companion in combat keeps control with the right member"},
	{"seance-look", "CR-018", "\"look\" in a Seance describes the dead person (it ran another NPC's script)"},
	{"cache-rebuild", "CR-019", "objects just across a region boundary are seen at once (doors, chests, blocking)"},
	{"drop-stack", "CR-022", "dropping part of a stack takes from that stack (a lit torch went out)"},
	{"fishing-water", "CR-057", "fishing finds water on any side (only the north-west and south-east corners counted)"},
	/* "---": a fault of FINDINGS.md without a finding number; never "" (rtfixes.c's cr-NNN lookup reads cr + 3) */
	{"explosion-area", "---","an explosion reaches kegs and doors 2 rows south too, a 5x5 area (it was 5x4)"},
	{"egg-modes", "CR-047", "each kind of creature an egg hatches keeps its own behaviour (all took the first kind's)"},
	{"submission-amulet", "---","the Amulet of Submission calms gargoyles whoever in the party carries it (only the Avatar's counted)"},
	{"moonstone-guard", "", "asks before a moonstone is buried (its moongates lead there from then on)"},
	{"grouped-finds", "", "searching a body or a container lists identical items once: \"throwing axes (8x)\""},
	{"choose-get", "", "Get on a tile with several objects: the arrow keys choose which, Enter takes it"},
	{"look-tile", "", "Look on a tile with several objects also lists them all, repeats as (2x), (3x)"},
	{"get-list", "", "Get's choice shows whole names and offers a table only when nothing on it can be taken"},
	{"click-keys", "", "clicking a key in the inventory uses it and asks on what (it said \"Can't be readied!\")"},
	{"bump-doors", "", "walking into a closed door opens it; a locked one if anyone in the party has its key"},
	{"get-to-bag", "", "Get puts the item in the bag open in the inventory view, not beside it"},
	{"click-use", "", "clicking an item that can't be readied uses it, if it has a use: food is eaten, a key asks on what"},
};
const int rt_fix_count = FIX_COUNT, rt_flag_count = FLAG_COUNT;
