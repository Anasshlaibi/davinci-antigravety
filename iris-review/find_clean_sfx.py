import os

soond = r"E:\SOOND"

def find_files(keyword, ext=(".wav", ".mp3"), limit=15):
    matches = []
    for root, dirs, files in os.walk(soond):
        for f in files:
            if f.lower().endswith(ext) and not f.startswith("._") and keyword.lower() in f.lower():
                matches.append(os.path.join(root, f))
                if len(matches) >= limit:
                    return matches
    return matches

print("WHOOSHES:")
for p in find_files("whoosh"):
    print(" ", p)

print("\nRISERS:")
for p in find_files("rise"):
    print(" ", p)

print("\nIMPACTS / HITS:")
for p in find_files("hit"):
    print(" ", p)

print("\nCLICKS:")
for p in find_files("click"):
    print(" ", p)

