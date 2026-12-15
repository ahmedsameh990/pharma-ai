
بنيت قاعده بيانات 

import pandas as pd
import sqlite3
import os

PROCESSED_DIR = "data/processed"
DB_PATH = os.path.join(PROCESSED_DIR, "drugs.db")

# تحميل الملف الموحّد النهائي
df = pd.read_csv(os.path.join(PROCESSED_DIR, "drugs_unified.csv"), encoding="utf-8-sig", low_memory=False)

print(f"عدد الصفوف اللي هتتخزن: {len(df)}")
print(f"عدد الأعمدة: {len(df.columns)}")

# لو فيه قاعدة بيانات قديمة بنفس الاسم، نمسحها الأول (عشان نبدأ نضيف)
if os.path.exists(DB_PATH):
    os.remove(DB_PATH)
    print("تم حذف قاعدة بيانات قديمة موجودة مسبقاً.")

# الاتصال بقاعدة البيانات (هيعمل الملف تلقائياً لو مش موجود)
conn = sqlite3.connect(DB_PATH)

# تحويل الـ DataFrame لجدول SQL اسمه "drugs"
df.to_sql("drugs", conn, if_exists="replace", index=False)

# إنشاء فهرس (Index) على عمود الاسم الموحّد، عشان البحث يكون سريع جداً
cursor = conn.cursor()
cursor.execute("CREATE INDEX IF NOT EXISTS idx_norm_name ON drugs(norm_name)")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_active ON drugs(active)")
conn.commit()

# تأكيد سريع إن البيانات دخلت صح
cursor.execute("SELECT COUNT(*) FROM drugs")
count = cursor.fetchone()[0]
print(f"\nعدد السجلات في قاعدة البيانات: {count}")

cursor.execute("SELECT name, arabic, active FROM drugs LIMIT 3")
print("\nعيّنة من 3 سجلات:")
for row in cursor.fetchall():
    print(row)

conn.close()
print(f"\nتم بناء قاعدة البيانات بنجاح في: {DB_PATH}")

