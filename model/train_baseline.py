import pandas as pd
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from scipy.sparse import hstack
import pickle

# Load dataset
df = pd.read_csv("../data/dataset.csv")

# -------- Feature functions --------
def has_link(text):
    return int(bool(re.search(r"http|www|\.com", text.lower())))

def has_phone(text):
    return int(bool(re.search(r"\d{10}", text)))

def has_urgency(text):
    words = ["urgent", "limited", "now", "fast"]
    return int(any(word in text.lower() for word in words))

def has_money(text):
    words = ["fee", "payment", "money", "₹"]
    return int(any(word in text.lower() for word in words))

# Apply features
df["link"] = df["text"].apply(has_link)
df["phone"] = df["text"].apply(has_phone)
df["urgency"] = df["text"].apply(has_urgency)
df["money"] = df["text"].apply(has_money)

# Text vectorization
vectorizer = TfidfVectorizer()
X_text = vectorizer.fit_transform(df["text"])

# Combine features
X_extra = df[["link", "phone", "urgency", "money"]].values
from scipy.sparse import csr_matrix
X = hstack([X_text, csr_matrix(X_extra)])

y = df["label"]

# Train model
model = LogisticRegression()
model.fit(X, y)

# Save everything
pickle.dump(model, open("model.pkl", "wb"))
pickle.dump(vectorizer, open("vectorizer.pkl", "wb"))

print("Model trained with advanced features!")