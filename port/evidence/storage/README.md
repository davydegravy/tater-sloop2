# Stage 4 USB and course storage

The tests passed on **fm1-live 0.4.0, macOS arm64** with stock SLOOP 2.8.5 and fitted commit
`cdf4097b9da3cd78023f2b8c862cee14250b2b39`. The fitted package came from
[Actions run 47980003152](https://github.com/davydegravy/tater-sloop2/actions/runs/47980003152).
Its SHA-256 is `afdf74f43b03effbec08caf12c5625d5183cdc987e5249819b83a51bda785bec`.
The included `control-check.tater` SHA-256 is `89395e1c7389440ba88a3623653acfb9386a0fa1388fbb4643ea9bd72d465878`.
The stock package SHA-256 is `b0446effb840740a3aa5c386ce004e79334e4f833d48d82a9eb5edbfde92ae67`.
The flash images were disposable. These checks used only the emulator.

## Results

| Check | Observation |
| --- | --- |
| Stock round trip | PING received the expected reply. The emulator wrote the two synthetic drum-kit halves via stock editor SysEx, selected USR3+4 and saved that selection in a project. A new emulator process loaded the project and read back the selection and both halves. |
| Rejected operations | A wrong fit, an occupied destination and writes without BEGIN left all four slots intact. After BEGIN, unaligned and out-of-order writes and a premature COMMIT were rejected. The checks read fit identity, inventory and repeated guide state over USB. |
| Torn payload page | Fault at flash operation 3 wrote the first 128 of 256 bytes and left the next 128 bytes erased. The slot had an erased 32-byte header. A new process classified USR2 as interrupted. |
| Bad checksum | COMMIT rejected the course. The retry validated, installed and mounted after reboot. |
| Torn published header | Fault at flash operation 72 wrote the first 16 of 32 header bytes. The whole payload had been written. COMMIT reported flash error `04`. A new process classified USR2 as interrupted and accepted a retry. |
| Progress | Starting lessons 1 and 2 on the panel changed exactly two progress bytes, `0f 17`. After reboot, [OCT+] started lesson 2 at step 1. A separate copy seeded with a third byte `1f` also resumed lesson 2. Reading and resuming performed zero flash operations. |
| Replacement and removal | The 16,224-byte payload replaced the 16,512-byte payload and mounted after reboot. Erasing USR2 through the fitted firmware's stock sample command and rebooting restored the no-course card. |
| Sender preflight | A wrong fit and a malformed course directory with a valid CRC both failed before any USB request. |
| Sender fallback | The sender read an inventory of `0 3 3 3`, generated the transfer to USR1 and received success for every request in the emulator replay. Reboot returned `1 3 3 3`. |
| All slots occupied | With inventory `3 3 3 3`, the sender issued only CAPS and SLOTS. The emulator trace showed zero flash operations. All four slots were byte-identical. |

The slot values are `0` erased, `1` installed course, `2` interrupted transfer and `3` occupied.
Both torn-transfer reboots returned command 78 SLOTS payload `02 00 00 02 03 03`. The resumed lesson in
both progress trials returned STATE payload `01 00 01 02 01 03 02 00 00 01 00 00` on two consecutive queries.
The emulator can acknowledge a flash operation even when its power-cut model writes only part of the data.
The tests inspect the bytes on disk and reboot to verify what survived.

## Unchanged slots

These SHA-256 values cover the entire 80 KiB per slot. The tests also compared the byte arrays directly.

| Slot | Compared in | SHA-256 before and after |
| --- | --- | --- |
| USR1, erased | USR2 transfer, replacement and removal | `f9eb1e3eaad35a3b444ec214d4e4c81004c8ee621d2a88ac6d188ee3fe2a37d2` |
| USR2, sample | Sender fallback to USR1 | `1777870bf22043d0f32651a6edb737036cd0d03835dd2e948ce43d84bc7b4dbb` |
| USR3, first kit half | Both transfers, replacement and removal | `34207fe5dcc951425b13c7f51ff112dc45f13a891383726c2d7bfa576bf33bc1` |
| USR4, second kit half | Both transfers, replacement and removal | `02352e5ffcf72200b278c9ed5965fb8055aef12170198817b790d0e8be5d43f8` |

## Reproduce from the fit root

```sh
live=/path/to/fm1-live
stock=/path/to/stock/sloop-2.8.5.fwsc
proof=build/stage4-storage-proof
mkdir -p "$proof"
gh run download 47980003152 --repo davydegravy/tater-sloop2 \
  --name tater-sloop-2.8.5 --dir "$proof/artifact"
fitted="$proof/artifact/tater-sloop-2.8.5.fwsc"
one="$proof/artifact/control-check.tater"

lesson=port/fixtures/01-control-check.md
sed '1s/^# Lesson 1: Control check$/# Lesson 2: Control check again/' "$lesson" > "$proof/02-control-check.md"
python3 -B tools/tater_pack.py --fit sloop-2.8.5 "$proof/two.tater" "$lesson" "$proof/02-control-check.md"

python3 -B port/experiments/stock_usb_emulator.py "$live" "$stock" "$proof/stock"
python3 -B port/experiments/course_usb_emulator.py "$live" "$stock" "$fitted" \
  "$proof/two.tater" "$proof/storage" --replacement "$one" --check-progress
python3 -B port/experiments/sender_usb_emulator.py "$live" "$fitted" "$one" "$proof/sender"
```

The sender test feeds the real CAPS and SLOTS replies to the shipping sender. Since the headless USB host runs a
timed script, the test records the requests using expected write acknowledgements, then sends those exact bytes and
checks every real acknowledgement and the reboot inventory. The generated virtual flash includes the running firmware.
Start a fresh image when changing firmware versions.
