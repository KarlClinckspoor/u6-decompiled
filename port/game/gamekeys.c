/* replaces nothing: when the player's own keys count (runtime/ui/keymap.h): while GameLoop asks for a
 * command. It alone sets AllowMouseMov, and only for that question, not while a command waits for its
 * target (MouseMode). Aiming with Tab is within it (FreeAimMode with a SelectMode), and has its own
 * keys; so have the "more" prompts (CookedInput 0).
 * The open spellbook is a menu of its own. */
#include "u6.h"

extern int16 CookedInput;        /* console.c, and the next */
extern int16 InputToUpper;

int u6_command_wait(void)
{
	return AllowMouseMov && MouseMode == 0 && CookedInput && !(FreeAimMode && SelectMode) &&
		StatusDisplay != CMD_STAT_SPELLBOOK;
}

/* where CON_ReadCommand takes the pending command's letter for <ENTER>: the target question of a
 * command (MouseMode) that the keyboard aims (SelectMode). InputToUpper is 0 while CON_gets reads. */
int u6_command_aimed(int key)
{
	(void)key;
	if (!MouseMode || !SelectMode || !CookedInput || !InputToUpper || IsInConversation ||
		StatusDisplay == CMD_STAT_SPELLBOOK)
		return 0;
	switch (PendingCommand) {
	case CMD_ATTACK: return 'A';
	case CMD_CAST: return SelectMode == 1 ? 'C' : 0;   /* 3: the syllables are typed */
	case CMD_TALK: return 'T';
	case CMD_LOOK: return 'L';
	case CMD_GET: return 'G';
	case CMD_DROP: return 'D';
	case CMD_MOVE: return 'M';
	case CMD_USE: return 'U';
	}
	return 0;
}
