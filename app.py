from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import sqlite3
import os
import joblib
import numpy as np
import pandas as pd
from datetime import datetime

app = Flask(__name__)
app.secret_key = "replace_with_a_strong_secret"

DB = "users.db"
MODEL_PATH = "model.pkl"

# -- simple DB helpers --
def init_db():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE,
                    password TEXT
                )''')
    conn.commit()
    conn.close()

init_db()

# -- load model placeholder --
model = None
if os.path.exists(MODEL_PATH):
    try:
        model = joblib.load(MODEL_PATH)
        print("Model loaded.")
    except Exception as e:
        print("Failed loading model:", e)
else:
    print("No model found at", MODEL_PATH)

@app.route("/")
def index():
    return redirect(url_for('login'))

@app.route("/login", methods=["GET","POST"])
def login():
    msg=""
    if request.method=="POST":
        username = request.form.get("username")
        password = request.form.get("password")
        conn = sqlite3.connect(DB)
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
        user = c.fetchone()
        conn.close()
        if user:
            session['user']=username
            return redirect(url_for('predict'))
        else:
            msg="Invalid credentials"
    return render_template("login.html", msg=msg)

@app.route("/signup", methods=["GET","POST"])
def signup():
    msg=""
    if request.method=="POST":
        username = request.form.get("username")
        password = request.form.get("password")
        conn = sqlite3.connect(DB)
        c = conn.cursor()
        try:
            c.execute("INSERT INTO users(username,password) VALUES (?,?)",(username,password))
            conn.commit()
            conn.close()
            return redirect(url_for('login'))
        except Exception as e:
            msg = "User exists or error: " + str(e)
            conn.close()
    return render_template("signup.html", msg=msg)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route("/predict", methods=["GET","POST"])
def predict():
    if 'user' not in session:
        return redirect(url_for('login'))

    # fixed lists for dropdowns (replace with dynamic data if you have)
    commodities = ["Potato","Tomato","Onion","Carrot"]
    states = ["Uttar Pradesh","Maharashtra","Karnataka"]
    districts = ["Agra","Lucknow","Pune","Chhatrapati Sambhajinagar"]
    markets = ["Agra","Sadar","Market A","Jadhavwadi"]
    varieties = ["Desi","Hybrid","Local"]

    result_rows = None
    if request.method=="POST":
        # collect inputs
        commodity = request.form.get("commodity")
        state = request.form.get("state")
        district = request.form.get("district")
        market = request.form.get("market")
        variety = request.form.get("variety")
        date_str = request.form.get("date")
        # Convert date to features as needed
        try:
            dt = datetime.strptime(date_str, "%Y-%m-%d")
        except:
            dt = datetime.today()
        # simple example feature vector: convert categories to indices (you should use same encoding as your model)
        # NOTE: update this to match your model's feature engineering
        fx = [
            commodities.index(commodity) if commodity in commodities else 0,
            states.index(state) if state in states else 0,
            districts.index(district) if district in districts else 0,
            markets.index(market) if market in markets else 0,
            varieties.index(variety) if variety in varieties else 0,
            dt.year, dt.month, dt.day
        ]
        X = np.array(fx).reshape(1,-1)
        predicted = None
        if model is not None:
            try:
                predicted = model.predict(X)
                pred_value = float(predicted[0])
            except Exception as e:
                pred_value = None
                print("Prediction error:", e)
        else:
            # placeholder rule if no model: simple synthetic formula
            pred_value = 200 + fx[0]*10 + fx[4]*5 + dt.day

        # prepare a simple results table (you can replace with multi-day predictions)
        dates = [dt.strftime("%Y-%m-%d")]
        actual_prices = ["-"] * len(dates)
        predicted_prices = [round(pred_value,2)]
        df = pd.DataFrame({
            "Date": dates,
            "Actual_Price/Quintal": actual_prices,
            "Predicted_Price/Quintal": predicted_prices
        })
        result_rows = df.to_dict(orient="records")

    return render_template("predict.html",
                           commodities=commodities,
                           states=states,
                           districts=districts,
                           markets=markets,
                           varieties=varieties,
                           results=result_rows)

# API endpoint if you want to predict via ajax/json
@app.route("/api/predict", methods=["POST"])
def api_predict():
    data = request.json
    # implement similar processing as above and return JSON
    return jsonify({"status":"ok","prediction":123.45})

if __name__ == "__main__":
    app.run(debug=True)
