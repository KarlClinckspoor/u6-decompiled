/* --video FILE (tests, bug reports): the session as a video with its music, through ffmpeg
 * (U6_FFMPEG, or ffmpeg on PATH).
 *
 * Pictures: one frame per tick of the game's clock (18.2 a second, the PIT's rate), taken when the
 * port pumps: under a replay that clock is virtual, so the video plays at the game's own pace
 * however fast the replay runs. The frames are the game's screen (plat_video_frame, without the
 * overlay).
 *
 * Music: the driver's 60 Hz steps run from the samples generated (adlib.c), so it is enough to
 * generate, before each frame, the sound up to that frame's time: a song the game starts after a
 * frame is heard from that frame on. It goes to FILE.audio.pcm, the pictures to FILE.video.mp4,
 * and at the end ffmpeg joins them in FILE. No audio device is open meanwhile (portmain.c), as it
 * would take the music's steps for itself. The PC speaker's effects are not in the video: they
 * are busy loops, which take no time on this clock (--speaker-wav has them, on one of its own).
 *
 * It only reads the screen and the music driver, on which nothing of the game's depends: the
 * game's state and the recording are the same with or without it. */
#include "video.h"
#include "adlib.h"
#include "osi.h"
#include "plat.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define AUDIO_RATE 44100u
#define PIT_HZ 1193182u

static FILE *pipe_, *audio_;
static char out_path[1024], video_tmp[1100], audio_tmp[1100];
static uint32_t last_tick;
static int started;
static uint64_t frames_done, samples_done;

#ifdef _WIN32
#define popen _popen
#define pclose _pclose
#define PIPE_MODE "wb"
/* _popen and system run cmd /c, which drops the first and the last quote of a line that starts
 * with one: the whole line in one more pair */
#define LINE_QUOTE "\""
#else
#define PIPE_MODE "w"
#define LINE_QUOTE ""
#endif

static const char *ffmpeg(void)
{
	const char *ff = getenv("U6_FFMPEG");
	return ff && *ff ? ff : "ffmpeg";
}

int video_open(const char *path)
{
	char cmd[3000];
	if (strlen(path) >= sizeof out_path) {
		fprintf(stderr, "u6: --video: the file's name is too long\n");
		return -1;
	}
	snprintf(out_path, sizeof out_path, "%s", path);
	snprintf(video_tmp, sizeof video_tmp, "%s.video.mp4", path);
	snprintf(audio_tmp, sizeof audio_tmp, "%s.audio.pcm", path);
	audio_ = fopen(audio_tmp, "wb");
	if (!audio_) {
		perror(audio_tmp);
		return -1;
	}
	/* 1193182 / 65536 ticks a second; doubled in size, nearest neighbour, for players */
	snprintf(cmd, sizeof cmd, LINE_QUOTE
		"\"%s\" -y -loglevel error -f rawvideo -pix_fmt rgb24 -s 320x200 -r 1193182/65536 -i - "
		"-vf scale=640:400:flags=neighbor -c:v libx264 -pix_fmt yuv420p -crf 18 \"%s\"" LINE_QUOTE,
		ffmpeg(), video_tmp);
	pipe_ = popen(cmd, PIPE_MODE);
	if (!pipe_) {
		fprintf(stderr, "u6: --video: cannot run ffmpeg (set U6_FFMPEG)\n");
		fclose(audio_);
		audio_ = 0;
		remove(audio_tmp);
		return -1;
	}
	return 0;
}

/* the music up to the start of frame n */
static void audio_to_frame(uint64_t n)
{
	int16_t s[2048];
	uint8_t b[2048 * 2];
	uint64_t end = n * 65536u * AUDIO_RATE / PIT_HZ;
	while (samples_done < end) {
		int i, k = (int)(end - samples_done > 2048 ? 2048 : end - samples_done);
		adlib_video_render(s, k, AUDIO_RATE);
		for (i = 0; i < k; i++) {
			b[i * 2] = (uint8_t)s[i];
			b[i * 2 + 1] = (uint8_t)((uint16_t)s[i] >> 8);
		}
		fwrite(b, 2, (size_t)k, audio_);
		samples_done += (uint64_t)k;
	}
}

static void write_frame(void)
{
	static uint8_t px[320 * 200], pal[768], rgb[320 * 200 * 3];
	int i;
	audio_to_frame(frames_done++);
	if (plat_video_frame(px, pal) != 0)	/* the game's screen, without the port's overlay */
		memset(px, 0, sizeof px), memset(pal, 0, sizeof pal);
	for (i = 0; i < 320 * 200; i++) {
		const uint8_t *c = pal + px[i] * 3;
		rgb[i * 3] = (uint8_t)(c[0] << 2 | c[0] >> 4);
		rgb[i * 3 + 1] = (uint8_t)(c[1] << 2 | c[1] >> 4);
		rgb[i * 3 + 2] = (uint8_t)(c[2] << 2 | c[2] >> 4);
	}
	fwrite(rgb, 1, sizeof rgb, pipe_);
}

static void frames_to(uint32_t now)
{
	uint32_t n;
	if (!started) {
		started = 1;
		last_tick = now;
		write_frame();
		return;
	}
	/* a frame for each tick since the last one (the screen as it is now: between pumps the
	 * game drew nothing the player could see either); a jump of over a minute (a clock set
	 * forward) gives one */
	n = now - last_tick;
	if (n > 18 * 60)
		n = 1;
	while (n--)
		write_frame();
	last_tick = now;
}

/* live play (--record, --keys): at the pumps, which come at host-timed moments */
void video_pump(void)
{
	if (pipe_ && !osi_replaying())
		frames_to(osi_ticks());
}

/* a replay: the virtual clock advances only in osi_wait_tick, at the same point of the game's
 * code in every run, so the same recording gives the same frames at any --speed */
void video_tick(void)
{
	if (pipe_)
		frames_to(osi_ticks());
}

void video_close(void)
{
	char cmd[4000];
	int failed;
	if (!pipe_)
		return;
	audio_to_frame(frames_done);	/* the last frame's */
	failed = pclose(pipe_) != 0;
	failed |= fclose(audio_) != 0;
	pipe_ = audio_ = 0;
	snprintf(cmd, sizeof cmd, LINE_QUOTE
		"\"%s\" -y -loglevel error -i \"%s\" -f s16le -ar %u -ac 1 -i \"%s\" -c:v copy -c:a aac "
		"-b:a 128k \"%s\"" LINE_QUOTE,
		ffmpeg(), video_tmp, AUDIO_RATE, audio_tmp, out_path);
	if (!failed && system(cmd) == 0) {
		remove(video_tmp);
		remove(audio_tmp);
	} else {
		fprintf(stderr, "u6: --video: ffmpeg could not make %s (from %s and %s)\n", out_path, video_tmp, audio_tmp);
	}
}
