/* --speaker-wav FILE (tests): a replay's PC speaker as a WAV file, to compare with DOS's
 * (tools/soundcmp.py). A replay waits for nothing and plays nothing; this keeps a clock of its
 * own, on which the busy loops last as long as they do live and OSI_delay waits for the next
 * tick, and renders the speaker's changes on it. The game's own work takes no time here. It
 * reads nothing and changes nothing of the game's. */
#include "spkwav.h"
#include "speaker.h"
#include "osi.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define RATE 44100
#define FRAMES 441		/* 10 ms */
#define FRAMES_NS 10000000u
#define AMP 6000

static FILE *f;
static uint64_t now_ns;		/* the clock */
static uint64_t done_ns;	/* rendered up to here (less speaker.c's margin) */
static uint32_t tick_base;	/* the tick of the last OSI_delay's return */
static uint32_t frames;

static uint32_t tick_of(uint64_t ns)
{
	return (uint32_t)(ns / 1000u * 1193182u / 65536u / 1000000u);
}

static uint64_t tick_start(uint32_t t)
{
	uint64_t ns = ((uint64_t)t * 65536u * 1000000u / 1193182u) * 1000u;
	while (tick_of(ns) < t)
		ns += 1000;
	return ns;
}

static void put32(uint8_t *p, uint32_t v)
{
	p[0] = (uint8_t)v;
	p[1] = (uint8_t)(v >> 8);
	p[2] = (uint8_t)(v >> 16);
	p[3] = (uint8_t)(v >> 24);
}

static void header(void)
{
	uint8_t h[44] = "RIFF....WAVEfmt \20\0\0\0\1\0\1\0........\2\0\20\0data";
	put32(h + 4, 36 + frames * 2);
	put32(h + 24, RATE);
	put32(h + 28, RATE * 2);
	put32(h + 40, frames * 2);
	fseek(f, 0, SEEK_SET);
	fwrite(h, 1, sizeof h, f);
}

int spkwav_open(const char *path)
{
	f = fopen(path, "wb");
	if (!f) {
		perror(path);
		return -1;
	}
	header();
	speaker_reset();
	return 0;
}

void spkwav_pit(uint64_t ns, uint16_t divisor, int gate)
{
	if (f)
		speaker_event(now_ns + ns, divisor, gate);
}

static void render(void)
{
	while (done_ns + FRAMES_NS <= now_ns) {
		int16_t out[FRAMES];
		uint8_t b[FRAMES * 2];
		int i;
		done_ns += FRAMES_NS;
		speaker_render(out, FRAMES, RATE, done_ns, AMP);
		for (i = 0; i < FRAMES; i++) {
			b[i * 2] = (uint8_t)out[i];
			b[i * 2 + 1] = (uint8_t)((uint16_t)out[i] >> 8);
		}
		fwrite(b, 1, sizeof b, f);
		frames += FRAMES;
	}
}

void spkwav_spin(uint64_t ns)
{
	if (f) {
		now_ns += ns;
		render();
	}
}

void spkwav_delay(uint16_t ticks)
{
	uint64_t due;
	if (!f)
		return;
	due = tick_start(tick_base + ticks);
	if (due > now_ns)
		spkwav_spin(due - now_ns);
	tick_base = tick_of(now_ns);
}

void spkwav_close(void)
{
	if (f) {
		spkwav_spin(200000000u);
		header();
		fclose(f);
		f = 0;
	}
}
