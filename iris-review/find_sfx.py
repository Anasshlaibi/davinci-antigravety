import os

soond_root = r"E:\SOOND"

queries = {
    "scanner": ["scanner", "beep", "barcode", "scan", "cashier", "register"],
    "whoosh": ["whoosh", "swoosh", "transition", "whip"],
    "impact": ["hit", "impact", "thud", "slam", "boom", "punch"],
    "riser": ["riser", "rise", "swell", "build"],
    "click": ["click", "snap", "tap", "pop"],
    "cloth_bag": ["paper", "bag", "cloth", "fabric", "rustle", "hanger", "foley"]
}

results = {k: [] for k in queries}

for root, dirs, files in os.walk(soond_root):
    for f in files:
        if f.lower().endswith((".wav", ".mp3")):
            full_path = os.path.join(root, f)
            name_lower = f.lower()
            path_lower = full_path.lower()
            for cat, words in queries.items():
                if any(w in name_lower or w in path_lower for w in words):
                    results[cat].append((f, full_path))

for cat, items in results.items():
    print(f"\n=== CATEGORY: {cat.upper()} ({len(items)} found) ===")
    for fname, p in items[:8]:
        print(f"  {fname} -> {p}")

