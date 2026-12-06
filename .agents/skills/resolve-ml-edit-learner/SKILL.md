---
name: resolve-ml-edit-learner
description: >-
  Continuous Python Machine Learning (scikit-learn Ridge / Empirical Bayes / EMA)
  and Deep Learning (u2net.onnx subject/face occupancy & transient audio analysis)
  feedback loop for DaVinci Resolve. Learns the editor's personal cut pacing,
  animation speed, cubic spring overshoot, safe screen coordinates, and audio
  ducking balance after every edit, and predicts optimal parameters for new edits.
---

# DaVinci Resolve ML & Deep Learning Edit Learner

## Overview
Bridges every completed DaVinci Resolve edit into a persistent Python Machine Learning & Deep Learning style memory (`_soul/editor_style_memory.json`).
1. **After every approved edit (`learn-from-timeline`):** Extracts an 15-dimensional editorial & motion-graphics feature vector from the live timeline (`V1` cut rhythm, `V2`–`V5` animation durations & track layering, `u2net.onnx` deep-learning face/torso clearance score, `A2` SFX density, and `A3` music ducking/swell ratios) and updates the temporal Ridge / Empirical Bayes style model.
2. **Before starting a new edit (`predict-edit-style`):** Runs Deep Learning subject occupancy on a sample frame and queries the trained ML style model to output exact frame counts for hook cuts, animation entry frames, spring overshoot, face-safe badge coordinates, and audio mix levels.

## CLI Subcommands (`src/utils/creative_reels/cli.py`)

### 1. `learn-from-timeline`
```bash
python "c:/Users/HELIOS NEO 16/Documents/ChatGPT/da/davinci-resolve-mcp/src/utils/creative_reels/cli.py" learn-from-timeline \
  --store-dir "c:/Users/HELIOS NEO 16/Documents/ChatGPT/da/davinci-resolve-mcp/_soul" \
  --style-category promo_reel \
  --sample-frame ./sample_frame.jpg \
  --feedback-notes "Individual V2-V5 animations, clap beat drop, 1:1 Tombola offer finale" \
  --output ./scratch/learned_style.json
```

### 2. `predict-edit-style`
```bash
python "c:/Users/HELIOS NEO 16/Documents/ChatGPT/da/davinci-resolve-mcp/src/utils/creative_reels/cli.py" predict-edit-style \
  --store-dir "c:/Users/HELIOS NEO 16/Documents/ChatGPT/da/davinci-resolve-mcp/_soul" \
  --style-category promo_reel \
  --sample-frame ./new_clip_frame.jpg \
  --output ./scratch/predicted_style.json
```
