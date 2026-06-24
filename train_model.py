# train_model.py
# ----------------------------------------------------------
# This script:
#   1. Reads the CSV dataset
#   2. Converts text (crop names) to numbers
#   3. Trains a Linear Regression model
#   4. Saves the model so Flask can use it
# Run this ONCE before starting app.py
# ----------------------------------------------------------

import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error
import pickle
import os

# ── 1. Load data ──────────────────────────────────────────
df = pd.read_csv('data/crop_prices.csv')
print("Dataset loaded. Shape:", df.shape)
print(df.head())

# ── 2. Encode crop names (text → number) ──────────────────
# ML models only understand numbers, not strings like "Rice"
# LabelEncoder converts: Rice→0, Maize→1, Chilli→2, etc.
le = LabelEncoder()
df['crop_code'] = le.fit_transform(df['crop'])

# ── 3. Choose features (inputs) and target (output) ───────
# Features = columns we give to the model
# Target   = column we want the model to predict
features = ['crop_code', 'month', 'season', 'rainfall']
target   = 'modal_price'

X = df[features]   # inputs
y = df[target]     # output we want to predict

# ── 4. Split: 80% for training, 20% for testing ───────────
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

# ── 5. Create and train the model ─────────────────────────
model = LinearRegression()
model.fit(X_train, y_train)

# ── 6. Check accuracy ─────────────────────────────────────
predictions = model.predict(X_test)
error = mean_absolute_error(y_test, predictions)
print(f"\nModel trained!")
print(f"Average prediction error: ₹{error:.0f} per quintal")

# ── 7. Save model and encoder to disk ─────────────────────
# We save them so app.py can load and use them
os.makedirs('model', exist_ok=True)

with open('model/model.pkl', 'wb') as f:
    pickle.dump(model, f)

with open('model/encoder.pkl', 'wb') as f:
    pickle.dump(le, f)

print("\nSaved: model/model.pkl")
print("Saved: model/encoder.pkl")
print("\nDone! Now run: python app.py")
