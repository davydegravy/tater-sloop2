# Sixteen boxes display checks

All 15 visible steps of the 17-step author draft fit the FM-1's 240 × 240 LCD. Steps 1 and 14 perform setup without displaying words. The revised track prompt keeps all four track tiles visible. The kick-entry prompts leave the whole drum grid and the selected sound's name visible. [Author draft](../../drafts/02-sixteen-boxes.md)

![Six display previews show selecting track 4, entering and watching kicks, editing freely and recovering from the wrong sound](screen-previews.png)

Each preview combines a stock 2.8.5 emulator capture with the fitted player's native C rendering of the proposed lesson strip. The emulator used disposable flash, the HOUSE drum kit and a 111 BPM working loop for screen positioning. The musical acceptance test uses the actual 122 BPM HOUSE ONE arrangement. These composites illustrate layout only. [HOUSE ONE audio and tempo](../hello/song.md)

## What stays visible

- **Step 4.** On TRACKS, tile 4 occupies rows 151–180. Its number starts at row 158. The new bottom strip starts at 182. The LCD shows the kit name HOUSE and the track label DRUMS beside the numbered tile. An earlier draft wrapped “right” onto a third line after the encoder's direction icon was added. That strip started at 159 and covered most of the 4.
- **Steps 8, 10 and 13.** KICK is the first row in the grid, starting at row 86. All sixteen cells across that row, the other drum rows and the SOUND / KICK readout in the footer remain visible. The two-line top strips cover part of the kit title above the grid. The wrong-lane example leaves SOUND / KICK2 visible while the learner reads the recovery prompt.
- **Step 9.** The bottom strip leaves both the transport beat lights and the moving column visible. The learner can watch the light cross the grid after pressing PLAY.

## Packed text measurements

Widths below are in LCD pixels, in reading order. They include frames and the directional icon. The scene compiler wraps at a 212-pixel text threshold before placing the framed controls. The packed font and rendered rectangles determine the final width. An en dash in the second column gives the first and last covered LCD rows.

| Step | Overlay rows | Visible line widths | Choice |
| --- | --- | --- | --- |
| 2 | Full card | 164, 156, 156, 186, 127, 164 | OCT+ Go |
| 3 | Full card | 123, 128, 210, 190, 147, 138 | OCT+ Next |
| 4 | Bottom 182–239 | 178, 200 | |
| 4 hint | Bottom 182–239 | 150, 100 | |
| 5 | Bottom 182–239 | 189, 161 | |
| 6 | Bottom 182–239 | 162, 119 | |
| 7 | Full card | 137, 204, 188, 140, 131, 159 | OCT+ Next |
| 8 | Top 0–34 | 179 | |
| 8 hint | Top 0–34 | 172 | |
| 9 | Bottom 182–239 | 108, 177 | |
| 10 | Top 0–57 | 150, 151 | |
| 10 hint | Top 0–34 | 185 | |
| 11 | Full card | 100 | |
| 12 | Full card | 144, 108, 143, 125, 133 | OCT+ Next |
| 13 | Top 0–80 | 141, 185, 159 | Inline OCT+ |
| 15 | Bottom 182–239 | 83, 164 | |
| 16 | Bottom 205–239 | 172 | |
| 17 | Full card | 163, 146, 191, 182, 124 | OCT+ Done |
| Wrong-lane hint, 8 and 10 | Top 0–57 | 201, 172 | |

For steps 2 and 3, the preview treated “beginners only” as routing metadata and rendered just the learner's words. For step 13 it drew the inline OCT+ control only. The existing compiler rejects a separate footer choice on a strip. Hints were rendered separately to measure the intended screens. Beginner routing, hint triggers and consumption of the free-edit Done press still require a working player test. [Acceptance checks](../../LESSON-02-PORT.md)

The six full cards/replies and the eight strips with unchanged words matched the original Teachie Beachie pixels across their complete rectangles at rest. The comparison accounted for the move from the bottom to the top on steps 8, 10 and 13. Step 4 teaches the four-track instrument and was checked against its actual track display. [Original lesson screen sheet](https://github.com/davydegravy/teachie-beachie-fm1/blob/4161ce105278a488a879e7eae73b8170327b51e3/tutorial/lessons/screens/02-sixteen-boxes.png) · [Fitted scene compiler](../../../tools/tater_scene.py) · [Native renderer harness](../../experiments/hello_scene_check.py)
