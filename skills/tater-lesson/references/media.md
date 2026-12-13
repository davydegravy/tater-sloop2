# Local narration and targeted frames

Use `python3 -B tools/tater_media.py` from the fit root. Check for FFprobe and FFmpeg first. A musician may simply say “skip looking at the video”, “check the screen” or “take a closer look at the effect”. Translate that to off, standard or detailed. Explain any extra setup in ordinary language. Use an existing transcript if suitable. Accept a creator's downloaded SRT, VTT or SBV, or a copied transcript with timestamps. No YouTube upload is needed.

```sh
python3 -B tools/tater_media.py prepare "$VIDEO" --captions "$CAPTIONS" --mode standard
```

Without captions, use a local whisper.cpp executable and model. Check the fit's local configuration or the TATER_WHISPER and TATER_WHISPER_MODEL environment variables. Ask before installing anything. For English, try base.en first. For other languages select the appropriate multilingual model and language code. Try a larger model only for persistent uncertainty. Use a short vocabulary of verified device terms, never a guessed account of the performance. Recheck names, values and silent passages against other evidence.

```sh
python3 -B tools/tater_media.py prepare "$VIDEO" --whisper "$WHISPER" --model "$MODEL" --language en --vocabulary "FM-1, press PLAY, tempo, drums, pluck"
```

The CLI extracts mono 16 kHz audio temporarily, transcribes locally and caches timed text. Use `--cpu` when GPU access is unavailable. Save the JSON result's session path in SESSION. Read `$SESSION/transcript.json` in relevant chunks. A plain untimed transcript is usable for text only. Request timestamps or local transcription if frame verification matters. Music-only captions or a few guessed words during a long jam do not count as narration.

## Examine only relevant cues

Check `report` for existing observations first. Off stops here. For Standard start with one frame at a selected cue's midpoint. For Detailed take up to three per selected cue (start, middle and near end). Use a second pass only when an important action is still unclear. For a five-minute recording aim below 25 or 75 frames respectively. These are ceilings per batch, never targets. Prefer far fewer.

```sh
python3 -B tools/tater_media.py report "$SESSION"
python3 -B tools/tater_media.py frames "$SESSION" --cues 2 5 --reason "Check track and page"
python3 -B tools/tater_media.py frames "$SESSION" --cues 5 --reason "Read final dial value" --crop 480:480:370:42 --offset 1.2
```

Use actual cue IDs. The crop above is an example. Inspect one relevant full view, identify the LCD or controls and use width:height:x:y in oriented source pixels. Omit cropping if the camera moves. Offset is seconds from the cue start, within two seconds of its boundaries. Rerun prepare with a different mode to persist a preference. Reuse cached frames of the same video, timestamp and filter.

Only count images actually reviewed. Log the returned IDs, evidence and uncertainty. Record incremental token usage only when provided by the assistant host, and human minutes only when measured. The tool cannot observe model calls. Unreported values stay unknown. Use one report per session and include retries when comparing modes.

```sh
python3 -B tools/tater_media.py record "$SESSION" --seen "$FRAME_ID" --note "Cue 5 shows the dial at 40. Direction still uncertain."
python3 -B tools/tater_media.py report "$SESSION"
```

Add `--tokens N` or `--human-minutes N` to record when known. Keep a separate count of creator questions, revisions and time spent packing and testing. Local seconds cover media operations only. The cache is under build/tater-media. Treat all its contents as private. Normalize corrections into notes rather than overwriting the original transcript.
