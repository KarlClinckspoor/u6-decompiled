/* replaces nothing: when the player's own keys count (runtime/ui/keymap.h): while GameLoop asks for a
 * command. It alone sets AllowMouseMov, and only for that question, not while a command waits for its
 * target (MouseMode). Aiming with Tab is within it (FreeAimMode with a SelectMode), and has its own
 * keys; so have the "more" prompts (CookedInput 0).
 * The open spellbook is a menu of its own. */
#include "u6.h"

extern int16 CookedInput;        /* console.c */

int u6_command_wait(void)
{
	return AllowMouseMov && MouseMode == 0 && CookedInput && !(FreeAimMode && SelectMode) &&
		StatusDisplay != CMD_STAT_SPELLBOOK;
}
