import pickle
import re
from scipy.sparse import hstack, csr_matrix

model = pickle.load(open("model.pkl", "rb"))
vectorizer = pickle.load(open("vectorizer.pkl", "rb"))

def extract_features(text):
    link = int(bool(re.search(r"http|www|\.com", text.lower())))
    phone = int(bool(re.search(r"\d{10}", text)))
    urgency = int(any(word in text.lower() for word in ["urgent", "limited", "now", "fast"]))
    money = int(any(word in text.lower() for word in ["fee", "payment", "money", "₹"]))
    return [link, phone, urgency, money]

def predict(text):
    X_text = vectorizer.transform([text])
    X_extra = csr_matrix([extract_features(text)])
    X = hstack([X_text, X_extra])

    result = model.predict(X)[0]

    cursor.execute(
    "INSERT INTO history (text, prediction, risk) VALUES (?, ?, ?)",
    (text, "Scam" if prediction == 1 else "Real", int(prob * 100))
    )
    conn.commit()
    return "Scam" if result == 1 else "Real"

if __name__ == "__main__":
    msg = input("Enter message: ")
    print(predict(msg))