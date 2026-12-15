

import pandas as pd
import sqlite3

# ============================================================
# 1) قراءة النتيجة النظيفة من الخطوة اللي فاتت
#    بنستبعد "no_match" لأنهم مش مربوطين بأي منتج تجاري عندنا أصلاً
# ============================================================
df = pd.read_csv("data/processed/eda_formulary_clean_matched.csv")
df = df[df["match_method"] != "no_match"].copy()
print(f"هيتضاف {len(df)} صف لجدول formulary_details")

# ============================================================
# 2) اختيار وإعادة تسمية الأعمدة المهمة بس (أسماء أنضف لقاعدة البيانات)
# ============================================================
columns_map = {
    "matched_active": "active_norm",
    "Drug": "formulary_drug_name",
    "Generic Name": "generic_name",
    "Dosage Form/Strengths": "dosage_form_strengths",
    "Route of Administration": "route_of_administration",
    "Pharmacologic Category": "pharmacologic_category",
    "Contraindications": "contraindications",
    "Indications": "indications",
    "Dosage Regimen": "dosage_regimen",
    "Dosage Adjustment": "dosage_adjustment",
    "Adverse Drug Reactions": "adverse_drug_reactions",
    "Monitoring Parameters": "monitoring_parameters",
    "Drug Interactions": "drug_interactions",
    "Pregnancy and Lactation": "pregnancy_lactation",
    "Administration": "administration",
    "Warnings/Precautions": "warnings_precautions",
    "Storage": "storage",
    "match_method": "match_method",
}
# نضيف بس الأعمدة الموجودة فعليًا (لأن بعض الملفات مفيهاش كل الأعمدة زي Class)
existing_cols = {k: v for k, v in columns_map.items() if k in df.columns}
formulary_table = df[list(existing_cols.keys())].rename(columns=existing_cols)

# ============================================================
# 3) الكتابة في drugs.db كجدول جديد (مش هنمسح جدول drugs الأساسي)
# ============================================================
conn = sqlite3.connect("data/processed/drugs.db")
formulary_table.to_sql("formulary_details", conn, if_exists="replace", index=False)

cursor = conn.cursor()
cursor.execute("CREATE INDEX IF NOT EXISTS idx_active_norm ON formulary_details(active_norm)")
conn.commit()

# تأكيد إن الجدول اتبنى صح
cursor.execute("SELECT COUNT(*) FROM formulary_details")
count = cursor.fetchone()[0]
conn.close()

print(f"✅ جدول formulary_details اتبنى بنجاح فيه {count} صف")
print("✅ الفهرس idx_active_norm اتعمل على عمود active_norm")
