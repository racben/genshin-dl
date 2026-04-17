import json
import os
import re
import glob

# --- Configuration ---
TEXTMAP_DIR = "/Users/ben/src/AnimeGameData/TextMap" # e.g., "AnimeGameData/TextMap"
QUEST_FILE = "quest_CHS.jsonl"   
OUTPUT_FOLDER = "Genshin_Corpus_Complete" 
# ---------------------

print("Loading and merging all CHS TextMaps...")
textmap = {}

search_pattern = os.path.join(TEXTMAP_DIR, "*TextMap*CHS*.json")
textmap_files = glob.glob(search_pattern)

if not textmap_files:
    print(f"Error: Could not find any TextMap files in {TEXTMAP_DIR}.")
    exit()

for tm_file in textmap_files:
    with open(tm_file, "r", encoding="utf-8") as f:
        textmap.update(json.load(f))

os.makedirs(OUTPUT_FOLDER, exist_ok=True)

def get_text(hash_id):
    if not hash_id:
        return ""
    text = textmap.get(str(hash_id), "")
    text = re.sub(r'<[^>]+>', '', text)
    return text.replace("\\n", "\n")

print("Processing quests into text files...")

processed_count = 0

with open(QUEST_FILE, "r", encoding="utf-8") as f:
    for idx, line in enumerate(f):
        if not line.strip():
            continue
            
        quest_data = json.loads(line)
        
        # Using the exact keys from your specific JSONL file
        chapter_info = quest_data.get("EIFDMLOMFHF", {})
        chapter_title = get_text(chapter_info.get("BKGOAJFIHCO"))
        
        main_quest_info = quest_data.get("PIAAIKBBCGB", {})
        main_title = get_text(main_quest_info.get("BKGOAJFIHCO"))
        
        # Combine Chapter and Main titles, or fallback to whatever exists
        if chapter_title and main_title:
            quest_title = f"{chapter_title} - {main_title}"
        elif main_title:
            quest_title = main_title
        elif chapter_title:
            quest_title = chapter_title
        else:
            quest_title = "Uncategorized_Quest"
            
        # Clean the title for Windows/Mac file saving
        safe_title = "".join(c for c in quest_title if c not in r'\/:*?"<>|').strip()
        
        # Append the line index to guarantee files NEVER overwrite each other
        safe_title = f"{safe_title}_{idx}"
        
        dialogue_lines = []
        
        for sub_quest in quest_data.get("MEGJPCLADOG", []):
            sub_title_hash = sub_quest.get("IIIBPOOMIOE", {}).get("BKGOAJFIHCO")
            sub_title = get_text(sub_title_hash)
            if sub_title:
                dialogue_lines.append(f"\n--- {sub_title} ---")
                
            for event in sub_quest.get("FCEMMMMDKLP", []):
                speaker_info = event.get("ONFPJFPNEPK", {})
                speaker_type = speaker_info.get("OKDLDDEBPOF", "")
                speaker_hash = speaker_info.get("BKGOAJFIHCO", 0)
                
                if speaker_type == "SpeakerPlayer":
                    speaker_name = "旅行者"
                elif speaker_type == "Narratage":
                    speaker_name = "旁白"
                else:
                    speaker_name = get_text(speaker_hash)
                    if not speaker_name:
                        speaker_name = "NPC"
                            
                for dialogue in event.get("IECNNPNIONM", []):
                    dialogue_hash = dialogue.get("ANBOCGPONKO", {}).get("BKGOAJFIHCO", 0)
                    dialogue_text = get_text(dialogue_hash)
                    
                    if dialogue_text:
                        dialogue_lines.append(f"{speaker_name}: {dialogue_text}")
                        
        if dialogue_lines:
            file_path = os.path.join(OUTPUT_FOLDER, f"{safe_title}.txt")
            with open(file_path, "w", encoding="utf-8") as out_f:
                out_f.write("\n".join(dialogue_lines))
            processed_count += 1

print(f"Finished! {processed_count} quests have been saved to the '{OUTPUT_FOLDER}' folder.")
