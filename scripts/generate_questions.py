import os
import json
from datetime import datetime, timedelta, timezone

import firebase_admin
from firebase_admin import credentials, firestore
from google import genai
from google.genai import types

# 1. Firebase Bağlantısı
firebase_key = os.environ.get("FIREBASE_SERVICE_ACCOUNT")
if not firebase_key:
    raise ValueError("FIREBASE_SERVICE_ACCOUNT ortam değişkeni bulunamadı!")

cred_dict = json.loads(firebase_key)
cred = credentials.Certificate(cred_dict)
if not firebase_admin._apps:
    firebase_admin.initialize_app(cred)
db = firestore.client()

# 2. Gemini API Bağlantısı
gemini_api_key = os.environ.get("GEMINI_API_KEY")
if not gemini_api_key:
    raise ValueError("GEMINI_API_KEY ortam değişkeni bulunamadı!")

client = genai.Client(api_key=gemini_api_key)

# 3. Güncel Tarih ve Saat (Türkiye Saati - UTC+3)
tr_tz = timezone(timedelta(hours=3))
now = datetime.now(tr_tz)
current_time_str = now.strftime("%d.%m.%Y %H:%M")

# 4. Yeni Sorular Üretimi
prompt = f"""
Sen Türkiye'deki genel kültür, tarih, bilim, coğrafya ve güncel olaylar konusunda uzman bir yarışma sorusu yazarısın.
Şu anki tarih ve saat: {current_time_str}

Lütfen birbirinden tamamen farklı, zorluk derecesi kolaydan zora doğru değişen 10 adet çoktan seçmeli Türkçe soru üret.
Soruların güncel, özgün ve daha önce sık sorulmamış olmasına dikkat et.

Çıktıyı SADECE aşağıdaki JSON formatında ver:
[
  {{
    "question": "Soru metni",
    "options": ["A şıkkı", "B şıkkı", "C şıkkı", "D şıkkı"],
    "correct": 0
  }}
]
(Not: "correct" alanı doğru şıkkın 0 tabanlı indeksidir: 0=A, 1=B, 2=C, 3=D)
"""

response = client.models.generate_content(
    model="gemini-3.5-flash",
    contents=prompt,
    config=types.GenerateContentConfig(
        response_mime_type="application/json",
        temperature=0.9,
    ),
)

questions = json.loads(response.text)

# 5. Firestore'daki Eski Belgeleri Temizle ve Yenilerini Yaz
collection_ref = db.collection("daily_questions")

# Eski tüm belgeleri sil
docs = collection_ref.stream()
for doc in docs:
    doc.reference.delete()

# Yeni soruları sabit "current" dokümanına kaydet
doc_id = "current"
collection_ref.document(doc_id).set({
    "questions": questions,
    "updated_at": firestore.SERVER_TIMESTAMP,
    "created_at_str": current_time_str,
})

print(f"{len(questions)} adet yeni soru başarıyla güncellendi ({current_time_str}).")
