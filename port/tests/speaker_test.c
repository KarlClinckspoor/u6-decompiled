/* The speaker's sound as samples: port/sys/sound.c and timer.c with the runtime's speaker.c,
 * on a simulated clock, with an audio callback of 2048 frames as the SDL2 backend's.
 * osilib_diff.py proves the speaker's programming equal to the original's; this proves that
 * what is programmed is heard: whole, for as long as it lasts, whenever the callback comes.
 * Built and run by run_osilib_tests.sh (osi_stubs.c's clock and speaker are renamed there). */
#include "plat.h"
#include "speaker.h"
#include "../sys/osi.h"

#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define RATE 44100
#define FRAMES 2048
#define AMP 3000
#define MAX_SAMPLES (RATE * 20)

static uint32_t now_ms;
static int16_t pcm[MAX_SAMPLES + FRAMES];
static int16_t heard[MAX_SAMPLES + FRAMES];
static int npcm;
static double next_cb;		/* ms */
static unsigned jitter;		/* the callback comes up to this many ms late */
static int failures;

static void advance(uint32_t ms)
{
	while (ms--) {
		now_ms++;
		while (now_ms >= next_cb + (jitter ? (unsigned)rand() % jitter : 0) && npcm < MAX_SAMPLES) {
			/* on time: exactly; uneven: when it comes, in whole ms, as SDL's clock */
			speaker_render(pcm + npcm, FRAMES, RATE,
			               jitter ? (uint64_t)now_ms * 1000000u : (uint64_t)(next_cb * 1e6), AMP);
			npcm += FRAMES;
			next_cb += FRAMES * 1000.0 / RATE;
		}
	}
}

uint32_t plat_ms(void) { return now_ms; }
void plat_sleep_ms(uint32_t ms) { advance(ms ? ms : 1); }
void plat_pump(void) { advance(1); }

static struct {uint64_t ns; uint16_t divisor; int gate;} events[16384];
static int nevents;

void plat_speaker_pit(uint64_t ns, uint16_t divisor, int gate)
{
	if (nevents < 16384) {
		events[nevents].ns = ns;
		events[nevents].divisor = divisor;
		events[nevents++].gate = gate;
	}
	speaker_event(ns, divisor, gate);
}

/* ---- the effects (SRC/music.c's) ---- */

static void sweep(int from, int to, int step, int duration)
{
	int f = from, t;
	for (t = 0; t < duration; f += (to - from) * step / duration, t += step) {
		OSI_sound(f);
		OSI_sDelay(1, step);
	}
	OSI_nosound();
}

static void bump(void) { OSI_playNote(311, 10); }
static void tick(void) { OSI_playNote(3000, 3); }
static void success(void) { OSI_playNote(2000, 10); }
static void fountain(void) { OSI_playNoise(10, 30, 25000); }
static void wheel(void) { OSI_playNoise(20, 60, 10000); }
static void hit(void) { OSI_playNoise(1, 800, 10000); }
static void struggle(void) { OSI_playNoise(1, 7000, 600); }
static void swing(void) { sweep(400, 750, 5, 150); }
static void fail(void) { sweep(800, 2000, 1, 50); }
static void chime(void) { OSI_playWavedNote(0xC2C, 1, 2000, 20000, -10); }
static void missile(void)
{
	int i;
	for (i = 0; i < 40; i++) {
		if (i % 4 == 0)
			OSI_sound(1700 + i);
		else
			OSI_nosound();
		OSI_sDelay(8, 1);
	}
	OSI_nosound();
}
static void quake(void)
{
	int i;
	for (i = 0; i < 40; i++) {
		OSI_sound(19 + i * 37 % 180);
		OSI_sDelay(8, 1);
	}
	OSI_nosound();
}

static const struct {
	const char *name;
	void (*play)(void);
	double ms;		/* from the first to the last change of the level, about */
	int min_edges;		/* rises of the level it must have */
} effects[] = {
	{"bump", bump, 9.9, 3},
	{"clock tick", tick, 3.0, 8},
	{"spell success", success, 9.9, 18},
	{"fountain", fountain, 1.9, 1},
	{"water wheel", wheel, 3.7, 1},
	{"missile", missile, 9.4, 9},
	{"earthquake", quake, 10.1, 1},
	{"hit", hit, 56.0, 50},
	{"struggle", struggle, 490, 85},
	{"melee swing", swing, 148.6, 68},
	{"spell failed", fail, 49.7, 60},
	{"chime", chime, 90.7, 90},
};

static void begin(double phase)
{
	advance(200);		/* silence: the last sound is over */
	next_cb = now_ms + phase;
	if (!jitter)
		speaker_reset();	/* the first callback sets the samples' times */
	npcm = 0;
	nevents = 0;
}

/* The same changes rendered in one piece, all of them known: what the callbacks must give.
 * (A noise differs each time, and a short one can be a single click: its lowest pitch's half
 * period, 5 ms, is longer than the fountain's 1.9.) */
static void render_reference(void)
{
	int i;
	speaker_reset();
	for (i = 0; i < nevents; i++)
		speaker_event(events[i].ns, events[i].divisor, events[i].gate);
	memcpy(heard, pcm, (size_t)npcm * sizeof pcm[0]);
	/* up to the last callback's time: on the same samples */
	speaker_render(pcm, npcm, RATE, (uint64_t)((next_cb - FRAMES * 1000.0 / RATE) * 1e6), AMP);
	speaker_reset();
}

