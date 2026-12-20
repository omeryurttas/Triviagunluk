import os
import json
from datetime import datetime, timedelta, timezone
import firebase_admin
from firebase_admin import credentials, firestore
from google import genai
from google.genai import types

# 1. Türkiye saatine göre saatlik dönem anahtarını hesapla
tr_tz = timezone(timedelta(hours=3))
now_tr = datetime.now(tr_tz)
period_key = now_tr.strftime("%Y-%m-%d_%H")
print(f"Hedef saatlik dönem: {period_key}")

# 2. Firebase bağlantısı
service_account_info = json.loads(os.environ["FIREBASE_SERVICE_ACCOUNT"])
cred = credentials.Certificate(service_account_info)
firebase_admin.initialize_app(cred)
db = firestore.client()

# 3. Gemini ile 10 orta seviye Türkçe soru üret
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

prompt = f"""
Bana 10 adet ORTA SEVİYE Türkçe genel kültür bilgi yarışması sorusu üret.
(Şu anki oturum kodu: {period_key}, önceki sorulardan farklı ve özgün sorular seçmeye çalış.)
Konular karışık olsun: tarih, coğrafya, bilim, edebiyat, sanat, spor, sinema, teknoloji.
Her sorunun 4 şıkkı (options) olsun ve sadece 1 doğru cevabı olsun.
"correct" alanı doğru şıkkın 0, 1, 2 veya 3 olarak index numarası olsun.

Sadece aşağıdaki JSON formatında yanıt ver, başka hiçbir açıklama ekleme:
[
  {{
    "question": "Soru metni?",
    "options": ["Şık A", "Şık B", "Şık C", "Şık D"],
    "correct": 0
  }}
]
"""

response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents=prompt,
    config=types.GenerateContentConfig(
        response_mime_type="application/json",
        temperature=0.9
    )
)

questions = json.loads(response.text)

if not isinstance(questions, list) or len(questions) != 10:
    raise ValueError(f"Beklenen 10 soru yerine {len(questions)} geldi.")

# 4. Firebase'e kaydet
doc_ref = db.collection("daily_questions").document(period_key)
doc_ref.set({
    "questions": questions,
    "createdAt": firestore.SERVER_TIMESTAMP,
    "source": "gemini-auto-hourly"
})

print(f"{period_key} için 10 yeni soru başarıyla Firebase'e kaydedildi!")
