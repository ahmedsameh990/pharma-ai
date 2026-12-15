

import pandas as pd
import re
import glob
from rapidfuzz import fuzz, process


def normalize_name(name):
    name = str(name).upper()
    name = re.sub(r"[^\w\s]", " ", name)
    name = re.sub(r"\s+", " ", name)
    return name.strip()


# توحيد أسماء الأعمدة المختلفة (Title Case أو snake_case) لنفس الاسم القياسي
def canonicalize_column_name(col):
    return re.sub(r"[^a-z0-9]", "", col.lower())

COLUMN_CANONICAL_MAP = {
    "drug": "Drug",
    "genericname": "Generic Name",
    "class": "Class",
    "pdfpages": "PDF pages",
    "source": "Source",
    "dosageformstrengths": "Dosage Form/Strengths",
    "routeofadministration": "Route of Administration",
    "pharmacologiccategory": "Pharmacologic Category",
    "contraindications": "Contraindications",
    "indications": "Indications",
    "dosageregimen": "Dosage Regimen",
    "dosageadjustment": "Dosage Adjustment",
    "adversedrugreactions": "Adverse Drug Reactions",
    "monitoringparameters": "Monitoring Parameters",
    "druginteractions": "Drug Interactions",
    "pregnancyandlactation": "Pregnancy and Lactation",
    "administration": "Administration",
    "warningsprecautions": "Warnings/Precautions",
    "storage": "Storage",
    "emetogenicity": "Emetogenicity",
    "patientcounselingkeys": "Patient Counseling Keys",
    "patientcounsellingkeys": "Patient Counseling Keys",
    "sequenceofadministration": "Sequence of Administration",
    "pharmacogenomics": "Pharmacogenomics",
    "formulary": "Formulary",
}

def standardize_columns(df, filename):
    rename_map = {}
    for col in df.columns:
        key = canonicalize_column_name(col)
        if key == "sourcefile":
            rename_map[col] = "__pdf_source_name"
            continue
        if key in COLUMN_CANONICAL_MAP:
            rename_map[col] = COLUMN_CANONICAL_MAP[key]
    df = df.rename(columns=rename_map)

    # لو مفيش عمود Drug بس فيه Generic Name، استخدمه بدالها
    if "Drug" not in df.columns and "Generic Name" in df.columns:
        df["Drug"] = df["Generic Name"]

    if "Drug" not in df.columns:
        raise ValueError(f"⚠️ الملف {filename} مفيهوش عمود Drug ولا Generic Name")

    return df


# تنضيف النص الطويل: شيل الجملة المكررة وأرقام المراجع التايهة
BOILERPLATE_PATTERN = re.compile(
    r"N\.?\s*B\.?\s*Refer to the manufacturer.?s? PIL[^.]*\.?",
    flags=re.IGNORECASE
)

def clean_text_cell(text):
    if pd.isna(text):
        return text
    text = str(text)
    text = BOILERPLATE_PATTERN.sub("", text)
    lines = text.split("\n")
    lines = [ln for ln in lines if not re.fullmatch(r"\s*\d{1,3}\s*", ln)]
    text = "\n".join(lines)
    text = re.sub(r"\s+", " ", text).strip()
    return text

LONG_TEXT_COLUMNS = [
    "Pharmacologic Category", "Contraindications", "Indications",
    "Dosage Regimen", "Dosage Adjustment", "Adverse Drug Reactions",
    "Monitoring Parameters", "Drug Interactions", "Pregnancy and Lactation",
    "Administration", "Warnings/Precautions", "Storage", "Emetogenicity",
    "Patient Counseling Keys", "Sequence of Administration",
    "Pharmacogenomics", "Dosage Form/Strengths", "Route of Administration",
]


# لقط كل ملفات الفورميولاري تلقائيًا
eda_files = glob.glob("data/raw/*_formulary.csv")
print(f"لقيت {len(eda_files)} ملف فورميولاري:")
for f in eda_files:
    print(f"  - {f}")

if not eda_files:
    raise FileNotFoundError("مفيش ملفات *_formulary.csv في data/raw/")

dfs = []
for f in eda_files:
    df = pd.read_csv(f)
    df = standardize_columns(df, f)

    # إصلاح باج: بعض الصفوف عمود Drug فيها بيانات عمود تاني بالغلط (أسطر متعددة)
    # الحل: ناخد أول سطر بس، لأنه دايمًا الاسم الصح
    df["Drug"] = df["Drug"].apply(
        lambda x: str(x).split("\n")[0].strip() if pd.notna(x) else x
    )

    df["__source_file"] = f
    for col in LONG_TEXT_COLUMNS:
        if col in df.columns:
            df[col] = df[col].apply(clean_text_cell)
    dfs.append(df)
    print(f"{f}: {len(df)} صف")

eda_combined = pd.concat(dfs, ignore_index=True, sort=False)

# صفوف عمود Drug فيها فاضي بتتشال من الدمج (drop_duplicates بتعتبر NaN متطابقة)
empty_drug_count = eda_combined["Drug"].isna().sum()
if empty_drug_count > 0:
    print(f"\n⚠️ تحذير: {empty_drug_count} صف عندهم Drug فاضي — هيتشالوا")
    print(eda_combined.loc[eda_combined["Drug"].isna(), "__source_file"].value_counts())
    eda_combined = eda_combined.dropna(subset=["Drug"])

before = len(eda_combined)
eda_combined = eda_combined.drop_duplicates(subset=["Drug"], keep="first")
print(f"\nالإجمالي: {before} صف → بعد شيل التكرار: {len(eda_combined)} صف")

