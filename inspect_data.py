



import pandas as pd
import os
import re

RAW_DIR = "data/raw"
PROCESSED_DIR = "data/processed"
os.makedirs(PROCESSED_DIR, exist_ok=True)

def normalize_name(name):
    name = str(name).upper()
    name = re.sub(r"[^\w\s]", " ", name)
    name = re.sub(r"\s+", " ", name)
    return name.strip()

# ============================================================
# تحميل الملفات
# ============================================================
df_eg = pd.read_csv(os.path.join(RAW_DIR, "eg_drugs.csv"), encoding="utf-8-sig", low_memory=False)
df_details = pd.read_csv(os.path.join(RAW_DIR, "drug_details.csv"), encoding="utf-8-sig", low_memory=False)
df_egyptian = pd.read_csv(os.path.join(RAW_DIR, "egyptian-drugs.csv"), encoding="utf-8-sig", low_memory=False)

# ============================================================
# إضافة عمود الاسم الموحّد (Normalized Name) لكل ملف
# ============================================================
df_eg["norm_name"] = df_eg["name"].apply(normalize_name)
df_details["norm_name"] = df_details["name"].apply(normalize_name)
df_egyptian["norm_name"] = df_egyptian["commercial_name_en"].apply(normalize_name)

# ============================================================
# نشيل التكرار في ملفات الإثراء (نخلي أول ظهور بس لكل اسم)
# ============================================================
df_details_dedup = df_details.drop_duplicates(subset="norm_name", keep="first")
df_egyptian_dedup = df_egyptian.drop_duplicates(subset="norm_name", keep="first")

print(f"drug_details: من {len(df_details)} لـ {len(df_details_dedup)} بعد شيل التكرار")
print(f"egyptian-drugs: من {len(df_egyptian)} لـ {len(df_egyptian_dedup)} بعد شيل التكرار")

# ============================================================
# الدمج الفعلي (Left Merge عشان نحافظ على كل صفوف eg_drugs)
# ============================================================
df_merged = df_eg.merge(
    df_egyptian_dedup[["norm_name", "scientific_name", "manufacturer", "drug_class", "route"]],
    on="norm_name",
    how="left"
)

df_merged = df_merged.merge(
    df_details_dedup[["norm_name", "information", "category"]],
    on="norm_name",
    how="left"
)

# ============================================================
# إحصائيات نهائية
# ============================================================
print(f"\nإجمالي صفوف الملف النهائي: {len(df_merged)}")
print(f"عدد الأعمدة النهائي: {len(df_merged.columns)}")
print(f"أسماء الأعمدة: {list(df_merged.columns)}")

filled_route = df_merged["route"].notna().sum()
filled_info = df_merged["information"].notna().sum()
print(f"\nعدد الأدوية اللي اتملت لها route: {filled_route} ({filled_route/len(df_merged)*100:.1f}%)")
print(f"عدد الأدوية اللي اتملت لها information: {filled_info} ({filled_info/len(df_merged)*100:.1f}%)")

# ============================================================
# الحفظ
# ============================================================
output_path = os.path.join(PROCESSED_DIR, "drugs_unified.csv")
df_merged.to_csv(output_path, index=False, encoding="utf-8-sig")
print(f"\nتم الحفظ في: {output_path}")

# ============================================================
# فحص الملفين الجداد من الـ Web Scraping
# ============================================================
new_files = ["all_dwaprices_drugs.json", "rosheta_scraped_data.json"]
# ============================================================
# فحص الملفين الجداد من الـ Web Scraping (JSON)
# ============================================================
import json

for filename in new_files:
    path = os.path.join(RAW_DIR, filename)
    print("=" * 80)
    print(f"FILE: {filename}")
    print("=" * 80)
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        if isinstance(data, list):
            print(f"نوع البيانات: قائمة (List) - عدد العناصر: {len(data)}")
            if len(data) > 0:
                print(f"\nشكل أول عنصر (مفاتيحه):")
                print(list(data[0].keys()) if isinstance(data[0], dict) else data[0])
                print(f"\nعيّنة من أول عنصر:")
                print(data[0])
        elif isinstance(data, dict):
            print(f"نوع البيانات: قاموس (Dict) - عدد المفاتيح: {len(data)}")
            first_key = list(data.keys())[0]
            print(f"\nأول مفتاح: {first_key}")
            print(f"شكل قيمته: {data[first_key]}")
    except Exception as e:
        print(f"خطأ: {e}")
        
        # ============================================================
# دمج all_dwaprices_drugs.json (عمود pharmacology بس) مع الملف الموحّد
# ============================================================
import json

# تحميل الملف الموحّد اللي عملناه قبل كده
df_unified = pd.read_csv(os.path.join(PROCESSED_DIR, "drugs_unified.csv"), encoding="utf-8-sig", low_memory=False)

# تحميل ملف dwaprices
with open(os.path.join(RAW_DIR, "all_dwaprices_drugs.json"), "r", encoding="utf-8") as f:
    dwaprices_data = json.load(f)

# تحويله لـ DataFrame، وناخد بس الأعمدة اللي تهمنا
df_dwaprices = pd.DataFrame(dwaprices_data)[["name", "pharmacology"]]

# شيل الصفوف اللي pharmacology فاضي فيها (مفيش فايدة من دمجها)
df_dwaprices = df_dwaprices[df_dwaprices["pharmacology"].str.strip() != ""]

# توحيد الاسم بنفس الدالة اللي استخدمناها قبل كده
df_dwaprices["norm_name"] = df_dwaprices["name"].apply(normalize_name)

# شيل التكرار (لو فيه)
df_dwaprices_dedup = df_dwaprices.drop_duplicates(subset="norm_name", keep="first")

print(f"dwaprices: من {len(df_dwaprices)} لـ {len(df_dwaprices_dedup)} بعد شيل التكرار")

# الدمج (Left Merge بنفس الأسلوب)
df_unified = df_unified.merge(
    df_dwaprices_dedup[["norm_name", "pharmacology"]],
    on="norm_name",
    how="left"
)

filled_pharma = df_unified["pharmacology"].notna().sum()
print(f"\nإجمالي صفوف الملف بعد الدمج: {len(df_unified)}")
print(f"عدد الأدوية اللي اتملت لها pharmacology: {filled_pharma} ({filled_pharma/len(df_unified)*100:.1f}%)")

# إعادة الحفظ فوق نفس الملف (تحديث)
df_unified.to_csv(os.path.join(PROCESSED_DIR, "drugs_unified.csv"), index=False, encoding="utf-8-sig")
print(f"\nتم تحديث وحفظ: {os.path.join(PROCESSED_DIR, 'drugs_unified.csv')}")

