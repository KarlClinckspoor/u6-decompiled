/* The AdLib music driver in C (adlib.c): the MUSDRV_* entries are declared in compat.h */
#ifndef PORT_ADLIB_H
#define PORT_ADLIB_H
#include <stdint.h>
void adlib_set_volume(int volume);	/* 0-100 */
void adlib_video_render(int16_t *out, int frames, int rate);	/* --video's music (video.c) */
void MUSDRV_9(void);
#endif
