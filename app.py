from flask import Flask, request, jsonify, render_template
import pickle
import numpy as np
import io
import base64
from datetime import datetime
from functools import wraps
from gtts import gTTS
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from flask import session, redirect, url_for

app = Flask(__name__)
app.secret_key = "crop_prediction_secret_key"

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///crop.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# --------------------------------------------------
# Load Model and Encoder
# --------------------------------------------------
try:
    with open('model/model.pkl', 'rb') as f:
        model = pickle.load(f)

    with open('model/encoder.pkl', 'rb') as f:
        le = pickle.load(f)

    KNOWN_CROPS = list(le.classes_)

except Exception as e:
    print("Error loading model files:", e)
    model = None
    le = None
    KNOWN_CROPS = []

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)


class Prediction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    crop = db.Column(db.String(100), nullable=False)
    month = db.Column(db.Integer, nullable=False)
    season = db.Column(db.Integer, nullable=False)
    rainfall = db.Column(db.Float, nullable=False)
    current_price = db.Column(db.Float, nullable=False)
    quantity = db.Column(db.Float, nullable=False)
    cost = db.Column(db.Float, nullable=False)
    predicted_price = db.Column(db.Float, nullable=False)
    suggestion = db.Column(db.String(20), nullable=False)
    reason = db.Column(db.String(255), nullable=False)
    revenue = db.Column(db.Float, nullable=False)
    total_cost = db.Column(db.Float, nullable=False)
    profit = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)


with app.app_context():
    db.create_all()


def get_current_user():
    user_id = session.get('user_id')
    if not user_id:
        return None
    return db.session.get(User, user_id)


def login_required(view_func):
    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        if not session.get('user_id'):
            return redirect(url_for('login', next=request.path))
        return view_func(*args, **kwargs)

    return wrapped_view


@app.context_processor
def inject_current_user():
    return {'current_user': get_current_user()}
# --------------------------------------------------
# Home Page
# --------------------------------------------------
@app.route('/')
def home():
    return render_template('index.html', crops=KNOWN_CROPS)


@app.route('/register', methods=['GET', 'POST'])
def register():
    if session.get('user_id'):
        return redirect(url_for('home'))

    error = None

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        if not username or not password:
            error = 'Username and password are required.'
        elif User.query.filter_by(username=username).first():
            error = 'Username already exists.'
        else:
            user = User(
                username=username,
                password=generate_password_hash(password)
            )
            db.session.add(user)
            db.session.commit()
            session['user_id'] = user.id
            session['username'] = user.username
            return redirect(url_for('home'))

    return render_template('auth.html', mode='register', error=error)


@app.route('/login', methods=['GET', 'POST'])
def login():
    if session.get('user_id'):
        return redirect(url_for('home'))

    error = None

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        user = User.query.filter_by(username=username).first()

        if not user or not check_password_hash(user.password, password):
            error = 'Invalid username or password.'
        else:
            session['user_id'] = user.id
            session['username'] = user.username
            next_page = request.args.get('next') or url_for('home')
            return redirect(next_page)

    return render_template('auth.html', mode='login', error=error)


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))


@app.route('/history')
@login_required
def history():
    user = get_current_user()
    records = Prediction.query.filter_by(user_id=user.id).order_by(Prediction.created_at.desc()).all()
    return render_template('history.html', records=records)

# --------------------------------------------------
# Prediction Route
# --------------------------------------------------
@app.route('/predict', methods=['POST'])
def predict():
    try:
        if model is None or le is None:
            return jsonify({
                "error": "Model files not loaded properly."
            }), 500

        data = request.get_json()

        if not data:
            return jsonify({
                "error": "No JSON data received."
            }), 400

        crop = data.get('crop')

        if crop not in KNOWN_CROPS:
            return jsonify({
                "error": f"Invalid crop. Choose from {KNOWN_CROPS}"
            }), 400

        month = int(data.get('month', 1))
        season = int(data.get('season', 1))
        rainfall = float(data.get('rainfall', 0))
        current_price = float(data.get('current_price', 0))
        quantity = float(data.get('quantity', 0))
        cost = float(data.get('cost', 0))

        # Encode crop
        crop_code = le.transform([crop])[0]

        # Features
        X = np.array([
            [crop_code, month, season, rainfall]
        ])

        # Prediction
        predicted = float(model.predict(X)[0])
        predicted = max(predicted, 100)

        # Sell / Store Logic
        if current_price > 0:
            diff_pct = ((predicted - current_price) / current_price) * 100
        else:
            diff_pct = 0

        if diff_pct > 5:
            suggestion = "STORE"
            reason = (
                f"Price expected to rise by "
                f"{diff_pct:.1f}%. Wait for a better rate."
            )

        elif diff_pct < -5:
            suggestion = "SELL NOW"
            reason = (
                f"Price may fall by "
                f"{abs(diff_pct):.1f}%. Better to sell immediately."
            )

        else:
            suggestion = "SELL NOW"
            reason = (
                "Price is stable. Selling now is a safe choice."
            )

        # Profit Calculation
        revenue = predicted * quantity
        total_cost = cost * quantity
        profit = revenue - total_cost

        current_user = get_current_user()

        if current_user:
            history_item = Prediction(
                user_id=current_user.id,
                crop=crop,
                month=month,
                season=season,
                rainfall=rainfall,
                current_price=current_price,
                quantity=quantity,
                cost=cost,
                predicted_price=predicted,
                suggestion=suggestion,
                reason=reason,
                revenue=revenue,
                total_cost=total_cost,
                profit=profit,
            )
            db.session.add(history_item)
            db.session.commit()

        return jsonify({
            "predicted_price": round(predicted, 2),
            "suggestion": suggestion,
            "reason": reason,
            "revenue": round(revenue, 2),
            "total_cost": round(total_cost, 2),
            "profit": round(profit, 2),
            "saved": bool(current_user)
        })

    except Exception as e:
        return jsonify({
            "error": str(e)
        }), 500

# --------------------------------------------------
# Telugu Voice Route
# --------------------------------------------------
@app.route('/voice', methods=['POST'])
def voice():
    try:
        data = request.get_json()

        if not data:
            return jsonify({
                "error": "No text provided"
            }), 400

        text = data.get('text', '').strip()

        if not text:
            return jsonify({
                "error": "Text cannot be empty"
            }), 400

        tts = gTTS(text=text, lang='te')

        buffer = io.BytesIO()
        tts.write_to_fp(buffer)

        buffer.seek(0)

        audio_b64 = base64.b64encode(
            buffer.read()
        ).decode('utf-8')

        return jsonify({
            "audio": audio_b64
        })

    except Exception as e:
        return jsonify({
            "error": str(e)
        }), 500

# --------------------------------------------------
# Run App
# --------------------------------------------------
if __name__ == '__main__':
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True
    )
