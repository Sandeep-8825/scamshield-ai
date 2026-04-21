from fastapi import FastAPI
from pydantic import BaseModel
import pickle
import re
from scipy.sparse import hstack, csr_matrix
import sqlite3

# Load model
model = pickle.load(open("../model/model.pkl", "rb"))
vectorizer = pickle.load(open("../model/vectorizer.pkl", "rb"))

app = FastAPI()

conn = sqlite3.connect("scamshield.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    text TEXT,
    prediction TEXT,
    risk INTEGER
)
""")
conn.commit()

from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # allow all
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Input format
class Message(BaseModel):
    text: str

# Feature extraction
def extract_features(text):
    link = int(bool(re.search(r"http|www|\.com", text.lower())))
    phone = int(bool(re.search(r"\d{10}", text)))
    urgency = int(any(word in text.lower() for word in ["urgent", "limited", "now", "fast"]))
    money = int(any(word in text.lower() for word in ["fee", "payment", "money", "₹"]))
    return [link, phone, urgency, money]

@app.get("/")
def home():
    return {"message": "ScamShield AI API Running 🚀"}

@app.post("/predict")
def predict(msg: Message):
    text = msg.text

    X_text = vectorizer.transform([text])
    X_extra = csr_matrix([extract_features(text)])
    X = hstack([X_text, X_extra])

    prediction = model.predict(X)[0]
    prob = model.predict_proba(X)[0][1]  # scam probability

    # Explanation logic
    reasons = []

    if "http" in text or "www" in text:
        reasons.append("Contains suspicious link")

    if "₹" in text or "fee" in text or "money" in text:
        reasons.append("Mentions money/payment")

    if "urgent" in text.lower() or "now" in text.lower():
        reasons.append("Creates urgency")

    if len(reasons) == 0:
        reasons.append("No obvious scam patterns")

    # ✅ SAVE TO DATABASE (THIS WAS MISSING)
    cursor.execute(
        "INSERT INTO history (text, prediction, risk) VALUES (?, ?, ?)",
        (text, "Scam" if prediction == 1 else "Real", int(prob * 100))
    )
    conn.commit()

    return {
        "prediction": "Scam" if prediction == 1 else "Real",
        "risk_score": int(prob * 100),
        "reasons": reasons
    }
@app.get("/history")
def get_history():
    cursor.execute("SELECT * FROM history ORDER BY id DESC")
    data = cursor.fetchall()

    return [
        {
            "text": row[1],
            "prediction": row[2],
            "risk": row[3]
        }
        for row in data
    ]

@app.get("/stats")
def get_stats():
    cursor.execute("SELECT COUNT(*) FROM history")
    total = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM history WHERE prediction='Scam'")
    scam = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM history WHERE prediction='Real'")
    real = cursor.fetchone()[0]

    return {
        "total": total,
        "scam": scam,
        "real": real
    }