# Earlier startup card panel lights

These measurements predate the change that keeps button labels lit between flashes. See the [current panel behavior](../../COURSE-RESULTS.md).

The fitted SLOOP 2.8.5 package came from commit `cdf4097` in [build 47980003152](https://github.com/davydegravy/tater-sloop2/actions/runs/47980003152). It used 579,352 bytes of application flash and left 2,212 bytes free. The stock comparison used the [rebuilt SLOOP 2.8.5 package](https://github.com/davydegravy/tater-sloop2/actions/runs/47945359469).

The `fm1-live` 0.4.0 panel read its simulated LED matrix across 139 snapshots. Each snapshot started with fresh virtual flash, and LCD transfers ran at the panel's wire speed. The [sample log](samples.csv) records the LED IDs and duty fractions. The test sampled every 20 ms on each card. Each reading includes the preceding 40 ms of LED activity, so the table gives detection intervals rather than individual switching times.

| Screen | Lights detected | Full detection intervals (emulated ms) |
| --- | --- | --- |
| Welcome | [OCT-] and [OCT+] together | 2540–2620, 2640–2740, 3020–3120, 3140–3240 |
| No course | [OCT-] alone | 2540–2620, 2640–2740, 3020–3120, 3140–3240 |

Outside the pulses the panel went dark. The same pairs of pulses recurred about every half second. Closing either screen brought back the stock [HOME] light. The C4 key then lit alongside [HOME]. Holding [SEQ] produced the stock bright [SEQ] light and the same four dim guide lights. The simulated FM-1 used factory backlighting off. Physical-panel behavior remains to be checked on an FM-1.

Eight separate `computer-wait` snapshots followed a USB computer claim on a fresh virtual FM-1. Before the first prompt, an [OCT+] press and release left the reported state unchanged. The **Computer connected** screen offered **Just play**, and the emulator saw only the [OCT-] LED during pulses and no LEDs between them.

To reproduce this earlier test, use the packages above and the [test scripts at `b57bf0d`](https://github.com/davydegravy/tater-sloop2/tree/b57bf0d/port/experiments). Choose new output directories. Each command saves its own `samples.csv`.

```sh
python3 port/experiments/panel_led_emulator.py "$FM1_LIVE" "$STOCK_FW" "$FITTED_FW" build/panel-led-test
python3 port/experiments/panel_wait_emulator.py "$FM1_LIVE" "$FITTED_FW" build/panel-wait-test
```
