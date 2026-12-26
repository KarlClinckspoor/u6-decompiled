# What the sessions reach

Written by `python3 tools/coverage.py`: the port replaying every recording of `tests/replay/`,
with the fixes off. The sessions prove the port equal to DOS only in the code they run. A
function listed under "Never run" is unproved. `U.EXE` and `END.EXE` are not counted here.

| Part | Functions run | Lines run |
|---|---|---|
| GAME.EXE's sources (`SRC/`) | 398 of 502 (79%) | 8392 of 12990 (64%) |
| the port's own C (`port/`) | 204 of 315 (64%) | 1581 of 2868 (55%) |
| the shared runtime (`runtime/`) | 78 of 157 (49%) | 521 of 1514 (34%) |

## GAME.EXE's sources

| File | Functions run | Lines run |
|---|---|---|
| `SRC/combat.c` | 47 of 53 (88%) | 837 of 1247 (67%) |
| `SRC/console.c` | 36 of 43 (83%) | 801 of 1259 (63%) |
| `SRC/disk.c` | 4 of 7 (57%) | 48 of 116 (41%) |
| `SRC/egg.c` | 6 of 7 (85%) | 201 of 225 (89%) |
| `SRC/gameloop.c` | 16 of 19 (84%) | 592 of 828 (71%) |
| `SRC/gfx.c` | 18 of 20 (90%) | 438 of 538 (81%) |
| `SRC/main.c` | 12 of 14 (85%) | 262 of 388 (67%) |
| `SRC/map.c` | 12 of 14 (85%) | 282 of 322 (87%) |
| `SRC/music.c` | 8 of 10 (80%) | 151 of 237 (63%) |
| `SRC/npctrack.c` | 35 of 44 (79%) | 899 of 1368 (65%) |
| `SRC/objcmd.c` | 43 of 92 (46%) | 699 of 2123 (32%) |
| `SRC/object.c` | 60 of 63 (95%) | 1057 of 1188 (88%) |
| `SRC/rest.c` | 9 of 11 (81%) | 171 of 241 (70%) |
| `SRC/spell.c` | 55 of 60 (91%) | 1071 of 1477 (72%) |
| `SRC/status.c` | 16 of 24 (66%) | 238 of 418 (56%) |
| `SRC/talk.c` | 2 of 2 (100%) | 45 of 50 (90%) |
| `SRC/talkdr.c` | 15 of 15 (100%) | 439 of 794 (55%) |
| `SRC/visible.c` | 4 of 4 (100%) | 161 of 171 (94%) |

### Never run

- `SRC/combat.c`: `ComputeLevel`, `GetLevel`, `COMBAT_PickVulnerableItem`, `COMBAT_RaiseAlarm`, `COMBAT_AI_Flank`, `COMBAT_AI_Like`
- `SRC/console.c`: `CON_PutStrAt`, `mkMouseDir`, `MouseInPartyView`, `MouseInPortraitView`, `SPELL_SetSelected`, `SpellbookKeyNav`, `SpellbookPageChanged`
- `SRC/disk.c`: `DISK_NullCallback`, `DISK_Reconfirm`, `DISK_full`
- `SRC/egg.c`: `EGG_CombatRange`
- `SRC/gameloop.c`: `AddKarma`, `SetTileAnimation`, `DrawClockHands`
- `SRC/gfx.c`: `peer_tile`, `PeerMap`
- `SRC/main.c`: `FileErrorHandler`, `BuildConfigString`
- `SRC/map.c`: `FixRebuildCache`, `GateTravel`
- `SRC/music.c`: `MUS_ParseMidiNumber`, `MUS_SetupMidiChannels`
- `SRC/npctrack.c`: `FindAdjacentPlate`, `PTH_BuildPath`, `PTH_Visit`, `PTH_ReversePath`, `__DoOnPath`, `GuardArrest`, `StealGold`, `PTH_AddObjResist`, `__ComputeResistance`
- `SRC/objcmd.c`: `IsBreakableType`, `PrintBookText`, `EnhTileObjs`, `EnhCanTake`, `EnhOpenBag`, `EnhPrintGrouped`, `IsPushBlocked`, `GetOuterHolder`, `CmdMove`, `SpringTrap`, `EnhBumpDoor`, `FailsDexCheck`, `FailsIntCheck`, `UseKeyOrLockpick`, `UseGem`, `UseLightSource`, `UseSecretDoor`, `PlayInstrument`, `UseBell`, `UseStaff`, `UseFireWand`, `UseLightningWand`, `UseWell`, `UseCow`, `UseChurn`, `UseBeehive`, `UsePotion`, `FindObjOnBridgeAt`, `FindNPCAt`, `IsBridgeEndTile`, `AddPermanentObj`, `ToggleDrawbridge`, `UseCrank`, `UseLever`, `UseSwitch`, `UseGargishVocabulary`, `UseDrink`, `UseDiggingTool`, `MountHorse`, `UseHorse`, `DismountHorse`, `UseOrbOfTheMoons`, `UseCrystalBall`, `UseTelescope`, `UseSilverHorn`, `UsePassthrough`, `UseFood`, `UseRubberDucky`, `UseFan`
- `SRC/object.c`: `OBJ_IsLocLoaded`, `FixTakeFrom`, `TransferObj`
- `SRC/rest.c`: `HasNightEncounter`, `REST_RepairHull`
- `SRC/spell.c`: `IsMagical`, `SPELL_ResistStrVsStr`, `FixReagentsCarried`, `SPELL_DouseIgnite`, `SPELL_SelfInvisibility`
- `SRC/status.c`: `STAT_ShowPortrait`, `STAT_InvenScrollDown`, `STAT_InvenScrollUp`, `STAT_PickEquipSlot`, `STAT_FindEquipSlot`, `STAT_FindEquipSlotByType`, `STAT_Ready`, `STAT_Unready`

