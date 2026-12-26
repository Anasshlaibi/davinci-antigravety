# Editor mode for Codex and Antigravity

When the user asks for an edit, operate this workflow on their behalf. The chat assistant acts as editor. Python handles local media and Resolve. No external model API is configured here. Use a client with image access. Never claim to have watched video from metadata or stills alone.

## Start from the brief

Run from the da project root with Resolve open. Use Python with the existing core dependencies, OpenCV and Pillow, plus FFmpeg on PATH. Use a new job directory outside version control, e.g. a fresh directory under the system temp folder. Confirm the intended active bin before scanning. Only direct video children are scanned. No recursion, media imports or project switching.

    python -m editor_mode scan JOB --brief "User's actual brief" --seconds 20

Read job.json. Report unavailable sources. Inspect each numbered JPG visually. Keep media local except for previews the user authorizes for the assistant. For long takes or uncertain action, sample a smaller interval in source frames.

    python -m editor_mode focus JOB --range C0001 50 125

## Think like an editor

Write one sentence about what the viewer should feel or understand at the end. Identify the strongest payoff, then design an opening that earns it. Compare two possible openings. Choose the one supported by the footage. For dialogue preserve meaning and request audio review before treating the picture pass as final. Reject setup frames, redundant angles and filler. Check screen direction, eyelines, movement and visual contrast across cuts. Leave room for an action to complete when that serves the brief. If footage cannot support the requested story, describe the missing shot.

Fill decisions.json yourself. Keep the job ID. Use treatment for the concept and tradeoffs. Each entry in shots follows this format with zero-based source frames and exclusive out.

    {"clip":"C0001","in":50,"out":100,"beat":"reveal","evidence":"At 68 the door clears the face","why":"Cut as the gaze shifts toward the next subject"}

Set total duration to the target timeline frames. Each contribution is round((out-in)*timeline_fps/source_fps). Use only observed moments. Run these before assembly.

    python -m editor_mode check JOB
    python -m editor_mode preview JOB

Inspect the silent proof in motion with an available video tool. Check the first second, each transition and last impression. Revise weak choices, preserve previous decisions as numbered copies and rerun both commands. State limitations if playback is unavailable. Proof sizing follows the first source. Final framing inherits the Resolve project settings.

## Assemble only when requested

    python -m editor_mode build JOB

This creates and selects a fresh picture-only timeline. Existing timelines are never cleared. The active project, bin, source identity and timing must match. Inspect Resolve after any failure. A partial new timeline can remain. Do not retry blindly. Report the timeline name and readback result. Return to the user with a short creative explanation and any unresolved sound, framing or continuity issues. Audio, transitions, grading and delivery are separate passes.
