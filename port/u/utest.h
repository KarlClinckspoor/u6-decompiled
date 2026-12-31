/* U.EXE and END.EXE run as KEYFEED.COM runs them in DOS (tests: tools/rp.py start-screens). */
#ifndef U_UTEST_H
#define U_UTEST_H

#include <stdint.h>

void ut_set_feed(const char *script);       /* --feed-dos */
void ut_set_dump(const char *path);         /* --dump-screens */
void ut_set_ticks(int polls);               /* --tick-polls */
int ut_set_date(const char *text);          /* --date; -1 when it is none */
void ut_set_segment(unsigned seg);          /* --u-segment */

int ut_feeding(void);                       /* the keys are the script's */
int ut_kbhit(void);                         /* kbhit then: -1 a key, 0 none */
int ut_getch(void);
int ut_tick_polls(void);                    /* 0: the timer is the clock's (osilib/timer.c) */
unsigned ut_segment(void);                  /* 0: U.EXE's image as in the file (urun.c) */

struct time;
int32_t ut_time(int32_t *t);                /* U's and END's time() and gettime() */
void ut_gettime(struct time *t);

#endif
