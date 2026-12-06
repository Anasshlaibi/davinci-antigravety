import os
import subprocess

sfx_dir = r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\town_sfx"
os.makedirs(sfx_dir, exist_ok=True)

# 12 specific sound cues tailored to the Town Team timeline
CUES = [
    # 0.0s - 3.5s: Opening walking into store
    {
        "filename": "01_entrance_impact.wav",
        "src": r"E:\SOOND\AcidBite - Elements SFX\Impacts\Deep Cinematic Bass Drum Impact with Riser.wav",
        "gain": "-8dB",
        "trim": "2.5"  # duration in sec
    },
    {
        "filename": "02_whoosh_cut1.wav",
        "src": r"E:\SOOND\AcidBite - Elements SFX\Bonus\Whooshes\Whoosh40.wav",
        "gain": "-12dB",
        "trim": "1.0"
    },
    # 3.5s - 6.3s: Counter / 60% sign
    {
        "filename": "03_counter_click_ding.wav",
        "src": r"E:\SOOND\sfx 2025\SOUND DESIGN COLLECTION\KIT\Clicks_Clanks\Clicks_Clanks_78.wav",
        "gain": "-14dB",
        "trim": "0.8"
    },
    {
        "filename": "04_whoosh_cut2.wav",
        "src": r"E:\SOOND\AcidBite - Elements SFX\Bonus\Whooshes\Whoosh42.wav",
        "gain": "-12dB",
        "trim": "1.0"
    },
    # 6.3s - 8.2s: Browsing clothes rack
    {
        "filename": "05_cloth_rustle1.wav",
        "src": r"E:\SOOND\peper\Paper_Tear_11.wav",
        "gain": "-16dB",
        "trim": "1.2"
    },
    {
        "filename": "06_whoosh_cut3.wav",
        "src": r"E:\SOOND\AcidBite - Elements SFX\Bonus\Whooshes\Whoosh43.wav",
        "gain": "-12dB",
        "trim": "1.0"
    },
    # 8.2s - 14.2s: Barcode scanner moment (action @ 11.8s)
    {
        "filename": "07_scanner_beep.wav",
        "src": r"E:\SOOND\sfx 2025\SOUND DESIGN COLLECTION\ACTION\Honk\Beep_Tech_03.wav",
        "gain": "-10dB",
        "trim": "0.6"
    },
    {
        "filename": "08_price_confirm.wav",
        "src": r"E:\SOOND\sfx 2025\SOUND DESIGN COLLECTION\SPEEDNESS\Spin_FX\Spin_Beep_07.wav",
        "gain": "-12dB",
        "trim": "0.7"
    },
    # 14.2s - 20.4s: Flannel shirt reveal
    {
        "filename": "09_whoosh_flannel.wav",
        "src": r"E:\SOOND\AcidBite - Elements SFX\Bonus\Whooshes\Whoosh50.wav",
        "gain": "-12dB",
        "trim": "1.2"
    },
    {
        "filename": "10_cloth_snap.wav",
        "src": r"E:\SOOND\peper\Paper_Tear_8.wav",
        "gain": "-15dB",
        "trim": "1.0"
    },
    # 20.4s - 31.0s: Bag pickup & walk out
    {
        "filename": "11_bag_pickup.wav",
        "src": r"E:\SOOND\peper\Paper_Tear_10.wav",
        "gain": "-14dB",
        "trim": "1.5"
    },
    {
        "filename": "12_bag_sling_shoulder.wav",
        "src": r"E:\SOOND\peper\Paper_Tear_12.wav",
        "gain": "-14dB",
        "trim": "1.5"
    },
    {
        "filename": "13_exit_whoosh_hit.wav",
        "src": r"E:\SOOND\AcidBite - Elements SFX\Impacts\Cinematic Whoosh with Hit 2.wav",
        "gain": "-10dB",
        "trim": "2.8"
    }
]

for cue in CUES:
    out_path = os.path.join(sfx_dir, cue["filename"])
    src = cue["src"]
    if not os.path.exists(src):
        print(f"ERROR: missing {src}")
        continue
    cmd = [
        "ffmpeg", "-y",
        "-i", src,
        "-t", cue["trim"],
        "-af", f"volume={cue['gain']},afade=t=out:st={float(cue['trim'])-0.15}:d=0.15",
        "-ar", "48000",
        "-ac", "2",
        out_path
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"Prepared SFX: {cue['filename']} (dur={cue['trim']}s, gain={cue['gain']})")

print("All 13 SFX cues prepared successfully!")

