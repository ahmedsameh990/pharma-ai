import json
import os
import requests

# رابط الـ API الفعلي الذي اكتشفناه من الـ Network
API_URL = "https://www.rosheta.com/ar/ajax/?type=get_word_link"

# إعداد الـ Headers لإخبار السيرفر بأن الطلب آمن وصادر من متصفح حقيقي
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "X-Requested-With": "XMLHttpRequest", # هامة جداً لطلبات الـ AJAX
    "Referer": "https://www.rosheta.com/ar/"
}

# (اختياري): إذا كان طلب الـ POST يحتاج إلى بيانات مرسلة مثل كلمة بحث أو بارامترات معينة
# يمكنك وضعها هنا داخل الـ Payload (Form Data)
PAYLOAD = {
    # مثلاً لو طلب كلمة بحث معينة: "search": "Panadol"
}

def fetch_and_save_data():
    print("[*] جاري إرسال طلب POST إلى سيرفر روشتة وسحب البيانات الفعلية...")
    
    try:
        # استخدام requests.post بدلاً من get لأن الطلب من نوع POST
        response = requests.post(API_URL, headers=HEADERS, data=PAYLOAD, timeout=10)
        
        if response.status_code == 200:
            # تحويل الاستجابة إلى كود JSON قابل للقراءة
            json_data = response.json()
            
            # استخراج مصفوفة البيانات الأساسية الموجودة تحت المفتاح "data"
            items_list = json_data.get("data", [])
            
            # تحديد مسار حفظ الملف محلياً على جهازك
            output_dir = "data/processed"
            os.makedirs(output_dir, exist_ok=True)
            file_path = os.path.join(output_dir, "rosheta_scraped_data.json")
            
            # حفظ البيانات بصيغة JSON لتظل مخزنة على جهازك للأبد
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(items_list, f, ensure_ascii=False, indent=4)
                
            print(f"[✔] تم بنجاح سحب وحفظ عدد {len(items_list)} عنصر محلياً في المسار: {file_path}")
            
        else:
            print(f"[!] فشل الاتصال. رمز الاستجابة (Status Code): {response.status_code}")
            
    except Exception as e:
        print(f"[!] حدث خطأ أثناء تنفيذ الطلب: {e}")

if __name__ == "__main__":
    fetch_and_save_data()