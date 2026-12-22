/* SOUND1-5.ASM: PC speaker sound.
 *
 * DOS: the speaker is driven by the PIT's channel 2 (port 42h: the divisor of 1193182 Hz)
 * gated by bits 0-1 of port 61h. OSI_sound(f) sets the divisor to 1234DEh / f and turns
 * the speaker on (if SoundFlag), OSI_nosound turns it off. The other routines time
 * themselves with the busy loop DELAY_CXAX calibrated by CpuSpeed (timer.c):
 *
 *   OSI_playNote(f, d)      OSI_sound(f) if SoundFlag, OSI_sDelay(1, d), OSI_nosound().
 *                           d units of CpuSpeed iterations: 0.99 ms each.
 *   OSI_playNoise(s, n, m)  speaker on; repeat: a new pseudo-random frequency in
 *                           [100, m] (own 16-bit generator, seed 7664h), wait s units of
 *                           CpuSpeed/16 iterations (62 us, and 8 a step), until s*steps >= n (signed).
 *   OSI_playWavedNote(inc, tempo, count, threshold, sweep)
 *                           a 1-bit phase accumulator: the divisor is set to 3Ch (19.9 kHz,
 *                           a carrier above hearing) and for count steps: acc += inc,
 *                           speaker on if acc > threshold (unsigned) else off,
 *                           threshold += sweep, wait tempo * (CpuSpeed/24) iterations
 *                           (41 us, and 4 a step). The audible sound is the on/off
 *                           pattern: a pulse wave of frequency inc/65536 * the step rate
 *                           whose duty cycle sweeps. With SoundFlag off it only waits.
 *
 * Port: each change of the divisor or the gate goes to plat_speaker_pit with its time, and
 * the runtime's speaker.c renders them as the timer chip would, so that the noises, the pulse
 * waves and the shortest clicks sound as programmed. The waits are osi_spin_ns, in real time;
 * the changes' times are its clock's, exact to the ns although the host waits in ms. A waved
 * note gives its steps' times ahead, ~4 ms of them, then waits. Under replay the speaker
 * stays silent and nothing waits.
 *
 * The arithmetic is the original's: 16-bit divisions that overflow (a frequency below 19
 * Hz, a range of 0 in OSI_playNoise, CpuSpeed >= 6144 in OSI_playWavedNote) were a CPU
 * divide error, which ends the DOS program: dos_divide_error does the same.
 */
#include "osi.h"
#include "dosint.h"
#include "plat.h"
#include "spkwav.h"

static uint16_t pit_div;          /* channel 2 count; 0 = 65536 */
static int gate;                  /* port 61h bits 0-1 */
static uint32_t last_out = 0xFFFFFFFFu;  /* the gate << 16 | divisor given last */
static uint64_t last_at;          /* and its time */
static uint64_t lead_ns;          /* the sound's clock, ahead of osi_spin_clock */
static uint16_t noise_seed = 0x7664;   /* D_3098 */
static uint16_t noise_acc;             /* D_3092: OSI_playNoise's sum of steps, which DOS keeps */

void (*osi_sound_trace)(int what, uint16_t value);

#define LATE_NS 2000000u          /* a sound's start may be this late: speaker.c allows it */

/* the speaker's state, from ns after now on */
static void speaker_apply_at(uint64_t ns)
{
	int on = gate && !osi_replaying();
	uint32_t state = (uint32_t)on << 16 | (on ? pit_div : 0);
	uint64_t clock;

	if (osi_replaying())
		spkwav_pit(ns, pit_div, gate);	/* a test's: the replay's sound, to a file */
	if (state == last_out)
		return;
	clock = osi_spin_clock();
	if (on && !(last_out >> 16 & 1)) {
		/* A sound starts. The spin clock may be up to 20 ms behind (work between two
		 * sounds, which the waits then catch up with): the sound's time is now, or its
		 * first changes would be too late to be heard. Not while the last sound is still
		 * ahead of now: it goes on from there. */
		uint64_t now = (uint64_t)plat_ms() * 1000000u;
		if (last_at + LATE_NS < now)
			lead_ns = clock + LATE_NS < now ? now - clock : 0;
	}
	last_out = state;
	last_at = clock + lead_ns + ns;
	plat_speaker_pit(last_at, pit_div, on);
}

static void speaker_apply(void)
{
	speaker_apply_at(0);
}

static void set_gate(int on)
{
	gate = on;
	if (osi_sound_trace)
		osi_sound_trace(1, (uint16_t)on);
	speaker_apply();
}

static void set_divisor(uint16_t d)
{
	pit_div = d;
	if (osi_sound_trace)
		osi_sound_trace(0, d);
	if (gate)
		speaker_apply();
}

