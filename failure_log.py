

import os
import csv
import shutil
from datetime import datetime

FAILED_DIR = "data/failed_cases"
FAILED_IMAGES_DIR = os.path.join(FAILED_DIR, "images")
FAILED_LOG_FILE = os.path.join(FAILED_DIR, "failed_log.csv")

os.makedirs(FAILED_IMAGES_DIR, exist_ok=True)


def log_failed_case(original_image_path, extracted_text="", barcode_value="",
                     best_candidate="", best_score=0, reason=""):
    """
    بتتسجل كل مرة النظام يفشل يتعرف على دواء بثقة كافية.
    بتعمل نسخة من الصورة الأصلية + تسجل سبب الفشل في ملف CSV.
    """

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

    # اسم جديد للصورة المحفوظة، عشان ميحصلش تعارض لو نفس الاسم اتكرر
    original_filename = os.path.basename(original_image_path)
    saved_filename = f"{timestamp}_{original_filename}"
    saved_path = os.path.join(FAILED_IMAGES_DIR, saved_filename)

    # نسخ الصورة الأصلية لمجلد حالات الفشل
    shutil.copy2(original_image_path, saved_path)

    # هل الملف موجود بالفعل؟ (عشان نعرف نكتب العنوان أول مرة بس)
    file_exists = os.path.exists(FAILED_LOG_FILE)

    with open(FAILED_LOG_FILE, "a", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)

        if not file_exists:
            writer.writerow([
                "timestamp", "original_filename", "saved_image",
                "extracted_text", "barcode_value",
                "best_candidate", "best_score", "reason"
            ])

        writer.writerow([
            timestamp, original_filename, saved_filename,
            extracted_text, barcode_value,
            best_candidate, best_score, reason
        ])

    print(f"📋 تم تسجيل حالة فشل: {saved_filename}  |  السبب: {reason}")
    