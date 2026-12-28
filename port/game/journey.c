/* The Hero's journey: a log of where the party was on every turn, with the events along the way
 * (docs/port/PORT.md, "The Hero's journey"). The game calls u6_journey through SRC/hookgame.h's
 * HOOK_JOURNEY, which is nothing in the DOS builds; the session (port/sys/session.c) says where
 * the log goes. Compiled with the game's sources, for the game's own variables.
 *
 * It only reads. Nothing here may change the game, or a replay would leave its recording:
 *   - no random draw (u6_rand_seed reads the generator's state, it draws nothing);
 *   - none of the game's searches: FindLoc, NextLoc, FindInv and NextInv keep their place in
 *     globals that the caller may be using;
 *   - no value read through replay.c's hooks (KEY, RECORDED).
 *
 * The log is JSON, one array a line, after a header that names the fields. Each entry ends with
 * the random generator's state, which every fight, wandering and idle animation moves: two runs
 * with the same entries played the same game. So a replay of a recording that has a log is
 * checked against it, entry by entry, and says where it first differs. */
#include <stdio.h>
#include <string.h>
#pragma pack(1)     /* compat.h's packing, which an Apple header may have reset */
#include "u6.h"

uint32_t u6_rand_seed(void);
void plat_log(const char *fmt, ...);

static const char *const names[] = {	/* hookgame.h's JRN_ values */
	"start", "turn", "save", "restore", "teleport", "level", "moongate", "redgate", "orb",
	"death", "resurrect", "ending", "new"
};
/* a "start" of a game never played: the game itself keeps no mark of one, but its clock still
 * reads as character creation left it (the first turns move it on, and it never comes back) */
#define JRN_NEW (JRN_ENDING + 1)
static int is_new_game(void)
{
	return Date_Y == 161 && Date_M == 7 && Date_D == 4 && Time_H == 8 && Time_M == 0;
}

static FILE *out, *against;
static char header[200];
static int begun, differs, ended;       /* ended: the replay is past the recording's log */
static unsigned long turn, entries;     /* entries: those checked against it */

/* WRITE: the log to make, or 0. AGAINST: the log of the recording being replayed, or 0.
 * BUILD: this program's identity, for the header. -1 if WRITE cannot be made */
int u6_journey_open(const char *write, const char *compare, const char *build)
{
	snprintf(header, sizeof header, "{\"journey\":1,\"game\":\"u6\",\"build\":\"%s\",\"fields\":"
		"[\"turn\",\"event\",\"x\",\"y\",\"z\",\"time\",\"type\",\"party\",\"rng\"]}\n", build);
	begun = differs = ended = 0;
	turn = entries = 0;
	against = compare ? fopen(compare, "rb") : 0;
	if (write) {
		FILE *f = fopen(write, "rb");
		if (f) {	/* never over another log: it may be the recording's only one */
			fclose(f);
			plat_log("journey: %s exists already; not overwritten", write);
			return -1;
		}
		out = fopen(write, "wb");
		if (!out) {
			plat_log("journey: cannot write %s", write);
			return -1;
		}
	}
	return 0;
}

/* a line written at once, so that a crash loses nothing */
static void put_line(const char *s)
{
	if (out) {
		fputs(s, out);
		fflush(out);
	}
}

static void begin(void)
{
	char line[256];
	begun = 1;
	put_line(header);
	if (against && (!fgets(line, sizeof line, against) || strncmp(line, "{\"journey\":1,", 13))) {
		plat_log("journey: the recording's log is not one this build reads; the replay is not checked");
		fclose(against);
		against = 0;
	} else if (against && strcmp(line, header))
		plat_log("journey: the recording was made by another build of the port");
}

/* the object the party is where: the vehicle; in combat, where the control passes from member to
 * member, the Avatar's place in the party; otherwise the member the player leads with */
static int leader(void)
{
	int a = Active;
	if (a < 0 || a > PartySize)
		a = 0;
	if (InCombat && SoloMember < 0 && a != PartySize)
		a = 0;
	return Party[a];
}

void u6_journey(int event)
{
	char s[160], rec[256], old[160];
	int o, x, y, z;
	if (!out && !against)
		return;
	if (event == JRN_START && is_new_game())
		event = JRN_NEW;
	if (!begun)
		begin();
	if (event == JRN_TURN)
		turn++;
	o = leader();
	x = GetX(o);
	y = GetY(o);
	z = GetZ(o);
	if (event == JRN_DEATH) {	/* the dead Avatar's object need not be on the map: the view's centre */
		x = MapX;
		y = MapY;
		z = MapZ;
	}
#define ENTRY(to, name) snprintf(to, sizeof to, "[%lu,\"%s\",%d,%d,%d,\"%04u-%02u-%02u %02u:%02u\",%d,%d,%lu]\n", turn, name, \
		x, y, z, (unsigned)Date_Y, (unsigned)Date_M, (unsigned)Date_D, \
		(unsigned)Time_H, (unsigned)Time_M, (int)GetType(o), (int)PartySize, (unsigned long)u6_rand_seed())
	ENTRY(s, names[event]);
	ENTRY(old, names[event == JRN_NEW ? JRN_START : event]);	/* the logs before 2026-12-28 had no "new" */
	put_line(s);
	if (against && !differs && !ended) {
		/* the log may end within a turn, where the window was closed or the port crashed; the
		 * replay plays that turn out, up to the first key the recording does not have */
		if (!fgets(rec, sizeof rec, against))
			ended = 1;
		else if (strcmp(rec, s) && strcmp(rec, old)) {
			differs = 1;
			plat_log("journey: THE REPLAY DIFFERS from its recording at turn %lu\n  recorded %s  replayed %s",
				turn, rec, s);
		} else
			entries++;
	}
}

/* the end of the log. CHECK: the replay came to its end by itself, so the recording's log must
 * end here too. Returns 1 if the replay differed */
int u6_journey_close(int check)
{
	char rec[256];
	int r;
	if (against && check && !differs) {
		if (!begun || (!ended && fgets(rec, sizeof rec, against))) {
			differs = 1;
			plat_log("journey: THE REPLAY STOPPED EARLY, after %lu entries of its recording's log", entries);
		} else
			plat_log("journey: the replay matches its recording, %lu entries", entries);
	}
	if (against)
		fclose(against);
	if (out)
		fclose(out);
	against = out = 0;
	r = differs;
	differs = 0;
	return r;
}