## The port's own C

| File | Functions run | Lines run |
|---|---|---|
| `port/game/journey.c` | 2 of 6 (33%) | 11 of 73 (15%) |
| `port/game/rpport.c` | 24 of 32 (75%) | 214 of 238 (89%) |
| `port/gfx/mcga.c` | 62 of 70 (88%) | 601 of 692 (86%) |
| `port/gfx/vgadac.c` | 4 of 4 (100%) | 11 of 11 (100%) |
| `port/sys/adlib.c` | 10 of 19 (52%) | 60 of 223 (26%) |
| `port/sys/dosint.c` | 15 of 24 (62%) | 90 of 225 (40%) |
| `port/sys/kbd.c` | 0 of 7 (0%) | 0 of 58 (0%) |
| `port/sys/lzw.c` | 8 of 8 (100%) | 83 of 88 (94%) |
| `port/sys/mouse.c` | 12 of 15 (80%) | 96 of 130 (73%) |
| `port/sys/osi.c` | 13 of 18 (72%) | 65 of 148 (43%) |
| `port/sys/portmain.c` | 7 of 14 (50%) | 105 of 291 (36%) |
| `port/sys/rand.c` | 7 of 9 (77%) | 37 of 45 (82%) |
| `port/sys/session.c` | 7 of 36 (19%) | 23 of 247 (9%) |
| `port/sys/sound.c` | 10 of 10 (100%) | 91 of 107 (85%) |
| `port/sys/spkwav.c` | 4 of 10 (40%) | 11 of 62 (17%) |
| `port/sys/timer.c` | 16 of 22 (72%) | 74 of 125 (59%) |
| `port/sys/video.c` | 3 of 6 (50%) | 9 of 41 (21%) |
| `port/ui/newchar.c` | 0 of 5 (0%) | 0 of 64 (0%) |

### Never run

- `port/game/journey.c`: `u6_journey_open`, `put_line`, `begin`, `leader`
- `port/game/rpport.c`: `cheat_scripted`, `bc_open_host`, `vga_plane`, `vga_reg_crtc`, `vga_get_dac`, `port_rand_seed`, `u6_rp_set_record`, `u6_rp_set_blackbox`
- `port/gfx/mcga.c`: `mcga_segment`, `GRDRV_03`, `GRDRV_1B`, `GRDRV_21`, `GRDRV_24`, `GRDRV_27`, `GRDRV_3C`, `ptr_rle`
- `port/sys/adlib.c`: `song_byte`, `set_volume`, `note_freq`, `load_instrument`, `tick`, `render`, `MUSDRV_3`, `MUSDRV_0xc`, `adlib_state`
- `port/sys/dosint.c`: `log_once`, `dos_date_live`, `intdosx`, `bdos`, `gettime`, `dos_execl_list`, `execl`, `dos_exit`, `dos_divide_error`
- `port/sys/kbd.c`: `kbd_set_feed`, `key_poll`, `key_read`, `kbd_live`, `kbd_translate`, `KBD_GetKey`, `osi_kbd_translate`
- `port/sys/mouse.c`: `u6_mouse_poll`, `MOUSE_0297`, `MOUSE_02CF`
- `port/sys/osi.c`: `osi_null_callback`, `OSI_callback`, `call_handler`, `OSI_copy`, `OSI_memory`
- `port/sys/portmain.c`: `same_name`, `on_exec_end`, `on_exec`, `on_exec_u`, `write_screenshot`, `bios_word`, `usage`
- `port/sys/rand.c`: `osi_rand_state`, `osi_rand_set_state`
- `port/sys/session.c`: `session_set_journey`, `session_home`, `session_is_replaying`, `session_is_recording`, `base_name`, `session_status`, `add_rec`, `cmp_desc`, `list_recordings`, `session_recordings`, `prune_recordings`, `open_self`, `build_id`, `open_journey`, `find_ci`, `path_ci`, `stage_savegame`, `on_fault`, `catch_faults`, `session_start`, `restart`, `session_restart_menu`, `session_play_recording`, `session_can_start_new_game`, `session_new_game`, `session_take_over`, `session_replay_speed`, `session_apply_settings`, `session_exec`
- `port/sys/spkwav.c`: `tick_of`, `tick_start`, `put32`, `header`, `spkwav_open`, `render`
- `port/sys/timer.c`: `raw_ticks`, `tick_start_ms`, `osi_replay_speed`, `osi_ticks_live`, `pump_rate_limited`, `OSI_delay_clean`
- `port/sys/video.c`: `video_open`, `write_frame`, `frames_to`
- `port/ui/newchar.c`: `read_objlist`, `newchar_needed`, `newchar_stats`, `newchar_write`, `newchar_quick`

