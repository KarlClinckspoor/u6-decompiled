/* Ultima VI's names for the shared runtime (runtime/include/rtgame.h). */
#include "rtgame.h"
#include "session.h"

#ifndef PORT_VERSION     /* CMakeLists.txt gives it, from RELEASE_NOTES.md; without it F11 has no row */
#define PORT_VERSION 0
#endif

const RtGame rt_game = {
	"u6",                                   /* name */
	"Ultima VI",                            /* title */
	"u6port",                               /* pref_dir */
	"u6port.cfg",                           /* cfg_file */
	"Ultima VI port settings (F11 in the game)",    /* cfg_heading */
	"U6_DEBUG",                             /* env_debug */
	"Ultima VI port: settings",             /* settings_title */
	"Your copy of Ultima VI. Change it with --data PATH (next start).",    /* folder_help */
	"Starts with the title, the main menu and the introduction, as ULTIMA6.EXE does; off goes "
		"straight to the game when there is a character. Next start.",  /* start_menu_help */
	"docs/port/FIXES.md",                   /* fixes_doc */
	/* the screen has three lines of 38 characters for each help */
	"Logs your path, for a map, and keeps every recording. Needs Record sessions. Next start.",     /* journey_help */
	"Inputs go to recordings/. Keeps the newest ten, or all with Hero's journey on. Next start.",   /* recording_help */
	session_open_map,                       /* open_map */
	"The game's waits: 100% is DOS's pace, 800% eight times it. The music, the sounds and replays keep theirs.",     /* game_speed_help */
	"Waiting for a key, water, fire and people move at DOS's pace; only what happens in between is faster.",  /* idle_pace_help */
	"A key or a click is answered at once, not at the next tick (up to 55 ms at 100%).",   /* wake_key_help */
	.version = PORT_VERSION,
	.save_size = 0x1C73,                    /* OBJLIST as GAME_Save writes it, at least */
	.save_mark = 0x1C72,                    /* and the byte that says there is a character */
};
