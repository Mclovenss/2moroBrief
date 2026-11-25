import json

brief = json.load(open("runs/solar-for-all-ruling-20260918/brief.json"))
shots = json.load(open("runs/solar-for-all-ruling-20260918/shot_timing.json"))
words = json.load(open("runs/solar-for-all-ruling-20260918/acoustic_words.json"))

print("Cutouts review:")
for c in brief["cutouts"]:
    phrase = c["narrationPhrase"]
    shot_idx = c["shot"]
    shot_dur = shots[shot_idx]["dur"]
    
    # find words in phrase
    phrase_words = phrase.lower().split()
    matched = []
    for i in range(len(words) - len(phrase_words) + 1):
        chunk = [w["word"].lower().strip(",.") for w in words[i:i+len(phrase_words)]]
        if chunk == phrase_words:
            matched = words[i:i+len(phrase_words)]
            break
            
    if matched:
        start = matched[0]["start"]
        end = matched[-1]["end"]
        print(f"  Cutout {c['file']} (shot {shot_idx}, dur {shot_dur:.2f}s): phrase starts at {start:.2f}s, ends at {end:.2f}s")
    else:
        print(f"  Cutout {c['file']}: phrase '{phrase}' NOT MATCHED!")
