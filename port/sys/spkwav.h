/* --speaker-wav FILE (tests): a replay's PC speaker as a WAV file (spkwav.c) */
#ifndef PORT_SPKWAV_H
#define PORT_SPKWAV_H
#include <stdint.h>
int spkwav_open(const char *path);
void spkwav_pit(uint64_t ns, uint16_t divisor, int gate);  /* the speaker's state, ns from now (sound.c) */
void spkwav_spin(uint64_t ns);      /* a busy loop of that length (timer.c) */
void spkwav_delay(uint16_t ticks);  /* OSI_delay (timer.c) */
void spkwav_close(void);
#endif
