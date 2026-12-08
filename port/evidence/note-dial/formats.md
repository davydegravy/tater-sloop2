# Course formats and transfer checks

The SLOOP 2.8.5 fit from Actions run 47991394371 (source `3bd33b9`) accepted the two-lesson C3 course in fm1-live 0.4.0. The standalone control check still packs as C1. Hello alone still packs as C2. Both older files match the originals from run 47989175175 byte for byte.

| File in run 47991394371 | Format | SHA-256 |
| --- | --- | --- |
| `control-check.tater` | C1 | `89395e1c7389440ba88a3623653acfb9386a0fa1388fbb4643ea9bd72d465878` |
| `hello.tater` | C2 | `7732e8f4cf5d4c45b6c287e13f0c3833b562497586d686dfcef567159ac3631b` |
| `hello-and-note-dial.tater` | C3 | `23598c212687bd6502fac3bf9f4e55632da15822738880943d4a287d8aacbaff` |
| `tater-sloop-2.8.5.fwsc` | firmware | `b03673e73f103a12aaf46a59c8cc34d5f133ccdd4b155a74e1c3325aadc13317` |

The C and Python readers rejected fourteen invalid C3 records or directories, including a C2 signature applied to C3 content. The SLOOP readers also rejected four validly encoded references outside this fit's supported page, encoder, value range and track. The sender and computer-led player rejected all eighteen before their first USB call. The sender separately rejected eight invalid or incomplete envelopes. These cases run with `python3 port/experiments/course_schema_check.py`.

The target check replaced the box-4 record's encoder with KNOB 2 and recomputed the course checksum. With neighboring kit halves installed in USR3 and USR4, the new firmware accepted the original course into USR2. An attempted raw upload of the altered image received COMMIT status 5. The USR2 header stayed erased and the other three slots retained their exact contents. In a separate virtual flash copy with the altered payload and matching header already present, reboot left USR2 unmounted and recorded zero flash operations.

The previous Hello firmware (run 47989175175) received only CAPS and FORMATS when the normal sender offered C3. Its format reply listed 1 and 2. The sender stopped before BEGIN. The complete 1 MiB flash, including the installed C2 Hello and the two-part kit, retained SHA-256 `f79a1814e500cfe3045dea4bb462f6d323e47cc253bad93a4b0be398b7d028ce`. These checks used disposable emulator flash.

Run from the fit root with the two firmware artifacts and the emulator executable available. Both output directories must be new.

```sh
python3 port/experiments/course_schema_check.py --target "$emulator" "$c3_firmware" "$schema_output"
python3 port/experiments/course_format_emulator.py "$emulator" "$c2_firmware" \
    "$c2_hello" "$c3_hello_and_dial" "$refusal_output"
```
