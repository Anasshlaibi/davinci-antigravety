# Studio workflow for Codex and Antigravity

Run from the da root after an Editor Mode scan. Choose a permanent job directory. Resolve links to the WAVs there, so keep them with the project. Use only authorized media. Replace uppercase placeholders with paths, quoting paths with spaces.

## Learn a reference and plan the sound

    python -m editor_mode.studio JOB --reference REF.mp4 --music BED.wav --offset 12 --effect impact.wav --effect cloth.wav --production

This local command prints a new studio directory (SESSION). Select a music start in seconds that leaves enough time for the entire cut. Repeat --effect for distinct descriptive filenames. Omit --production for no source audio. ReferenceAnalyzer measures scene changes, opening/middle/ending rhythm, brightness, contrast and beat relationships. Review style.json and session.json. Scene detection and tempo are estimates. A single detected shot is weak pacing evidence. Reuse style.json as --reference on another job. This stores examples of style preferences without training model weights.

## In-chat editing

Use the motion review workflow in DIRECTOR.md. Inspect the reference with an authorized video tool. Record abstract opening, progression, payoff, transitions and sound observations under storytelling in a copy of style.json for future sessions. Avoid matching a particular shot list. Ask what the audience should discover, compare two possible hooks and choose the reveal before trimming the opening. Set up a visual question, show a change, then give the answer time to register. If the footage cannot support it, flag the missing coverage.

Write decisions.json for the user. In treatment explain which reference choices serve this brief. Use session.json beats in seconds for selected accents, with breathing room elsewhere. The manual path preserves your chosen frame ranges. Add optional sound to a shot using the supplied filename stem. Offsets are in seconds within plus or minus one. A cut anchor uses the shot start. A peak anchor needs a peak source frame inside the shot.

    "sound": {"effect":"impact","anchor":"peak","offset":-0.04,"why":"Anticipate the landing by one frame"}

    python -m editor_mode.studio JOB --session SESSION

Review the new mix directory's review.mp4 with sound. Listen for clipped dialogue, distracting accents and abrupt transitions. Check sound.json for cue times. Change the decisions and rerun to create another version. The mix uses the first source audio stream, short fades, music attenuation under foreground activity and sample peak headroom. Effects are capped at six seconds. This is a rough mix. Check dialogue, true peaks and delivery loudness in Fairlight.

## Unattended option

Append --cloud-model MODEL_ID --upload-proxies-and-mix to the initial studio command only when authorized. Requires GEMINI_API_KEY and a compatible model. This sends source proxies with audio, derived style, effect names, music timings, edit details and mixed previews to Google. The limit is 20 source windows. To study the actual reference online, separately add --study-reference-online. This sends reference proxies including audio (up to 120 seconds, up to six windows plus synthesis). Calls may cost money. The reference study can run before the source window limit check.

The director estimates holds from the reference, favors beats on selected cuts, preserves action peaks, and asks for a critique of up to two versions. Inspect the accepted mix-1 or mix-2 folder. If both fail, do not assemble. A model review is not final editorial approval.

## Build in Resolve only when requested

    python -m editor_mode.studio JOB --build MIX_FOLDER

Use a reviewed mix directory, not its parent. This creates a new timeline with picture and separate stereo music, effects and production stems when present. It checks track start, duration and media identity. Effects are combined into one stem. Keep all WAVs. Inspect any partial timeline after a failed build. No automatic project save, grading, publishing or deletion.
