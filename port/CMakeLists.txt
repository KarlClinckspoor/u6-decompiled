# Ultima VI, native port: the game's C from ../SRC (shared with the DOS build) and the
# port's own C in this folder, on SDL2.
#
#   cmake -S port -B build -DCMAKE_BUILD_TYPE=Release
#   cmake --build build
#
# Windows: MSYS2 (UCRT64 or CLANG64: pacman -S mingw-w64-ucrt-x86_64-{gcc,cmake,SDL2}),
# or Visual Studio with clang-cl and SDL2's development package (-DSDL2_DIR=...), or a
# cross build from Linux: cmake -S port -B build-win -DCMAKE_TOOLCHAIN_FILE=port/cmake/mingw64.cmake
cmake_minimum_required(VERSION 3.16)
project(u6port C)

set(CMAKE_C_STANDARD 99)
set(GAME_SRC ${CMAKE_CURRENT_SOURCE_DIR}/../SRC)
# Exhume's portable.h, in place from the submodule: the shared sources' u6port.h includes it
# (and it includes the project's hookgame.h from SRC/ or SRC_U/)
set(EXHUME_INC ${CMAKE_CURRENT_SOURCE_DIR}/../exhume/runtime/include)
if(NOT EXISTS ${EXHUME_INC}/portable.h)
	message(FATAL_ERROR "exhume/runtime/include/portable.h is missing: git submodule update --init")
endif()

find_package(SDL2 CONFIG QUIET)
if(NOT SDL2_FOUND)
	find_package(PkgConfig REQUIRED)
	pkg_check_modules(SDL2 REQUIRED IMPORTED_TARGET sdl2)
	set(SDL2_TARGET PkgConfig::SDL2)
else()
	if(TARGET SDL2::SDL2)
		set(SDL2_TARGET SDL2::SDL2)
	else()
		set(SDL2_TARGET ${SDL2_LIBRARIES})
		include_directories(${SDL2_INCLUDE_DIRS})
	endif()
endif()

# The shared runtime of the engine's ports (the u6-runtime submodule, runtime/README.md): the
# DOS arena and file system, compat.h and Borland's headers, the settings and the settings
# screen, the SDL2 backend, the OPL emulator. Ultima VI gives it rt_game (sys/rtgame.c), the
# fixes' table (sys/fixes.c) and include/gamecompat.h.
set(RT_DIR ${CMAKE_CURRENT_SOURCE_DIR}/../runtime)
if(NOT EXISTS ${RT_DIR}/runtime.cmake)
	message(FATAL_ERROR "runtime/runtime.cmake is missing: git submodule update --init")
endif()
include(${RT_DIR}/runtime.cmake)
# the runtime's headers the port's own C includes by name: plat.h, hostfs.h, dosmem.h, dosfs.h,
# rtfixes.h, overlay.h, settings.h, nuked-opl3/opl3.h
set(RT_HOST_INC ${RT_DIR}/platform ${RT_DIR}/sys ${RT_DIR}/ui ${RT_DIR}/third_party)

