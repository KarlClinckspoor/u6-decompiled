/* U.EXE and END.EXE as KEYFEED.COM runs them in DOS (tools/keyfeed.py, mode dos; tools/rp.py
 * start-screens compares the two): the same keys at the same calls of kbhit, the timer's ticks at
 * the same calls too, the same date and time, and the screen dumped at each. Only the tests' options
 * reach any of this: without them kbhit, getch and the timer are osilib/'s, and time() and
 * gettime() the host's. Martian Dreams' port/martian/mrun.c is the model. */
#include "utest.h"
#include "dosmem.h"
#include "plat.h"
#include "../gfx/vgadac.h"

#include "dos.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

void uosi_present(void);
void uosi_tick(void);           /* osilib/timer.c: the handler, once */

/* --feed-dos SCRIPT: "GAP:BYTE ..." (decimal, hex), keyfeed.parse_keys(..., 'dos')'s entries. kbhit
 * says "a key" once it has been asked GAP times since the last key was read, getch gives the byte
 * at once; a key without ASCII is two entries, 0 then the scan code. An entry of 100h is no key:
 * that kbhit dumps the screen and says "no" too. When the script is used up, kbhit says no for
 * ever, as KEYFEED does: a script ends with what ends the program. */
static struct { uint16_t gap, b; } *feed;
static int feed_n, feed_i, feed_cnt, feeding;

void ut_set_feed(const char *script)
{
	const char *p = script;
	int cap = 0;

	feeding = 1;
	while (p && *p) {
		char *e;
		unsigned long g, b;
		while (*p == ' ')
			p++;
		if (!*p)
			break;
		g = strtoul(p, &e, 10);
		if (*e != ':')
			break;
		b = strtoul(e + 1, &e, 16);
		if (feed_n == cap) {
			void *more = realloc(feed, (size_t)(cap = cap ? cap * 2 : 64) * sizeof *feed);
			if (!more)
				exit(1);
			feed = more;
		}
		feed[feed_n].gap = (uint16_t)g;
		feed[feed_n++].b = (uint16_t)b;
		p = e;
	}
}

int ut_feeding(void) { return feeding; }

/* --dump-screens FILE: at each key read from the script, before it is given, and at each entry that
 * is no key: the screen (A000:0000, 64000 bytes) and the DAC (768 bytes, 6 bits each) */
static const char *dump_path;

void ut_set_dump(const char *path)
{
	FILE *f = fopen(path, "wb");
	if (f)
		fclose(f);
	dump_path = path;
}

static void dump_screen(void)
{
	FILE *f;
	if (!dump_path || !(f = fopen(dump_path, "ab")))
		return;
	fwrite(dos_mk_fp(0xA000, 0), 1, 64000, f);
	fwrite(vga_palette, 1, 768, f);
	fclose(f);
}

/* --tick-polls N: the timer routine (the stars, the moongate's light) at every Nth kbhit since it
 * was installed, and at no other time */
static int tick_polls;

void ut_set_ticks(int polls) { tick_polls = polls; }
int ut_tick_polls(void) { return tick_polls; }

int ut_kbhit(void)
{
	if (tick_polls)
		uosi_tick();
	uosi_present();
	plat_pump();
	if (feed_i >= feed_n) {
		if (plat_quit_requested())
			exit(0);
		return 0;
	}
	if (feed_cnt < feed[feed_i].gap) {
		feed_cnt++;
		return 0;
	}
	if (feed[feed_i].b != 0x100)
		return -1;
	dump_screen();
	feed_i++;
	feed_cnt = 0;
	return 0;
}

int ut_getch(void)
{
	if (feed_i >= feed_n) {
		plat_log("--feed-dos: a key is read after the script's last");
		exit(3);
	}
	dump_screen();
	feed_cnt = 0;
	return (uint8_t)feed[feed_i++].b;
}

/* --date "YYYY-MM-DD HH:MM:SS": a clock that stands still, KEYFEED's */
static int fixed, f_y, f_mo, f_d, f_h, f_mi, f_s;

int ut_set_date(const char *text)
{
	fixed = sscanf(text, "%d-%d-%d %d:%d:%d", &f_y, &f_mo, &f_d, &f_h, &f_mi, &f_s) == 6;
	return fixed ? 0 : -1;
}

/* days from 1970-01-01 to y-m-d (the civil calendar) */
static int32_t days_from_civil(int y, int m, int d)
{
	int32_t era;
	unsigned yoe, doy, doe;

	y -= m <= 2;
	era = (y >= 0 ? y : y - 399) / 400;
	yoe = (unsigned)(y - era * 400);
	doy = (unsigned)(153 * (m + (m > 2 ? -3 : 9)) + 2) / 5 + (unsigned)d - 1;
	doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
	return era * 146097 + (int32_t)doe - 719468;
}

/* Turbo C's time(): the DOS clock taken for New York's (its default time zone), 5 hours behind
 * UTC, 4 in summer time: April's first Sunday to October's last, its rule from 1987 on */
int32_t ut_time(int32_t *t)
{
	int32_t v, day, from, to;

	if (!fixed)
		v = (int32_t)time(0);
	else {
		day = days_from_civil(f_y, f_mo, f_d);
		from = days_from_civil(f_y, 4, 1);
		from += (10 - from % 7) % 7;    /* 1970-01-01 was a Thursday: Sundays are 3 mod 7 */
		to = days_from_civil(f_y, 10, 31);
		to -= (to % 7 + 4) % 7;
		v = day * 86400 + f_h * 3600 + f_mi * 60 + f_s + (day >= from && day < to ? 4 : 5) * 3600;
	}
	if (t)
		*t = v;
	return v;
}

void ut_gettime(struct time *t)
{
	if (!fixed) {
		gettime(t);
		return;
	}
	t->ti_hour = (unsigned char)f_h;
	t->ti_min = (unsigned char)f_mi;
	t->ti_sec = (unsigned char)f_s;
	t->ti_hund = 0;
}

/* --u-segment N: where DOS loaded U.EXE (urun.c relocates its image there: the noise of the
 * monitor and of the gypsy's pattern is bytes of its code, the relocated words among them) */
static unsigned segment;

void ut_set_segment(unsigned seg) { segment = seg; }
unsigned ut_segment(void) { return segment; }
