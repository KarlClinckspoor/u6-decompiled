/* Ultima VI's names for the shared runtime (runtime/include/rtgame.h). */
#include "rtgame.h"
#include "session.h"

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
};
