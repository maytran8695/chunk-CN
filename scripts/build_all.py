#!/usr/bin/env python3
"""Reads the 20 intermediate per-topic JSON files (id, groups: [{label,
context, usage_note, phrases:[{han,pinyin,gloss}]}]) and runs them through
lib.generate_topic() to produce the quiz app's data/<id>.json files.

Intermediate files live outside this repo (written by content-extraction
agents into a scratch dir); this script is the one place that knows both
that location and the tier/title metadata that mirrors app.js's TOPICS.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from lib import generate_topic

INTERMEDIATE_DIR = "/private/tmp/claude-501/-Users-maytran-Downloads-claude-app/f6b74089-c77a-4d66-8a02-2d4f7a17ccf7/scratchpad/chunk_cn_data"
DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")

# (id, title, tier_id, tier_name) — must mirror app.js's TOPICS array exactly.
TOPICS = [
    ("mo-dau-cuoc-hop", "Opening & Leading a Meeting", "work-meetings", "Work & Meetings"),
    ("giao-viec-deadline", "Assigning Tasks, Deadlines & Progress Updates", "work-meetings", "Work & Meetings"),
    ("phan-hoi-bat-dong", "Feedback & Handling Disagreement at Work", "work-meetings", "Work & Meetings"),
    ("thuong-luong", "Negotiating & Discussing Terms", "work-meetings", "Work & Meetings"),
    ("dien-thoai-email", "Phone Calls, Texting & Work Email", "work-meetings", "Work & Meetings"),

    ("chao-hoi-gioi-thieu", "Greetings & Self-Introduction", "social-culture", "Social & Culture"),
    ("hoi-tham-xa-giao", "Everyday Small Talk (寒暄)", "social-culture", "Social & Culture"),
    ("moi-an-ban-tiec", "Dining Invitations & Table Talk", "social-culture", "Social & Culture"),
    ("khen-ngoi-khiem-ton", "Compliments, Thanks & Modest Responses", "social-culture", "Social & Culture"),
    ("moi-moc-tu-choi-the-dien", "Invitations, Polite Refusals & Face-Saving", "social-culture", "Social & Culture"),
    ("tang-qua-phep-lich-su", "Gift-Giving Etiquette", "social-culture", "Social & Culture"),
    ("hoi-tham-gia-dinh-tan-gau", "Asking About Family & Everyday Chit-Chat", "social-culture", "Social & Culture"),
    ("an-ui-dong-cam", "Comforting & Expressing Empathy", "social-culture", "Social & Culture"),
    ("xin-loi-phan-nan", "Apologizing & Making Complaints", "social-culture", "Social & Culture"),

    ("mua-sam-tra-gia", "Shopping & Bargaining", "everyday-practical", "Everyday Practical"),
    ("di-lai-hoi-duong", "Getting Around, Directions & Taxis", "everyday-practical", "Everyday Practical"),
    ("goi-mon-an-uong", "Ordering Food & Dining Out", "everyday-practical", "Everyday Practical"),
    ("ket-ban-hen-gap", "Making Friends & Making Plans", "everyday-practical", "Everyday Practical"),
    ("kham-benh-hieu-thuoc", "Seeing a Doctor & Pharmacy Visits", "everyday-practical", "Everyday Practical"),
    ("san-bay-khach-san", "Airport, Hotel & Travel Basics", "everyday-practical", "Everyday Practical"),

    ("cau-gio-suy-nghi", "Buying Time to Think", "improvising", "Improvising When Stuck"),
    ("dien-dat-lai-bi-tu", "Paraphrasing When You're Stuck", "improvising", "Improvising When Stuck"),
    ("xin-nhac-lai-noi-cham", "Asking Someone to Repeat or Slow Down", "improvising", "Improvising When Stuck"),
]


def load_groups_def(topic_id):
    path = os.path.join(INTERMEDIATE_DIR, f"{topic_id}.json")
    with open(path) as f:
        data = json.load(f)
    assert data["id"] == topic_id, f"id mismatch in {path}: {data['id']} != {topic_id}"
    groups_def = []
    for g in data["groups"]:
        phrases = [(p["han"], p["pinyin"], p["gloss"]) for p in g["phrases"]]
        groups_def.append((g["label"], g["context"], g["usage_note"], phrases))
    return groups_def


def main():
    os.makedirs(DATA_DIR, exist_ok=True)
    total_questions = 0
    total_phrases = 0
    for topic_id, title, tier_id, tier_name in TOPICS:
        groups_def = load_groups_def(topic_id)
        total_phrases += sum(len(phrases) for _, _, _, phrases in groups_def)
        out_path = os.path.join(DATA_DIR, f"{topic_id}.json")
        total_questions += generate_topic(
            out_path=out_path,
            exam_id=topic_id,
            title=title,
            tier_id=tier_id,
            tier_name=tier_name,
            groups_def=groups_def,
        )
    print(f"\nTOTAL: {len(TOPICS)} topics, {total_phrases} source phrases -> {total_questions} questions")


if __name__ == "__main__":
    main()