/* the largest difference between what the callbacks gave and the reference */
static int worst_sample(void)
{
	int i, worst = 0;
	for (i = 0; i < npcm; i++)
		if (abs(heard[i] - pcm[i]) > worst)
			worst = abs(heard[i] - pcm[i]);
	return worst;
}

/* the sound's extent in ms and its rises, from the steps between samples */
static double measure(int *edges)
{
	int i, first = -1, last = -1, up = 0;
	*edges = 0;
	for (i = 1; i < npcm; i++) {
		int d = pcm[i] - pcm[i - 1];
		if (abs(d) > AMP / 8) {
			if (first < 0)
				first = i;
			last = i;
		}
		if (d > AMP / 8 && !up) {
			up = 1;
			++*edges;
		} else if (d < -AMP / 8) {
			up = 0;
		}
	}
	return first < 0 ? 0 : (last - first) * 1000.0 / RATE;
}

static void check(const char *name, int ok, const char *what, double got)
{
	if (!ok) {
		failures++;
		printf("FAIL speaker: %s: %s (%.2f)\n", name, what, got);
	}
}

int main(void)
{
	unsigned i, phase, pass;
	int e;

	CpuSpeed = 1000;
	advance(1000);
	for (pass = 0; pass < 3; pass++) {	/* callbacks on time; uneven; the game's clock behind */
		jitter = pass == 1 ? 12 : 0;
		for (i = 0; i < sizeof effects / sizeof effects[0]; i++) {
			double lo = 1e9, hi = 0;
			int emin = 1 << 30, emax = 0;
			for (phase = 0; phase < 47; phase++) {
				double ms, ref;
				int eref;
				begin(phase);
				if (pass == 2) {	/* a wait, then 15 ms of work before the sound */
					OSI_sDelay(1, 1);
					advance(15);
				}
				effects[i].play();
				advance(200);
				ms = measure(&e);
				if (ms < lo) lo = ms;
				if (ms > hi) hi = ms;
				if (e < emin) emin = e;
				if (e > emax) emax = e;
				render_reference();
				ref = measure(&eref);
				if (jitter) {	/* stretched where a callback came early */
					check(effects[i].name, fabs(ms - ref) < 14,
					      "length differs from the reference's, ms", ms - ref);
					check(effects[i].name, eref - e <= 14 + eref / 4,
					      "rises lost against the reference's", e - eref);
					/* what stretches it is a tone held, of a noise up to 25 kHz */
					check(effects[i].name, e - eref <= 14 + eref / 4 + 25 * fmax(ms - ref, 0),
					      "more rises than the reference's and its stretch give", e - eref);
				} else {
					check(effects[i].name, worst_sample() <= AMP / 50,
					      "samples differ from the reference's", worst_sample());
				}
			}
			if (pass == 0)
				printf("  %-14s %6.1f-%.1f ms (programmed %.1f), %d-%d rises\n",
				       effects[i].name, lo, hi, effects[i].ms, emin, emax);
			check(effects[i].name, emin >= effects[i].min_edges, "too few changes heard", emin);
			if (pass == 0 && effects[i].ms > 40)
				check(effects[i].name, lo > effects[i].ms * 0.95 - 5, "too short", lo);
			/* an uneven callback may stretch it */
			check(effects[i].name, hi < effects[i].ms * 1.05 + 1 + (jitter ? 14 : 0), "too long", hi);
		}
	}

	/* pitch and level: a second of 1000 Hz */
	jitter = 0;
	begin(0);
	OSI_playNote(1000, 759);
	advance(200);
	{
		double ms = measure(&e);
		int lo = 0, hi = 0, k;
		for (k = 0; k < npcm; k++) {
			if (pcm[k] < lo) lo = pcm[k];
			if (pcm[k] > hi) hi = pcm[k];
		}
		check("1000 Hz", fabs(e / ms - 1.0) < 0.01, "pitch in kHz", e / ms);
		check("1000 Hz", hi <= 2 * AMP && lo >= -2 * AMP && hi > AMP / 2, "peak", hi);
	}

	/* two sounds in a row keep their order and total length */
	begin(20);
	tick();
	OSI_sDelay(1, 10);
	tick();
	advance(200);
	{
		double ms = measure(&e);
		check("two ticks", ms > 14.8 && ms < 17, "extent in ms", ms);
	}

	/* a full queue ends in the right state */
	speaker_reset();
	for (i = 0; i < 40000; i++)
		speaker_event((uint64_t)now_ms * 1000000u + i, 1193, i & 1 ? 0 : 1);
	begin(0);
	npcm = 0;
	advance(300);
	npcm = 0;
	advance(300);
	measure(&e);
	check("full queue", e == 0, "still sounding", e);

	/* sound off: nothing */
	SoundFlag = 0;
	begin(0);
	OSI_playNote(1000, 50);
	advance(200);
	measure(&e);
	check("sound off", e == 0, "sounding", e);

	printf("%s speaker: rendered effects\n", failures ? "FAIL" : "ok  ");
	return failures != 0;
}
