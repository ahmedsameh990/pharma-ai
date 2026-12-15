
بيسحب الداتا من موقع دواء مصر هو مش شغال دلوقتي ولكن معانا api علشان لو احتاجنا السعر هو بيتحدث علي طول 



import json
import os
import time
import requests

API_URL = "https://dwaprices.com/server.php"


def scrape_all_drugs():
  print("[*] بدء عملية السحب الشامل باستخدام مفتاح الـ API الصحيح...")

  session = requests.Session()

  headers = {
      "User-Agent": (
          "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML,"
          " like Gecko) Chrome/120.0.0.0 Safari/537.36"
      ),
      "Accept": "application/json, text/javascript, */*; q=0.01",
      "Accept-Language": "ar,en-US;q=0.9,en;q=0.8",
      "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
      "Origin": "https://dwaprices.com",
      "Referer": "https://dwaprices.com/",
      "X-Requested-With": "XMLHttpRequest",
  }

  # تهيئة الجلسة وجلب الكوكيز أولاً
  try:
    session.get("https://dwaprices.com/", headers=headers, timeout=10)
  except Exception as e:
    print(f"[!] تنبيه أثناء تهيئة الجلسة: {e}")

  # قائمة شاملة للحروف العربية والإنجليزية والمقاطع لتغطية كافة الأدوية
  search_queries = (
      [
          "أ",
          "إ",
          "آ",
          "ب",
          "ت",
          "ث",
          "ج",
          "ح",
          "خ",
          "د",
          "ذ",
          "ر",
          "ز",
          "س",
          "ش",
          "ص",
          "ض",
          "ط",
          "ظ",
          "ع",
          "غ",
          "ف",
          "ق",
          "ك",
          "ل",
          "م",
          "ن",
          "ه",
          "و",
          "ي",
      ]
      + [chr(i) for i in range(ord("a"), ord("z") + 1)]
      + [
          "",
          "pan",
          "amox",
          "para",
          "ceta",
          "aug",
          "ibu",
          "tab",
          "cap",
          "syrup",
          "inj",
      ]
  )

  all_drugs_dict = {}  # لتخزين الأدوية الفريدة بدون تكرار بناءً على الـ ID

  print(
      f"[*] جارٍ فحص {len(search_queries)} مدخل بحثي عبر معامل getExpensiveMeds..."
  )

  for query in search_queries:
    # المعامل الصحيح والمكتشف من كود الموقع
    payload = {"getExpensiveMeds": query}

    try:
      response = session.post(API_URL, headers=headers, data=payload, timeout=10)

      if response.status_code == 200:
        try:
          data = response.json()
          if isinstance(data, list) and len(data) > 0:
            for drug in data:
              drug_id = drug.get("id")
              if drug_id and drug_id not in all_drugs_dict:
                all_drugs_dict[drug_id] = drug
            print(
                f"[+] بحث بـ ('{query}'): تم جلب {len(data)} دواء | إجمالي الأدوية"
                f" الفريدة = {len(all_drugs_dict)}"
            )
        except json.JSONDecodeError:
          pass
    except Exception as e:
      print(f"[!] خطأ في البحث عن '{query}': {e}")

    # توقف قصير لتجنب حظر الـ IP (Rate Limiting)
    time.sleep(0.3)

  final_drugs_list = list(all_drugs_dict.values())

  # حفظ الملف النهائي الشامل
  output_dir = "data/processed"
  os.makedirs(output_dir, exist_ok=True)
  file_path = os.path.join(output_dir, "all_dwaprices_drugs.json")

  with open(file_path, "w", encoding="utf-8") as f:
    json.dump(final_drugs_list, f, ensure_ascii=False, indent=4)

  print(f"\n[✔] تمت عملية السحب الشامل بنجاح تام!")
  print(f"[✔] إجمالي الأدوية الفريدة المستخرجة: {len(final_drugs_list)} دواء.")
  print(f"[✔] تم حفظ الملف الشامل في المسار: {file_path}")


if __name__ == "__main__":
  scrape_all_drugs()