# ---- the game's C, compiled as Turbo C saw it ----
file(GLOB GAME_C ${GAME_SRC}/*.c)
# gamestat.c's and monsdata.c's variables keep DOS's layout: the port defines each file's
# as a packed block of its own (port/tools/gen_block.py)
list(REMOVE_ITEM GAME_C ${GAME_SRC}/gamestat.c ${GAME_SRC}/monsdata.c)
# the game sources with statics in DGROUP are compiled through a wrapper that adds a table of
# them (game/tu_NAME.c, port/tools/gen_dgroup.py), for the replay dumps' DATA section
file(GLOB TU_WRAP ${CMAKE_CURRENT_SOURCE_DIR}/game/tu_*.c)
set(TU_WRAP_NAMES)
foreach(w ${TU_WRAP})
	get_filename_component(n ${w} NAME_WE)
	string(SUBSTRING ${n} 3 -1 base)
	list(REMOVE_ITEM GAME_C ${GAME_SRC}/${base}.c)
	set_source_files_properties(${w} PROPERTIES COMPILE_DEFINITIONS PORT_TU_${base})
endforeach()
# Exhume's record and replay (runtime/replay/replay.c, compiled where it is, as the replay DOS
# build compiles it), with the port's bindings (include/rpport.h, through SRC/rpgame.h) and
# their helpers (game/rpport.c): PLAN-exact-port.md, Phase 2
set(EXHUME_REPLAY ${CMAKE_CURRENT_SOURCE_DIR}/../exhume/runtime/replay/replay.c)
add_library(u6game OBJECT ${GAME_C} game/gamestat_port.c game/monsdata_port.c
	game/rpport.c game/journey.c game/gamekeys.c game/dgroup_port.c ${TU_WRAP} ${EXHUME_REPLAY})
target_include_directories(u6game PRIVATE ${GAME_SRC} ${CMAKE_CURRENT_SOURCE_DIR}/include ${RT_INCLUDE} ${EXHUME_INC}
	${RT_DIR}/sys)
foreach(f ${GAME_C})
	get_filename_component(n ${f} NAME_WE)
	set_source_files_properties(${f} PROPERTIES COMPILE_DEFINITIONS PORT_TU_${n})
endforeach()
if(MSVC AND NOT CMAKE_C_COMPILER_ID MATCHES "Clang")
	message(FATAL_ERROR "build with clang-cl, MinGW or MSYS2: MSVC's cl does not take the game's C89")
endif()
target_compile_options(u6game PRIVATE
	-std=gnu89 -fsigned-char -fwrapv -fno-strict-aliasing
	-include ${RT_INCLUDE}/compat.h
	-Wno-everything)
if(CMAKE_C_COMPILER_ID MATCHES "Clang")
	target_compile_options(u6game PRIVATE
		-Wno-error=int-conversion -Wno-error=return-type -Wno-error=implicit-function-declaration
		-Wno-error=implicit-int -Wno-error=incompatible-function-pointer-types)
else()
	target_compile_options(u6game PRIVATE -w -fpermissive)
endif()

# ---- U.EXE's C (menu, introduction, character creation), compiled the same way; its
# names are renamed U_* (port/u/uport.h) so that they do not collide with GAME.EXE's ----
set(U_SRC ${CMAKE_CURRENT_SOURCE_DIR}/../SRC_U)
file(GLOB U_C ${U_SRC}/*.c)
file(GLOB U_OSILIB_C ${CMAKE_CURRENT_SOURCE_DIR}/u/osilib/*.c)
add_library(u6u OBJECT ${U_C} ${U_OSILIB_C})
target_include_directories(u6u PRIVATE ${U_SRC} ${CMAKE_CURRENT_SOURCE_DIR}/u ${CMAKE_CURRENT_SOURCE_DIR}/include ${RT_INCLUDE} ${EXHUME_INC}
	${CMAKE_CURRENT_SOURCE_DIR}/sys ${RT_HOST_INC})
foreach(f ${U_C})
	get_filename_component(n ${f} NAME_WE)
	set_source_files_properties(${f} PROPERTIES COMPILE_DEFINITIONS PORT_UTU_${n})
endforeach()
# the modules whose noise reads their own code (_CS)
set_property(SOURCE ${U_SRC}/chargen.c APPEND PROPERTY COMPILE_DEFINITIONS PORT_U_FRAME=0x0406)
set_property(SOURCE ${U_SRC}/intro.c APPEND PROPERTY COMPILE_DEFINITIONS PORT_U_FRAME=0x06E9)
target_compile_options(u6u PRIVATE
	-std=gnu89 -fsigned-char -fwrapv -fno-strict-aliasing
	"SHELL:-include ${RT_INCLUDE}/compat.h"
	"SHELL:-include ${CMAKE_CURRENT_SOURCE_DIR}/u/uport.h"
	-Wno-everything)
if(CMAKE_C_COMPILER_ID MATCHES "Clang")
	target_compile_options(u6u PRIVATE
		-Wno-error=int-conversion -Wno-error=return-type -Wno-error=implicit-function-declaration
		-Wno-error=implicit-int -Wno-error=incompatible-function-pointer-types)
else()
	target_compile_options(u6u PRIVATE -w -fpermissive)
endif()

# ---- END.EXE's C (the endgame), the same way: its names are renamed E_* (port/end/eport.h),
# the OSI library's U_* (it shares U's port of the library) ----
set(E_SRC ${CMAKE_CURRENT_SOURCE_DIR}/../SRC_END)
file(GLOB E_C ${E_SRC}/*.c ${CMAKE_CURRENT_SOURCE_DIR}/end/lib/*.c)
add_library(u6end OBJECT ${E_C})
target_include_directories(u6end PRIVATE ${E_SRC} ${U_SRC} ${CMAKE_CURRENT_SOURCE_DIR}/end ${CMAKE_CURRENT_SOURCE_DIR}/u
	${CMAKE_CURRENT_SOURCE_DIR}/include ${RT_INCLUDE} ${EXHUME_INC} ${CMAKE_CURRENT_SOURCE_DIR}/sys ${RT_HOST_INC})
target_compile_definitions(u6end PRIVATE PORT_END)
foreach(f ${E_C})
	get_filename_component(n ${f} NAME_WE)
	set_property(SOURCE ${f} APPEND PROPERTY COMPILE_DEFINITIONS PORT_ETU_${n})
endforeach()
target_compile_options(u6end PRIVATE
	-std=gnu89 -fsigned-char -fwrapv -fno-strict-aliasing
	"SHELL:-include ${RT_INCLUDE}/compat.h"
	"SHELL:-include ${CMAKE_CURRENT_SOURCE_DIR}/end/eport.h"
	-Wno-everything)
if(CMAKE_C_COMPILER_ID MATCHES "Clang")
	target_compile_options(u6end PRIVATE
		-Wno-error=int-conversion -Wno-error=return-type -Wno-error=implicit-function-declaration
		-Wno-error=implicit-int -Wno-error=incompatible-function-pointer-types)
else()
	target_compile_options(u6end PRIVATE -w -fpermissive)
endif()

# ---- the port ----
file(GLOB PORT_C sys/*.c gfx/*.c ui/*.c u/*.c end/*.c)
# the version that F11 shows (Display tab): the first line of RELEASE_NOTES.md, the one place that has it
file(STRINGS ${CMAKE_CURRENT_SOURCE_DIR}/RELEASE_NOTES.md RELEASE_LINE LIMIT_COUNT 1 ENCODING UTF-8)
if(NOT RELEASE_LINE MATCHES "^Version ([0-9][0-9.]*( (alpha|beta|rc) [0-9]+)?) of ")
	message(FATAL_ERROR "RELEASE_NOTES.md does not start with \"Version N of\"")
endif()
set_property(SOURCE sys/rtgame.c APPEND PROPERTY COMPILE_DEFINITIONS "PORT_VERSION=\"${CMAKE_MATCH_1}\"")
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS ${CMAKE_CURRENT_SOURCE_DIR}/RELEASE_NOTES.md)
add_executable(u6 ${PORT_C} $<TARGET_OBJECTS:rt> $<TARGET_OBJECTS:u6game> $<TARGET_OBJECTS:u6u> $<TARGET_OBJECTS:u6end>)
target_include_directories(u6 PRIVATE ${CMAKE_CURRENT_SOURCE_DIR} ${RT_HOST_INC})
# the runtime's include/ only for #include "..." (dos.h in sys/dosint.h, rtgame.h): on the
# search path for <...> its io.h would stand in front of the host's in the port's own C
target_compile_options(u6 PRIVATE -fsigned-char -fwrapv -fno-strict-aliasing "SHELL:-iquote ${RT_INCLUDE}")
target_link_libraries(u6 PRIVATE ${SDL2_TARGET} m)
if(WIN32)
	target_link_options(u6 PRIVATE -mwindows)
	target_link_libraries(u6 PRIVATE ole32 shell32)
endif()
if(NOT WIN32)
	target_compile_definitions(u6 PRIVATE _POSIX_C_SOURCE=200809L _DEFAULT_SOURCE)
endif()
