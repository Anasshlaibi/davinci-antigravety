# Creative Studio finishing

In a new creative-studio scout session, inspect sources before selecting cuts. Use rough_cut with a look, treatment and shots. Start with natural for standard contrast, indigo for cooler shadows and richer blues, or warm for warmer shadows. These are display-referred treatments, not camera-specific input transforms. Estimate contrast from shadows and highlights at each shot head. Review a mixed proxy before using deliver. Revisit any unstable exposure, clipped channels or unnatural skin.

## Shot options

- title adds a short uppercase fashion label on an animated lower third. Allow 18 frames or longer and up to 26 printable characters. Use a small number of labels on shots with clear lower framing. This treatment uses Impact and Arial Bold on Windows.
- transition on the incoming shot accepts push (radial zoom), whip (horizontal smear) or flash (light accent). Reserve at least ten frames on both sides. The effect ramps over four frames on either side of a cut. Picture duration does not change.
- sound uses the existing library cue schema. The mixer adds synthesized stereo air and impact accents to the transitions and a lower hit at the closing cut. It ducks the bed around foreground activity and meters the sum using FFmpeg loudnorm. Gain aims for -16 LUFS with a -1.8 dBTP ceiling before encoding. Check loudness.json for actual post-encode results.

## Delivery

Deliver creates a new timeline and saves the project. The first Resolve render supplies a full-resolution H.264 picture from the original edit. The finishing engine produces a high-bitrate H.264 picture with grade and transitions, plus a ProRes 4444 title layer when requested. Resolve imports those layers and renders again. Keep CreativeStudioRuns in place. The base folder is the first pass. The file named in result.json is the final.

V1 contains editable originals. V2 is a rendered picture layer. V3 contains the rendered alpha titles. Disable V2 and V3 to work on source frames. These layers are not live Color nodes, native transitions or editable Text+ clips. Changes to cuts or framing require regenerating the layers. Music and effects remain separate audio stems. The finish/grade.json and picture.json record the choices. When a provider times out, inspect delivery.json, result.json and Resolve before starting another delivery. Do not blindly retry.

This workflow is designed for short SDR music edits. Check safe areas, title spelling, skin, levels and platform delivery specs before release. Source raw development, platform-specific mastering and rights clearance remain production responsibilities.
Use approved brand spellings and factual product claims only. Prefer descriptive titles such as CARGO DETAIL if textile processing is unknown.
