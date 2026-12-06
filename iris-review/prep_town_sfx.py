import os
import shutil
import subprocess

sfx_dir = r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\town_sfx"
os.makedirs(sfx_dir, exist_ok=True)

# Select specific high quality SFX from E:\SOOND
selected_sfx = {
    # 1. Opening hit & entrance
    "01_entrance_impact.wav": r"E:\SOOND\AcidBite - Elements SFX\Impacts\Deep Cinematic Bass Drum Impact with Riser.wav",
    "02_whoosh_store_enter.wav": r"E:\SOOND\Filmkid SFX Bundle\Filmkid SFX Pack - Whoosh （Filmkid）\Filmkid Fast Whoosh 1.wav",
    
    # 2. Counter & 60% offer
    "03_whoosh_counter_cut.wav": r"E:\SOOND\Filmkid SFX Bundle\Filmkid SFX Pack - Whoosh （Filmkid）\Filmkid Fast Whoosh 3.wav",
    "04_offer_bell_ding.wav": r"E:\SOOND\AcidBite - Elements SFX\Glitches\Glitch Click 02.wav",
    
    # 3. Racks & fabric inspection
    "05_whoosh_racks_cut.wav": r"E:\SOOND\Filmkid SFX Bundle\Filmkid SFX Pack - Whoosh （Filmkid）\Filmkid Smooth Whoosh 2.wav",
    "06_cloth_inspection_rustle.wav": r"E:\SOOND\peper\Paper_Tear_11.wav",
    
    # 4. Barcode scanner & price confirm
    "07_scanner_laser_beep.wav": r"E:\SOOND\sfx 2025\SOUND DESIGN COLLECTION\ACTION\Honk\Beep_Tech_03.wav",
    "08_price_confirm_chime.wav": r"E:\SOOND\sfx 2025\SOUND DESIGN COLLECTION\SPEEDNESS\Spin_FX\Spin_Beep_07.wav",
    
    # 5. Flannel shirt pullout
    "09_whoosh_flannel_cut.wav": r"E:\SOOND\Filmkid SFX Bundle\Filmkid SFX Pack - Whoosh （Filmkid）\Filmkid Fast Whoosh 2.wav",
    "10_flannel_snap_rustle.wav": r"E:\SOOND\peper\Paper_Tear_8.wav",
    
    # 6. Bag pickup & checkout
    "11_whoosh_bag_counter.wav": r"E:\SOOND\Filmkid SFX Bundle\Filmkid SFX Pack - Whoosh （Filmkid）\Filmkid Smooth Whoosh 1.wav",
    "12_kraft_bag_pickup.wav": r"E:\SOOND\peper\Paper_Tear_10.wav",
    "13_bag_shoulder_sling.wav": r"E:\SOOND\peper\Paper_Tear_12.wav",
    
    # 7. Exit swagger & cinematic outro
    "14_exit_riser.wav": r"E:\SOOND\Filmkid SFX Bundle\Filmkid SFX Pack - Riser （Filmkid）\Filmkid Dark Riser 2.wav",
    "15_exit_sub_hit.wav": r"E:\SOOND\AcidBite - Elements SFX\Impacts\Low End Hit.wav",
}

for out_name, src in selected_sfx.items():
    if not os.path.exists(src):
        # find fallback
        print(f"NOT FOUND: {src}")
    else:
        out_path = os.path.join(sfx_dir, out_name)
        # convert to 48kHz 24-bit stereo wav with ffmpeg
        cmd = ["ffmpeg", "-y", "-i", src, "-ar", "48000", "-ac", "2", out_path]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"Converted -> {out_name} (from {os.path.basename(src)})")

print("SFX Preparation complete!")

