import math
import subprocess

import numpy as np
from scipy.io import wavfile

exec(open('inspect_smile.py').read().split('report=')[0])

assert p.GetName() == 'Untitled Project 152'
assert t.GetName() == 'Iris Black Friday - Tight Cut'
assert float(t.GetSetting('timelineFrameRate')) == 24
original = p.GetTimelineByIndex(1)
assert original.GetName() == 'Timeline 1'
original_item = original.GetItemListInTrack('video', 1)[0]
media = original_item.GetMediaPoolItem()
source = media.GetClipProperty('File Path')
assert Path(source).name.lower() == 'iris black friday.mp4'
assert float(media.GetClipProperty('FPS')) == 50
assert original_item.GetDuration() == 678 and original_item.GetLeftOffset() == 0

# Dialogue pauses on the 24 fps timeline. Leave room around consonants and
# keep the entire whip transition and logo hold.
cuts = [(82, 84), (174, 180), (215, 231), (389, 393), (591, 596)]
ranges = list(zip([0] + [end for _, end in cuts], [start for start, _ in cuts] + [678]))

sample_rate = 48000
samples_per_frame = sample_rate // 24
source_audio = np.frombuffer(subprocess.check_output([
    'ffmpeg', '-v', 'error', '-i', source, '-vn', '-ar', str(sample_rate),
    '-ac', '2', '-f', 'f32le', 'pipe:1',
]), dtype=np.float32).reshape(-1, 2)
assert len(source_audio) >= 678 * samples_per_frame
audio_parts = [source_audio[a*samples_per_frame:b*samples_per_frame].copy() for a, b in ranges]
half_window = 360  # 15 ms total, on both sides of each edit
weights = ((1 - np.cos(np.linspace(0, np.pi, 2*half_window))) / 2)[:, None]
for index, (left_frame, right_frame) in enumerate(cuts):
    left = left_frame * samples_per_frame
    right = right_frame * samples_per_frame
    outgoing = source_audio[left-half_window:left+half_window]
    incoming = source_audio[right-half_window:right+half_window]
    blend = outgoing * (1 - weights) + incoming * weights
    audio_parts[index][-half_window:] = blend[:half_window]
    audio_parts[index+1][:half_window] = blend[half_window:]

out = Path('iris-review/tight-cut').resolve()
out.mkdir(exist_ok=True)
audio_path = out / 'Iris Tight Cut - Smoothed Audio.wav'
audio = np.concatenate(audio_parts)
wavfile.write(audio_path, sample_rate, np.rint(np.clip(audio, -1, 1) * 2147483647).astype(np.int32))

base = t.GetStartFrame()
pool = p.GetMediaPool()
audio_media = pool.ImportMedia([str(audio_path)])[0]
existing = [item for kind in ('video', 'audio') for item in t.GetItemListInTrack(kind, 1) or []]
assert t.DeleteClips(existing, False)
position = 0
for start, end in ranges:
    duration = end - start
    source_start = round(start * 50 / 24)
    source_end = min(1414, source_start + math.ceil(duration * 50 / 24))
    video = pool.AppendToTimeline([dict(
        mediaPoolItem=media, startFrame=source_start, endFrame=source_end,
        recordFrame=base + position, mediaType=1, trackIndex=1,
    )])[0]
    sound = pool.AppendToTimeline([dict(
        mediaPoolItem=audio_media, startFrame=position, endFrame=position + duration,
        recordFrame=base + position, mediaType=2, trackIndex=1,
    )])[0]
    for item in (video, sound):
        assert item.GetStart() == base + position
        assert item.GetDuration() == duration, (start, end, item.GetName(), item.GetDuration())
    assert t.SetClipsLinked([video, sound], True)
    position += duration

assert t.GetEndFrame() - base == position == 645
assert original.GetEndFrame() - original.GetStartFrame() == 678
t.SetCurrentTimecode('01:00:00:00')
r.OpenPage('edit')
assert r.GetProjectManager().SaveProject()
print('Saved', t.GetName(), position, 'frames,', len(cuts), 'pauses tightened')
