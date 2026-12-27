cmake_minimum_required(VERSION 3.16)
project(pararena2 C)

set(CMAKE_C_STANDARD 99)

# The release tag is the only version number (scripts/release.sh).
set(PARARENA_VERSION "0.0.0" CACHE STRING "Version for the packages and the window system")

# ---------------------------------------------------------------- SDL3
# The Android project supplies SDL3 by add_subdirectory'ing the SDL source
# before this file, so only look it up / fetch it when no target exists yet.
if(NOT TARGET SDL3::SDL3)
    find_package(SDL3 CONFIG QUIET)
    if(NOT SDL3_FOUND)
        message(STATUS "SDL3 not found - fetching and building it")
        include(FetchContent)
        set(SDL_TESTS OFF CACHE BOOL "" FORCE)
        set(SDL_EXAMPLES OFF CACHE BOOL "" FORCE)
        # pinned: SHA-256 of the official libsdl.org SDL3-3.4.12.tar.gz —
        # keep the hash in sync with android/fetch-deps.sh when bumping SDL
        FetchContent_Declare(SDL3
            URL https://www.libsdl.org/release/SDL3-3.4.12.tar.gz
            URL_HASH SHA256=f07b958a9ac5020fb7a44cadb957f658b2149c3c8abb4f63145fac9303249db7)
        FetchContent_MakeAvailable(SDL3)
    endif()
endif()

find_package(Python3 COMPONENTS Interpreter REQUIRED)