/* SOUND_FREQ: DX:AX = 1234DEh divided by freq */
static uint16_t freq_divisor(uint16_t freq, const char *where)
{
	uint32_t q;

	if (freq == 0)
		dos_divide_error(where);
	q = 0x1234DEu / freq;
	if (q > 0xFFFFu)
		dos_divide_error(where);
	return (uint16_t)q;
}

void OSI_nosound(void)
{
	set_gate(0);
}

void OSI_sound(int frequency)
{
	if (SoundFlag == 0)
		return;
	set_divisor(freq_divisor((uint16_t)frequency, "OSI_sound"));
	set_gate(1);
}

/* SOUND5.ASM (seg_33E3.c is its C form) */
void OSI_playNote(int frequency, int duration)
{
	if ((uint8_t)SoundFlag)
		OSI_sound(frequency);
	OSI_sDelay(1, duration);
	OSI_nosound();
}

void OSI_playNoise(int step, int length, int maxFrequency)
{
	noise_acc = 0;

	if ((uint8_t)SoundFlag)
		set_gate(1);
	do {
		uint16_t ax, cx, f;

		ax = (uint16_t)(noise_seed + 0x9248u);
		ax = (uint16_t)((ax >> 3) | (ax << 13));   /* ror ax,3 */
		ax ^= 0x9248u;
		ax = (uint16_t)(ax + 0x11u);
		noise_seed = ax;
		cx = (uint16_t)((uint16_t)maxFrequency - 100u + 1u);
		if (cx == 0)
			dos_divide_error("OSI_playNoise");
		f = (uint16_t)(ax % cx + 100u);
		set_divisor(freq_divisor(f, "OSI_playNoise"));
		noise_acc = (uint16_t)(noise_acc + (uint16_t)step);
		osi_spin_delay((uint16_t)step, (uint16_t)(CpuSpeed >> 4), osi_cost->noise);
	} while ((int16_t)noise_acc < (int16_t)length);
	set_gate(0);
}

#define WAVE_WINDOW_NS 4000000u   /* a waved note's steps are given ~4 ms at a time */
#define WAVE_STEP_MIN_NS 5000u    /* a step without delay (CpuSpeed < 100): the loop itself */

void OSI_playWavedNote(int increment, int tempo, int count, int threshold, int sweep)
{
	uint16_t d3090, bx = (uint16_t)threshold, dx = 0, cx = (uint16_t)count;
	uint16_t inc = (uint16_t)increment;
	uint64_t step_ns, step_loops;
	uint32_t window, n, edges;
	int on, prev;

	if ((int16_t)CpuSpeed >= 100) {
		uint16_t q = (uint16_t)(CpuSpeed / 24u);   /* div cl: AL = quotient */
		if (q > 0xFF)
			dos_divide_error("OSI_playWavedNote");
		d3090 = (uint16_t)(int16_t)(int8_t)(uint8_t)q;   /* cbw */
	} else {
		d3090 = 0;
	}
	set_divisor(0x3C);
	/* each step waits DELAY_CXAX(tempo, D_3090) when D_3090 != 0 */
	step_loops = d3090 ? osi_cxax_loops((uint16_t)tempo, d3090) : 0;
	step_ns = d3090 ? osi_delay_ns((uint16_t)tempo, d3090, osi_cost->wave) : WAVE_STEP_MIN_NS;
	if (step_ns == 0)
		step_ns = 1;
	window = (uint32_t)(WAVE_WINDOW_NS / step_ns);
	if (window == 0)
		window = 1;

	if ((uint8_t)SoundFlag == 0) {
		/* the same loop without sound: only the time passes (LOOP: 0 means 65536) */
		uint32_t steps = cx ? cx : 0x10000u;
		osi_loop_count += step_loops * steps;
		osi_spin_ns(step_ns * steps);
		return;
	}
	prev = gate;
	do {
		edges = 0;
		for (n = 0; n < window; n++) {
			dx = (uint16_t)(dx + inc);
			on = dx > bx;
			if (on && !prev)
				edges++;
			prev = on;
			bx = (uint16_t)(bx + (uint16_t)sweep);
			gate = on;
			speaker_apply_at(step_ns * n);
			if (osi_sound_trace)
				osi_sound_trace(3, (uint16_t)on);
			if (--cx == 0)
				break;
		}
		if (osi_sound_trace)
			osi_sound_trace(2, (uint16_t)(edges > 0xFFFF ? 0xFFFF : edges));
		n = n < window ? n + 1 : window;   /* steps done */
		osi_loop_count += step_loops * n;
		osi_spin_ns(step_ns * n);
	} while (cx != 0);
	set_gate(0);
}

/* the statics above that stand for GAME.EXE's near data, for the replay dumps' DATA section
 * (port/tools/gen_dgroup.py writes the table) */
#include "../game/dgs_sound.inc"