## The shared runtime

| File | Functions run | Lines run |
|---|---|---|
| `runtime/platform/hostfs.c` | 4 of 12 (33%) | 16 of 71 (22%) |
| `runtime/platform/sdl2/plat_sdl2.c` | 17 of 47 (36%) | 56 of 387 (14%) |
| `runtime/platform/speaker.c` | 0 of 6 (0%) | 0 of 71 (0%) |
| `runtime/sys/borland.c` | 1 of 3 (33%) | 5 of 11 (45%) |
| `runtime/sys/dosfs.c` | 35 of 41 (85%) | 328 of 417 (78%) |
| `runtime/sys/dosmem.c` | 11 of 14 (78%) | 61 of 116 (52%) |
| `runtime/sys/rtfixes.c` | 4 of 10 (40%) | 19 of 81 (23%) |
| `runtime/ui/overlay.c` | 3 of 20 (15%) | 10 of 307 (3%) |
| `runtime/ui/settings.c` | 3 of 4 (75%) | 26 of 53 (49%) |

### Never run

- `runtime/platform/hostfs.c`: `hostfs_exists`, `hostfs_list`, `hostfs_copy_file`, `copy_one`, `hostfs_copy_tree`, `remove_one`, `hostfs_remove_tree`, `hostfs_temp_dir`
- `runtime/platform/sdl2/plat_sdl2.c`: `plat_log`, `plat_message`, `plat_fatal`, `audio_cb`, `plat_speaker`, `make_window`, `plat_apply_config`, `picture_rect`, `present`, `plat_video_frame`, `plat_video_capture`, `scan_of`, `ascii_of`, `bios_word`, `push_key`, `plat_push_key`, `plat_key_available`, `plat_key_get`, `plat_key_shift`, `update_shift`, `plat_test_mouse`, `plat_set_mouse`, `plat_mouse_state`, `set_mouse_from_window`, `plat_clock_pause`, `plat_mouse_raw`, `plat_real_ms`, `plat_sleep_ms`, `plat_base_dir`, `plat_choose_folder`
- `runtime/platform/speaker.c`: `speaker_reset`, `speaker_event`, `half_ns`, `set_state`, `run`, `speaker_render`
- `runtime/sys/borland.c`: `port_rand`, `port_srand`
- `runtime/sys/dosfs.c`: `host_mkdir`, `host_copy`, `dosfs_shutdown`, `copy_up`, `dosfs_host_path`, `dosfs_canonical`
- `runtime/sys/dosmem.c`: `dosmem_set_heap`, `dos_farfree`, `dos_free_paragraphs`
- `runtime/sys/rtfixes.c`: `fixes_kind_mask`, `fixes_info`, `index_of`, `fixes_parse`, `enhance_names`, `fixes_list`
- `runtime/ui/overlay.c`: `tab_width`, `overlay_is_open`, `key_hook`, `nearest`, `prepare_colours`, `put_char`, `put_text`, `fill`, `saved_flags`, `save_flags`, `flag_rows`, `build_rows`, `change`, `draw`, `handle_key`, `handle_click`, `overlay_run_modal`
- `runtime/ui/settings.c`: `clampi`
