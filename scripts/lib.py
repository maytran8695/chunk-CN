"""Shared question-generation engine for the Chinese Chunk Atlas quiz.
Adapted from the English app's lib.py: same MCQ-construction algorithm
(random correct pick, 3 cross-group distractors, shuffled A-D), but each
phrase is a (han, pinyin, gloss) triple instead of a plain English string —
options render as "汉字 (Pīnyīn)", and every English-facing string (question
stem, usage note, explanation) stays English-only per the app's design (no
Vietnamese anywhere; the Han/Pinyin option text is the only non-English UI).

Usage from a per-topic script:

    from lib import generate_topic

    generate_topic(
        out_path=...,
        exam_id="mo-dau-cuoc-hop",
        title="Opening & Leading a Meeting",
        tier_id="work-meetings",
        tier_name="Work & Meetings",
        groups_def=[...],  # same shape as documented below
    )

groups_def shape — list of:
    (function_label, question_context_en, usage_note_en, [(han, pinyin, gloss_en), ...])

- function_label: short English name for the group, e.g. "Opening the Meeting".
- question_context_en: the situation described in the question stem ("You...").
- usage_note_en: general "used when..." explanation (no "You" — third person),
  shown for every option (correct or wrong) to explain what it fits.
- gloss_en: a natural, short English translation of that exact phrase.
"""
import json
import random


def option_text(han, pinyin):
    return f"{han} ({pinyin})"


def clean_gloss(gloss):
    """Strip a trailing period so embedding gloss inside `"{gloss}".` never
    produces a doubled `.".` — glosses are written as full sentences with
    their own terminal period, but the explanation template adds its own
    period right after the closing quote."""
    return gloss.rstrip(".")


def generate_topic(out_path, exam_id, title, tier_id, tier_name, groups_def, seed=42):
    random.seed(seed)

    GROUPS = {name: (ctx, note, phrases) for name, ctx, note, phrases in groups_def}
    all_phrases = []  # (group_name, han, pinyin, gloss)
    for name, ctx, note, phrases in groups_def:
        for han, pinyin, gloss in phrases:
            all_phrases.append((name, han, pinyin, gloss))

    def equivalents_for(group_name, exclude_han, k=3):
        _, _, phrases = GROUPS[group_name]
        pool = [(h, p, g) for h, p, g in phrases if h != exclude_han]
        random.shuffle(pool)
        return pool[:k]

    def format_equivalents(eqs):
        return "\n".join(f'- {option_text(h, p)} — "{clean_gloss(g)}".' for h, p, g in eqs)

    def build_question(qid, name, ctx, usage_note, phrases, used_correct):
        candidates = [(h, p, g) for h, p, g in phrases if h not in used_correct.get(name, set())]
        if not candidates:
            candidates = list(phrases)
        correct_han, correct_pinyin, correct_gloss = random.choice(candidates)
        used_correct.setdefault(name, set()).add(correct_han)

        other_pool = [(n, h, p, g) for n, h, p, g in all_phrases if n != name]
        random.shuffle(other_pool)
        distractors = []
        seen_han = set()
        for n, h, p, g in other_pool:
            if h == correct_han or h in seen_han:
                continue
            distractors.append((n, h, p, g))
            seen_han.add(h)
            if len(distractors) == 3:
                break

        all_options = [(correct_han, correct_pinyin, correct_gloss, True, name)] + \
            [(h, p, g, False, n) for n, h, p, g in distractors]
        random.shuffle(all_options)
        letters = ["A", "B", "C", "D"]
        options = {}
        explanation_blocks = []
        correct_letter = None
        for letter, (han, pinyin, gloss, is_correct, group_name) in zip(letters, all_options):
            options[letter] = option_text(han, pinyin)
            if is_correct:
                correct_letter = letter
                eqs = equivalents_for(group_name, han, k=3)
                eqs_str = format_equivalents(eqs)
                block = (
                    f'✓ Correct — {option_text(han, pinyin)} — "{clean_gloss(gloss)}". '
                    f'This is a chunk for {group_name}: {usage_note}.'
                    + (f'\nSimilar chunks:\n{eqs_str}' if eqs else '')
                )
            else:
                g_ctx, g_note, g_phrases = GROUPS[group_name]
                eqs = equivalents_for(group_name, han, k=3)
                eqs_str = format_equivalents(eqs)
                block = (
                    f'✗ {option_text(han, pinyin)} — "{clean_gloss(gloss)}". '
                    f'This belongs to {group_name} — {g_note}, not this context.'
                    + (f'\nSimilar chunks:\n{eqs_str}' if eqs else '')
                )
            explanation_blocks.append(block)

        explanation = "\n\n".join(explanation_blocks)

        return {
            "id": qid,
            "ka": tier_id,
            "kaName": tier_name,
            "question": ctx + " Which chunk fits best?",
            "options": options,
            "correct": correct_letter,
            "explanation": explanation,
        }

    questions = []
    qid = 1
    used_correct = {}
    for name, ctx, usage_note, phrases in groups_def:
        n = min(4, max(2, len(phrases) // 2))
        for _ in range(n):
            questions.append(build_question(qid, name, ctx, usage_note, phrases, used_correct))
            qid += 1

    out = {"examId": exam_id, "title": title, "questions": questions}
    with open(out_path, 'w') as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    total_source_phrases = sum(len(phrases) for _, _, _, phrases in groups_def)
    print(f"{exam_id}: {len(groups_def)} groups, {total_source_phrases} source phrases -> {len(questions)} questions -> {out_path}")
    return len(questions)
