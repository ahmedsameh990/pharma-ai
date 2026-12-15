


from rapidfuzz import fuzz, process
import sqlite3
import re

# ============================================================
# بصمة تحقق - لازم تشوف السطر ده أول ما تشغّل الكود
# ============================================================
print(">>> SCORER CHECK:", fuzz.token_set_ratio)
print(">>> THRESHOLD CHECK: 75")
print()

def extract_letters_only(text):
    text = re.sub(r"\d+", "", text)
    text = re.sub(r"[^\w\s]", " ", text)   # كمان نشيل الشرطات وعلامات الترقيم
    text = re.sub(r"\s+", " ", text)
    return text.strip().lower()

conn = sqlite3.connect("data/processed/drugs.db")
cursor = conn.cursor()
cursor.execute("SELECT name FROM drugs")
all_drug_names = [row[0] for row in cursor.fetchall()]
conn.close()

names_letters_only = {name: extract_letters_only(name) for name in all_drug_names}

print("=" * 80)
print("DRUG NAME MATCHING TEST (token_set_ratio)")
print("=" * 80)

MATCH_THRESHOLD = 75

test_candidates = [
    "Fortomind",
    "Somozind",
    "Cinnorizine- 25",
    "Metformin",
    "Sugorto Plus",
]

for candidate in test_candidates:
    candidate_clean = extract_letters_only(candidate)

    best_match = process.extractOne(
        candidate_clean,
        names_letters_only,
        scorer=fuzz.token_set_ratio,
    )

    print(f"\nالنص المستخرج: '{candidate}'  (بعد التنضيف: '{candidate_clean}')")

    if best_match and best_match[1] >= MATCH_THRESHOLD:
        matched_clean_name = best_match[0]
        original_name = [k for k, v in names_letters_only.items() if v == matched_clean_name][0]
        print(f"  ✅ أقرب دواء: '{original_name}'")
        print(f"  → نسبة التطابق: {best_match[1]:.1f}%")
    else:
        score = best_match[1] if best_match else 0
        print(f"  ⚠️ مفيش تطابق كافي (أعلى نسبة: {score:.1f}%) — محتاج تأكيد يدوي")
        
        