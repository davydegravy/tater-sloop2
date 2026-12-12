#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
# Prepare a build tree from the pinned submodule. Run once per new directory.
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
dest=${1:?usage: prepare-fit.sh NEW_BUILD_DIRECTORY}
pin=bac9c05ea7627449405aa10e48da21d75b6c8c56
git clone --quiet --no-checkout --local "$root/firmware" "$dest"
git -C "$dest" checkout --quiet --detach "$pin"
git -C "$dest" apply "$root/port/sloop-2.8.5.patch"
git -C "$dest" apply "$root/port/stock-art.patch"
git -C "$dest" apply "$root/port/stock-font-stride.patch"
git -C "$dest" apply "$root/port/course-state.patch"
git -C "$dest" apply "$root/port/course-end.patch"
cp "$root/player/course4.h" "$root/player/course4_words.h" "$root/player/course4_stream.h" "$dest/firmware/src/"
cp "$root/port/tater_course_state.h" "$root/port/tater_course_setup.h" "$root/port/tater_course_run.h" "$dest/firmware/src/"
cp "$root/port/pack_stock_art.py" "$dest/tools/"
cp "$root/port/tater_stock_art.h" "$dest/firmware/src/"
cp "$root/port/tater_input.h" "$dest/firmware/hal/"
cp "$root/port/tater_display.h" "$root/port/tater_lcd_clip.h" "$root/port/tater_lights.h" "$root/port/tater_sloop.h" "$dest/firmware/src/"
cp "$root/player/collection.h" "$root/player/collection_menu.h" "$dest/firmware/src/"
cp "$root/player/gesture.h" "$dest/firmware/src/tater_gesture.h"
cp "$root/port/tater_font.h" "$root/port/tater_lesson.h" "$dest/firmware/src/"
cp "$root/port/tater_storage.h" "$dest/firmware/src/"
cp "$root/player/course.h" "$dest/firmware/src/tater_course.h"
python3 "$root/port/tater_title.py" "$dest/firmware/src/tater_title_bits.h"
cp "$root/player/start_card.h" "$dest/firmware/src/tater_start_card.h"
cp "$root/player/sequence.h" "$dest/firmware/src/sequence.h"
cp "$root/player/scene.h" "$dest/firmware/src/scene.h"
cp "$root/player/course2.h" "$dest/firmware/src/tater_course2.h"
cp "$root/port/tater_perform.h" "$root/port/tater_dial.h" "$root/port/tater_scene.h" "$root/port/tater_house.h" "$dest/firmware/src/"

# Losslessly compact stock sound data for this fitted build.
cp "$root/port/pack_course_room.py" "$root/port/stock_lz4.py" "$dest/tools/"
cp "$root/port/course_room.h" "$dest/firmware/src/"
