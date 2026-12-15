

from recognize import recognize_drug, get_formulary_details
# جرّب على صورة باركود ناجحة
result = recognize_drug("data/images_raw/WhatsApp Image 2026-10-15 at 1.46.17 AM.jpeg")
print("\n" + "=" * 60)
print("TEST 1: صورة فيها باركود")
print(result)

# جرّب على صورة مكتوب فيها اسم واضح (Metformin)
result2 = recognize_drug("data/images_raw/WhatsApp Image 2026-10-09 at 12.15.17 AM.jpeg")
print("\n" + "=" * 60)
print("TEST 2: صورة فيها اسم واضح")
print(result2)

# جرّب على صورة فاشلة، مع نص يدوي بديل
result3 = recognize_drug("data/images_raw/80D1.jpg", manual_text="fortamind")
print("\n" + "=" * 60)
print("TEST 3: صورة ضعيفة + كتابة يدوية")
print(result3)



from warning_flags import extract_warning_flags

f = get_formulary_details("Cyclophosphamide")
flags = extract_warning_flags(f)
print(f"\nعدد الأعلام اللي اتلاقت: {len(flags)}")
for flag in flags:
    print(f"\n{flag['label_ar']}")
    print(f"  → {flag['evidence']}")
