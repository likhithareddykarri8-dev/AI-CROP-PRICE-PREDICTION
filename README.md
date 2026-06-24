# Crop Price Prediction — BTech Mini Project

## Folder Structure
```
crop-prediction/
├── data/
│   └── crop_prices.csv     ← dataset (40 rows)
├── model/
│   ├── model.pkl           ← saved ML model  (created after training)
│   └── encoder.pkl         ← saved encoder   (created after training)
├── templates/
│   └── index.html          ← frontend page
├── static/
│   ├── style.css
│   └── script.js
├── train_model.py          ← run this FIRST
├── app.py                  ← run this SECOND
└── requirements.txt
```

## How to Run

```bash
# Step 1 — Install libraries
pip install -r requirements.txt

# Step 2 — Train the model (only once)
python train_model.py

# Step 3 — Start Flask server
python app.py

# Step 4 — Open browser
# Go to: http://localhost:5000
```

## Features
- Predict crop price using Linear Regression
- Sell / Store suggestion based on predicted vs current price
- Profit estimation
- Telugu voice output (gTTS)
- User login and registration
- Saved prediction history per user

## Dataset Columns
| Column | Meaning |
|--------|---------|
| crop | Crop name |
| month | Month number (1–12) |
| season | 1=Rabi, 2=Kharif, 3=Winter |
| rainfall | Rainfall in mm |
| modal_price | Actual mandi price ₹/quintal (target to predict) |

## API Endpoints
| Route | Method | Purpose |
|-------|--------|---------|
| `/` | GET | Serves the HTML page |
| `/login` | GET/POST | Login page for users |
| `/register` | GET/POST | Registration page for new users |
| `/history` | GET | Shows saved predictions for the logged-in user |
| `/predict` | POST | Returns predicted price + advice |
| `/voice` | POST | Returns Telugu audio (base64 mp3) |