eda_combined["norm_name"] = eda_combined["Drug"].apply(normalize_name)


# المطابقة مع قاعدة البيانات الحالية
base = pd.read_csv("data/processed/drugs_unified.csv")
base["norm_active"] = base["active"].apply(normalize_name)
active_list = base["norm_active"].dropna().unique().tolist()

# أسماء الأملاح الكيميائية الشائعة اللي بتتحط بعد اسم المادة الفعالة
SALT_SUFFIXES = {
    "HYDROCHLORIDE", "HCL", "SULPHATE", "SULFATE", "MALEATE", "ACETATE",
    "SODIUM", "DIPIVOXIL", "BESYLATE", "MESYLATE", "TARTRATE", "CITRATE",
    "PHOSPHATE", "SUCCINATE", "FUMARATE", "BROMIDE", "CHLORIDE",
    "DISODIUM", "POTASSIUM", "CALCIUM", "TRIHYDRATE", "DIHYDRATE",
    "MONOHYDRATE", "ANHYDROUS", "BUTYLBROMIDE", "DECANOATE", "PALMITATE",
}

def strip_salt_suffix(norm_name):
    words = norm_name.split()
    while words and words[-1] in SALT_SUFFIXES:
        words = words[:-1]
    return " ".join(words)

ACTIVE_STRIPPED_MAP = {}
for a in active_list:
    stripped = strip_salt_suffix(a)
    if stripped not in ACTIVE_STRIPPED_MAP:
        ACTIVE_STRIPPED_MAP[stripped] = a

# كلمات ربط بين مكونات الدواء المركّب، وصيغ بديلة لنفس المادة
CONNECTOR_WORDS = {"AND", "PLUS", "WITH"}
SYNONYM_PAIRS = [("CLAVULANATE", "CLAVULANIC ACID")]

def strip_connectors(name):
    return " ".join(w for w in name.split() if w not in CONNECTOR_WORDS)

def ph_to_f(name):
    return name.replace("PH", "F")  # الإملاء البريطاني (Cephalexin → Cefalexin)

def build_variants(name):
    variants = {name, strip_connectors(name), ph_to_f(name), strip_connectors(ph_to_f(name))}
    for old, new in SYNONYM_PAIRS:
        if old in name:
            variants.add(strip_connectors(name.replace(old, new)))
        if new in name:
            variants.add(strip_connectors(name.replace(new, old)))
    return variants

# خريطة: كل صيغة بديلة لاسم المادة → الاسم الأصلي في قاعدتنا
ACTIVE_VARIANT_MAP = {}
for a in active_list:
    for v in build_variants(a):
        ACTIVE_VARIANT_MAP.setdefault(v, a)

# مطابقات اتراجعت يدويًا ولقينا إنها غلط (مادتين فعالتين مختلفتين فعلاً)
REJECTED_FUZZY_MATCHES = {
    ("OXYTETRACYCLINE", "TETRACYCLINE"),
    ("ISOCONAZOLE", "TIOCONAZOLE"),
}

def find_match(original_drug, norm_name):
    if norm_name in active_list:
        return norm_name, "exact"

    paren_match = re.search(r"\((.*?)\)", str(original_drug))
    if paren_match:
        alt_name = normalize_name(paren_match.group(1))
        if alt_name in active_list:
            return alt_name, "alt_name_in_parentheses"

    main_name = normalize_name(re.sub(r"\(.*?\)", "", str(original_drug)))
    if main_name in active_list:
        return main_name, "stripped_parentheses"

    name_no_space = norm_name.replace(" ", "")
    for candidate in active_list:
        if candidate.replace(" ", "") == name_no_space:
            return candidate, "no_space_match"

    stripped_norm = strip_salt_suffix(norm_name)
    if stripped_norm and stripped_norm in ACTIVE_STRIPPED_MAP:
        return ACTIVE_STRIPPED_MAP[stripped_norm], "salt_stripped_match"

    for variant in build_variants(norm_name):
        if variant in ACTIVE_VARIANT_MAP:
            return ACTIVE_VARIANT_MAP[variant], "connector_synonym_match"

    best = process.extractOne(norm_name, active_list, scorer=fuzz.ratio)
    if best and best[1] >= 88:
        if (norm_name, best[0]) in REJECTED_FUZZY_MATCHES:
            return None, "no_match"
        return best[0], f"fuzzy_match (score={best[1]:.0f})"

    return None, "no_match"


results = eda_combined.apply(
    lambda row: find_match(row["Drug"], row["norm_name"]), axis=1
)
eda_combined["matched_active"] = [r[0] for r in results]
eda_combined["match_method"] = [r[1] for r in results]

total = len(eda_combined)
matched_count = (eda_combined["match_method"] != "no_match").sum()
print("\n" + "=" * 60)
print("تقرير المطابقة النهائي")
print("=" * 60)
print(eda_combined["match_method"].value_counts().to_string())
print(f"\nالإجمالي: {matched_count}/{total} ({matched_count/total*100:.1f}%)")

eda_combined.to_csv("data/processed/eda_formulary_clean_matched.csv", index=False)
eda_combined.loc[eda_combined["match_method"] == "no_match", "Drug"].to_csv(
    "data/processed/eda_truly_missing.csv", index=False
)
print("\n✅ النتيجة النهائية: data/processed/eda_formulary_clean_matched.csv")
print("✅ الناقص: data/processed/eda_truly_missing.csv")