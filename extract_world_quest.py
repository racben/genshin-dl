import json
import os
import glob
import re
from collections import defaultdict

# --- Configuration ---
TEXTMAP_DIR = "TextMap"
EXCEL_DIR = "ExcelBinOutput"
OUTPUT_FOLDER = "Genshin_Perfect_Corpus"
# ---------------------

print("1. Loading TextMaps...")
textmap = {}
for tm_file in glob.glob(os.path.join(TEXTMAP_DIR, "*TextMap*CHS*.json")):
    with open(tm_file, "r", encoding="utf-8") as f:
        textmap.update(json.load(f))

def get_text(hash_val):
    if not hash_val: return ""
    text = textmap.get(str(hash_val), "")
    return re.sub(r'<[^>]+>', '', text).replace("\\n", "\n").strip()

print("2. Mapping Chapters and Quests...")
chapters = {}
chapter_file = os.path.join(EXCEL_DIR, "ChapterExcelConfigData.json")
if os.path.exists(chapter_file):
    with open(chapter_file, "r", encoding="utf-8") as f:
        for c in json.load(f):
            cid = str(c.get("id", c.get("Id", "")))
            name = get_text(c.get("chapterNameTextMapHash", c.get("ChapterNameTextMapHash")))
            if cid and name: chapters[cid] = name

main_quests = {} 
mq_file = os.path.join(EXCEL_DIR, "MainQuestExcelConfigData.json")
if os.path.exists(mq_file):
    with open(mq_file, "r", encoding="utf-8") as f:
        for q in json.load(f):
            qid = str(q.get("id", q.get("Id", "")))
            title = get_text(q.get("titleTextMapHash", q.get("TitleTextMapHash")))
            cid = str(q.get("chapterId", q.get("ChapterId", "")))
            if qid:
                main_quests[qid] = {"title": title, "chapter_id": cid}

subquests_to_main = {}
sq_file = os.path.join(EXCEL_DIR, "QuestExcelConfigData.json")
if os.path.exists(sq_file):
    with open(sq_file, "r", encoding="utf-8") as f:
        for sq in json.load(f):
            sub_id = str(sq.get("subId", sq.get("SubId", "")))
            main_id = str(sq.get("mainId", sq.get("MainId", "")))
            if sub_id and main_id:
                subquests_to_main[sub_id] = main_id

talks_to_main = {}
tk_file = os.path.join(EXCEL_DIR, "TalkExcelConfigData.json")
if os.path.exists(tk_file):
    with open(tk_file, "r", encoding="utf-8") as f:
        for tk in json.load(f):
            tid = str(tk.get("id", tk.get("Id", "")))
            qid = str(tk.get("questId", tk.get("QuestId", "")))
            if tid and qid:
                talks_to_main[tid] = qid

print("3. Tracing Dialogues to their Roots...")
corpus = defaultdict(list)
dialog_file = os.path.join(EXCEL_DIR, "DialogExcelConfigData.json")

if os.path.exists(dialog_file):
    with open(dialog_file, "r", encoding="utf-8") as f:
        raw_dialogs = json.load(f)

for d in raw_dialogs:
    # Use the exact obfuscated key discovered from your file
    did_val = d.get("GFLDJMJKIKE") or d.get("id") or d.get("Id")
    if not did_val: continue
    
    did = str(did_val)
    content_hash = d.get("talkContentTextMapHash", d.get("TalkContentTextMapHash"))
    text = get_text(content_hash)
    if not text: continue
        
    role_hash = d.get("talkRoleNameTextMapHash", d.get("TalkRoleNameTextMapHash"))
    speaker = get_text(role_hash)
    if not speaker: 
        speaker = "旅行者/旁白" if "TALK_ROLE_PLAYER" in str(d.values()) else "NPC"

    # Relational mapping logic: Dialogue IDs are built by appending 2-4 digits to a parent ID
    parent_2 = did[:-2] 
    parent_3 = did[:-3]
    parent_4 = did[:-4]
    
    main_id = talks_to_main.get(parent_2) or subquests_to_main.get(parent_2)
    if not main_id:
        main_id = talks_to_main.get(parent_3) or subquests_to_main.get(parent_3)
    if not main_id and parent_4 in main_quests:
        main_id = parent_4
        
    if main_id and main_id in main_quests:
        mq_info = main_quests[main_id]
        chapter_name = chapters.get(mq_info["chapter_id"])
        
        # Unify multi-part quests under their Chapter Name
        if chapter_name:
            file_key = chapter_name
        elif mq_info["title"]:
            file_key = mq_info["title"]
        else:
            file_key = f"Unnamed_Quest_{main_id}"
    else:
        file_key = f"Standalone_Dialogue_{parent_2}"

    # Explicit dictionary mapping to prevent any join() tuple errors
    corpus[file_key].append({
        "sort_id": int(did) if did.isdigit() else 0,
        "text": f"{speaker}: {text}"
    })

print("4. Saving perfectly ordered Corpus...")
os.makedirs(OUTPUT_FOLDER, exist_ok=True)
saved = 0

for file_key, line_dicts in corpus.items():
    if len(line_dicts) > 3: 
        safe_title = "".join(c for c in file_key if c not in r'\/:*?"<>|').strip()
        
        # Sort explicitly by the 'sort_id' dictionary key
        line_dicts.sort(key=lambda x: x["sort_id"])
        
        # Join explicitly by the 'text' dictionary key
        text_output = "\n".join(x["text"] for x in line_dicts)
        
        with open(os.path.join(OUTPUT_FOLDER, f"{safe_title}.txt"), "w", encoding="utf-8") as f:
            f.write(text_output)
        saved += 1

print(f"Done! Saved {saved} beautifully coherent text files.")