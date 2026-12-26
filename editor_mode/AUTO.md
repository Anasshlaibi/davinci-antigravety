# Automated Resolve montage

Start in the da workspace with Resolve open. Select a bin containing the intended videos, backing music and optional short effects. Avoid unrelated audio or confidential sources in that bin. Choose a permanent output folder. Resolve links to the generated WAV files. Keep each run folder.

## One command

    python -m editor_mode.auto "D:/Edits/Reviews" --project "Project Name" --seconds 15 --deliver

Without --deliver the run ends after preview verification. With it, the command creates a unique timeline, checks every clip and audio track, saves the active project including other pending changes, sets H.264 MP4 render settings and renders its own job. It leaves the timeline selected, the job in the queue and the export settings in place. Do not switch projects during assembly. If there is a failure inspect any partial timeline before retrying.

The default format is 1080 by 1920. Use --landscape for 1920 by 1080. Use --rotate 90 for sideways footage with heads on the right or --rotate -90 for the opposite. Rotation applies to all clips. The zoom assumes Resolve scale-to-fit. NEV files need matching MP4 siblings of the same base name, rate and frame count. Review the framing and proxy correspondence for every new camera setup.

## Creative controls

Local mode uses visual measurements and a face detector to produce a music montage. It favors movement, alternates source clips, avoids repeating frame ranges and favors faces near the end. It does not understand arbitrary prose. --pace 1.3 sets a preferred hold in seconds. --reference FILE measures pacing. --music FILE selects a specific bed. Repeat --effect FILE for specific cues. Otherwise the first eight eligible long audio files compete on beat spacing and density. Short audio files up to six seconds become effects. Use curated audio. No dialogue, grades or titles are applied. Limited coverage or incompatible frame rates can stop assembly.

For semantic decisions based on --brief, add --cloud-model MODEL_ID --upload-proxies-and-mix only with permission and a configured GEMINI_API_KEY. This sends source proxies including audio, brief, timing and style features, sound names and mixed review footage to Google. Usage charges may apply. See STUDIO.md for limitations. This mode uses the director's bounded critique loop. The local montage uses technical checks only.

## Run records

job.json identifies the source files, session.json the selected music and effects, picture.json the decisions, sound.json the cues, review.mp4 the mixed proxy, and result.json the verified export. In cloud mode the picture, sound and export are inside the accepted mix directory. Review artistic quality separately from the technical checks.