get_filename_component(REPO_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/.." ABSOLUTE)
set(GAME_SRC_DIR "${CMAKE_CURRENT_BINARY_DIR}/game")

# ------------------------------------------------- original sources, verbatim
# (converted at build time: CR line endings -> LF, "\p" Pascal literals)
set(GAME_SOURCES
    Main.c
    PlayCore.c
    PlayUtils.c
    Render.c
    RenderQD.c
    Replay.c
    Human.c
    Ball.c
    CommonPerson.c
    Computer.c
    Dynamics.c
    InitGameStructs.c
    MainWindow.c
    SoundUtils.c
)

set(CONVERTED_SOURCES "")
foreach(f ${GAME_SOURCES})
    list(APPEND CONVERTED_SOURCES "${GAME_SRC_DIR}/${f}")
endforeach()

file(GLOB ORIGINAL_HEADERS "${REPO_ROOT}/Headers/*.h")
set(ORIGINAL_SOURCE_PATHS "")
foreach(f ${GAME_SOURCES})
    list(APPEND ORIGINAL_SOURCE_PATHS "${REPO_ROOT}/Sources/${f}")
endforeach()

add_custom_command(
    OUTPUT ${CONVERTED_SOURCES} "${GAME_SRC_DIR}/Globals.h"
    COMMAND ${Python3_EXECUTABLE} "${CMAKE_CURRENT_SOURCE_DIR}/tools/convert_sources.py"
            "${REPO_ROOT}" "${GAME_SRC_DIR}" ${GAME_SOURCES}
    DEPENDS "${CMAKE_CURRENT_SOURCE_DIR}/tools/convert_sources.py"
            ${ORIGINAL_SOURCE_PATHS} ${ORIGINAL_HEADERS}
    COMMENT "Converting original THINK C sources"
    VERBATIM)

# ------------------------------------------------- asset pack (if missing)
set(ASSET_PACK "${CMAKE_CURRENT_SOURCE_DIR}/assets/pararena2.dat")
if(NOT EXISTS "${ASSET_PACK}")
    execute_process(
        COMMAND ${Python3_EXECUTABLE} "${CMAKE_CURRENT_SOURCE_DIR}/tools/build_assets.py"
        RESULT_VARIABLE ASSET_RC)
    if(NOT ASSET_RC EQUAL 0)
        message(FATAL_ERROR "asset extraction failed")
    endif()
endif()

# ------------------------------------------------- executable / library
set(PARARENA_SOURCES
    ${CONVERTED_SOURCES}
    shim/shim_qd.c
    shim/shim_text.c
    shim/shim_res.c
    shim/shim_os.c
    shim/shim_input.c
    shim/shim_sound.c
    src/port_main.c
    src/port_init.c
    src/port_shell.c
    src/port_four.c
    src/port_steal.c
    src/port_video.c
    src/port_panels.c
    src/port_univ.c
    src/port_prefs.c
    src/port_stubs.c
)

if(ANDROID)
    # SDLActivity loads libmain.so; build a shared library named "main".
    add_library(pararena2 SHARED ${PARARENA_SOURCES})
    set_target_properties(pararena2 PROPERTIES OUTPUT_NAME main)
else()
    add_executable(pararena2 ${PARARENA_SOURCES})
endif()

# Windows: compile the .rc so the .exe carries the app icon (Explorer/taskbar).
# rc.exe (MSVC) and windres (MinGW) both find win/pararena.ico via the include dir.
if(WIN32)
    enable_language(RC)
    target_sources(pararena2 PRIVATE win/pararena.rc)
endif()

target_include_directories(pararena2 PRIVATE
    "${CMAKE_CURRENT_SOURCE_DIR}/shim"
    "${CMAKE_CURRENT_SOURCE_DIR}/src"
    "${CMAKE_CURRENT_SOURCE_DIR}/win"
    "${GAME_SRC_DIR}")

target_link_libraries(pararena2 PRIVATE SDL3::SDL3)
target_compile_definitions(pararena2 PRIVATE PARARENA_VERSION="${PARARENA_VERSION}")

# every original file gets the shim force-included and main renamed
if(MSVC)
    set(GAME_FLAGS "/FIMacShim.h;/Dmain=PararenaMain;/wd4068")
else()
    # newer clang (Xcode 16+) makes implicit-int a hard error; the 1992
    # sources declare main() K&R-style, so demote it back to a warning
    set(GAME_FLAGS "-include;MacShim.h;-Dmain=PararenaMain;-Wno-multichar;-Wno-parentheses;-Wno-comment;-Wno-dangling-else;-Wno-error=implicit-int;-Wno-error=implicit-function-declaration")
    target_compile_options(pararena2 PRIVATE -fsigned-char)
endif()
set_source_files_properties(${CONVERTED_SOURCES} PROPERTIES
    COMPILE_OPTIONS "${GAME_FLAGS}")

# Render.c only: rename its HandlePostGraphics definition so the port can wrap it
# (port_four.c provides HandlePostGraphics, which calls this original then draws
# the 1v1 HUD overlays). Callers live in other translation units, so they still
# resolve to the port wrapper — no Sources/ file is edited.
if(MSVC)
    set(RENDER_FLAGS "${GAME_FLAGS};/DHandlePostGraphics=HandlePostGraphicsGame")
else()
    set(RENDER_FLAGS "${GAME_FLAGS};-DHandlePostGraphics=HandlePostGraphicsGame")
endif()
set_source_files_properties("${GAME_SRC_DIR}/Render.c" PROPERTIES
    COMPILE_OPTIONS "${RENDER_FLAGS}")

# Dynamics.c only: the same trick for HandleCollisions (its callers are all in
# PlayCore.c). port_steal.c provides HandleCollisions: the verbatim pass plus
# the bash-steal fumble check, active only outside classic mode.
if(MSVC)
    set(DYNAMICS_FLAGS "${GAME_FLAGS};/DHandleCollisions=HandleCollisionsGame")
else()
    set(DYNAMICS_FLAGS "${GAME_FLAGS};-DHandleCollisions=HandleCollisionsGame")
endif()
set_source_files_properties("${GAME_SRC_DIR}/Dynamics.c" PROPERTIES
    COMPILE_OPTIONS "${DYNAMICS_FLAGS}")

# copy the asset pack next to the binary (desktop only; on Android the pack is
# bundled into the APK's assets/ by Gradle instead)
if(NOT ANDROID)
    add_custom_command(TARGET pararena2 POST_BUILD
        COMMAND ${CMAKE_COMMAND} -E copy_if_different
                "${ASSET_PACK}" "$<TARGET_FILE_DIR:pararena2>/pararena2.dat")
endif()

# Windows: copy SDL3.dll next to the executable. Without this the .exe cannot
# find the DLL at runtime — SDL3 is built under _deps/sdl3-build/ while the game
# lands in build/Release/ — and the process exits with code 127. Linux and
# macOS locate the shared library through the build rpath instead.
if(WIN32 AND NOT ANDROID AND TARGET SDL3-shared)
    add_custom_command(TARGET pararena2 POST_BUILD
        COMMAND ${CMAKE_COMMAND} -E copy_if_different
                "$<TARGET_FILE:SDL3-shared>" "$<TARGET_FILE_DIR:pararena2>")
endif()

# ------------------------------------------------- Linux packages
# `cpack` makes the .deb from these rules. scripts/build-rpm.sh and
# scripts/build-flatpak.sh repack it.
if(UNIX AND NOT APPLE AND NOT ANDROID)
    string(TIMESTAMP PARARENA_DATE "%Y-%m-%d" UTC)
    configure_file(linux/com.softdorothy.pararena2.metainfo.xml.in
        com.softdorothy.pararena2.metainfo.xml @ONLY)
    # The game looks for its asset pack next to the real executable, so the
    # command on the PATH is a link.
    file(MAKE_DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}/link")
    file(CREATE_LINK ../lib/pararena2/pararena2
        "${CMAKE_CURRENT_BINARY_DIR}/link/pararena2" SYMBOLIC)
    install(TARGETS pararena2 DESTINATION lib/pararena2)
    install(FILES "${ASSET_PACK}" DESTINATION lib/pararena2)
    install(FILES "${CMAKE_CURRENT_BINARY_DIR}/link/pararena2" DESTINATION bin)
    install(FILES linux/com.softdorothy.pararena2.desktop DESTINATION share/applications)
    install(FILES "${CMAKE_CURRENT_BINARY_DIR}/com.softdorothy.pararena2.metainfo.xml"
        DESTINATION share/metainfo)
    foreach(size 64 128 256 512)
        install(FILES "linux/icons/${size}.png"
            DESTINATION "share/icons/hicolor/${size}x${size}/apps"
            RENAME com.softdorothy.pararena2.png)
    endforeach()
    install(FILES "${REPO_ROOT}/LICENSE" DESTINATION share/doc/pararena2 RENAME copyright)
    if(EXISTS "${sdl3_SOURCE_DIR}/LICENSE.txt")   # linked statically
        install(FILES "${sdl3_SOURCE_DIR}/LICENSE.txt" DESTINATION share/doc/pararena2
            RENAME SDL3-LICENSE.txt)
    endif()

    set(CPACK_GENERATOR DEB)
    set(CPACK_PACKAGE_NAME pararena2)
    # Debian sorts "~" before the final version, "-" after it.
    string(REPLACE "-" "~" CPACK_PACKAGE_VERSION "${PARARENA_VERSION}")
    set(CPACK_PACKAGE_CONTACT "L-K-M <5646645+L-K-M@users.noreply.github.com>")
    set(CPACK_PACKAGE_HOMEPAGE_URL "https://github.com/L-K-M/Pararena2")
    set(CPACK_PACKAGE_DESCRIPTION_SUMMARY "Score goals on a hoverboard")
    set(CPACK_PACKAGE_DESCRIPTION "John Calhoun's 1992 Macintosh arena game, running its original code on
SDL3, with gamepads, fullscreen and games for up to four players.")
    set(CPACK_PACKAGING_INSTALL_PREFIX /usr)
    set(CPACK_STRIP_FILES ON)
    set(CPACK_DEBIAN_FILE_NAME DEB-DEFAULT)
    set(CPACK_DEBIAN_PACKAGE_SECTION games)
    set(CPACK_DEBIAN_PACKAGE_SHLIBDEPS ON)
    # SDL opens these at run time; every desktop has the ones it needs.
    set(CPACK_DEBIAN_PACKAGE_RECOMMENDS "libx11-6, libxext6, libxcursor1, libxi6, libxfixes3, libxrandr2, libxkbcommon0, libwayland-client0, libwayland-cursor0, libwayland-egl1, libdecor-0-0, libegl1, libgl1, libudev1, libdbus-1-3, libpulse0")
    include(CPack)
endif()
