
import pandas as pd
import re
import glob

# ============================================================
# 1) نفس دالة التنضيف المستخدمة في inspect_data.py بالظبط
#    (لازم نفس المنطق عشان المقارنة تبقى عادلة)
# ============================================================
def normalize_name(name):
    name = str(name).upper()
    name = re.sub(r"[^\w\s]", " ", name)
    name = re.sub(r"\s+", " ", name)
    return name.strip()

# ============================================================
# 2) حط هنا أسماء الملفات الخمسة بالظبط زي ما هي عندك
#    (غيّر الأسماء دي لو مختلفة عندك)
# ============================================================
eda_files = [
    "data/raw/anticancer_formulary.csv",
    "data/raw/antimicrobial_formulary.csv",
    "data/raw/cardiovascular_formulary.csv",
    "data/raw/endocrine_formulary.csv",
    "data/raw/respiratory_formulary.csv",
]



# ============================================================
# 3) قراءة ودمج الملفات الخمسة فوق بعض (Concat)
#    outer join على الأعمدة عشان لو ملف ناقص عمود (زي "Class"
#    أو "Formulary") يتحط NaN بدل ما يبوظ الدمج
# ============================================================
dfs = []
for f in eda_files:
    df = pd.read_csv(f)
    df["__source_file"] = f  # نسجل مصدر كل صف عشان نرجعله لو احتجنا نتأكد بعدين
    dfs.append(df)
    print(f"{f}: {len(df)} صف، {len(df.columns)} عمود")

eda_combined = pd.concat(dfs, ignore_index=True, sort=False)
print(f"\nالإجمالي بعد الدمج: {len(eda_combined)} صف")

# ============================================================
# 4) إزالة أي صفوف مكررة تمامًا (ممكن تحصل لو نفس الدواء
#    اتكرر في أكتر من ملف من الخمسة)
# ============================================================
before = len(eda_combined)
eda_combined = eda_combined.drop_duplicates(subset=["Drug"], keep="first")
after = len(eda_combined)
print(f"اتشال {before - after} صف مكرر بنفس اسم الدواء")

# ============================================================
# 5) تطبيق normalize_name على عمود "Drug" (اسم الدواء)
# ============================================================
eda_combined["norm_name"] = eda_combined["Drug"].apply(normalize_name)

# حفظ النسخة الموحّدة الوسيطة (مش الدمج النهائي لسه)
eda_combined.to_csv("data/processed/eda_formulary_unified.csv", index=False)
print("\n✅ اتحفظ: data/processed/eda_formulary_unified.csv")
# ============================================================
# 6) تجربة المطابقة (Trial Match) — المرة دي مع عمود "active"
#    (المادة الفعالة) مش "name" (الاسم التجاري)
# ============================================================
base = pd.read_csv("data/processed/drugs_unified.csv")

# تنضيف عمود active عندنا بنفس normalize_name
base["norm_active"] = base["active"].apply(normalize_name)

matched = eda_combined["norm_name"].isin(base["norm_active"])
match_count = matched.sum()
total = len(eda_combined)

print("\n" + "=" * 60)
print("تقرير المطابقة (مقارنة Drug مع active)")
print("=" * 60)
print(f"إجمالي أدوية الفورميولاري: {total}")
print(f"اتطابقوا: {match_count} ({match_count/total*100:.1f}%)")
print(f"مفيش ليهم تطابق: {total - match_count} ({(total-match_count)/total*100:.1f}%)")

print("\n--- عينة اتطابقت، وبكام اسم تجاري بترتبط كل مادة فعالة (أول 5) ---")
for drug in eda_combined.loc[matched, "norm_name"].unique()[:5]:
    brand_names = base.loc[base["norm_active"] == drug, "name"].tolist()
    print(f"{drug}  →  {len(brand_names)} اسم تجاري: {brand_names[:3]}...")

print("\n--- عينة ما اتطابقتش (أول 10) ---")
print(eda_combined.loc[~matched, "Drug"].head(10).to_string(index=False))


from rapidfuzz import fuzz, process

# ============================================================
# 7) محاولة إنقاذ الأدوية اللي ما اتطابقتش بـ3 طرق بالترتيب
# ============================================================
unmatched = eda_combined.loc[~matched].copy()
active_list = base["norm_active"].dropna().unique().tolist()

recovered = []   # هنسجل هنا كل حالة اتظبطت ومعاها السبب

for idx, row in unmatched.iterrows():
    original_drug = row["Drug"]
    name = row["norm_name"]
    found = None
    method = None

    # الطريقة 1: لو فيه قوس، جرب الاسم اللي جوه القوس لوحده
    paren_match = re.search(r"\((.*?)\)", original_drug)
    if paren_match:
        alt_name = normalize_name(paren_match.group(1))
        if alt_name in active_list:
            found = alt_name
            method = "alt_name_in_parentheses"

    # الطريقة 2: شيل القوس وجرب الاسم الأساسي لوحده
    if not found:
        main_name = normalize_name(re.sub(r"\(.*?\)", "", original_drug))
        if main_name in active_list:
            found = main_name
            method = "stripped_parentheses"

    # الطريقة 3: شيل كل المسافات (يعالج مشكلة الـ PDF spacing bug)
    # وقارن مع نسخة من قاعدتنا من غير مسافات برضو
    if not found:
        name_no_space = name.replace(" ", "")
        for candidate in active_list:
            if candidate.replace(" ", "") == name_no_space:
                found = candidate
                method = "no_space_match (PDF spacing bug)"
                break

    # الطريقة 4: Fuzzy matching كملاذ أخير (نسبة عالية 88 عشان نقلل الأخطاء)
    if not found:
        best = process.extractOne(name, active_list, scorer=fuzz.ratio)
        if best and best[1] >= 88:
            found = best[0]
            method = f"fuzzy_match (score={best[1]:.0f})"

    if found:
        recovered.append({
            "original_drug": original_drug,
            "matched_active": found,
            "method": method
        })

recovered_df = pd.DataFrame(recovered)
print(f"\n✅ اتظبط إضافي: {len(recovered_df)} من أصل {len(unmatched)}")
print(f"المتبقي فعلاً بدون تطابق: {len(unmatched) - len(recovered_df)}")

print("\n--- تفاصيل اللي اتظبط (راجعها بعينك كويس) ---")
print(recovered_df.to_string(index=False))

# اللي لسه مفيش ليه تطابق خالص (هنحتاج نضيفه كدواء جديد تمامًا)
still_missing = unmatched[~unmatched["Drug"].isin(recovered_df["original_drug"])] if len(recovered_df) else unmatched
print(f"\n--- اللي لسه مش موجود عندنا خالص ({len(still_missing)}) ---")
print(still_missing["Drug"].to_string(index=False))

recovered_df.to_csv("data/processed/eda_recovery_report.csv", index=False)
still_missing.to_csv("data/processed/eda_truly_missing.csv", index=False)
print("\n✅ اتحفظ تقرير الإنقاذ في eda_recovery_report.csv")
print("✅ اتحفظت الأدوية الناقصة فعلاً في eda_truly_missing.csv")