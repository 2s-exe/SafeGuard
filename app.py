# ============================================================
# app.py — Serveur Backend Flask
# Thème : Sécurité des personnes via données météo
# ============================================================

from flask import Flask, jsonify, render_template, request
from flask_cors import CORS
import sqlite3
import requests
import datetime

app = Flask(__name__)
CORS(app)

# --- Configuration ---
API_KEY = "86ab4b44c7ca02c1e006695cee92ddd9"

# Étape 1 — Géocodage : nom de ville → coordonnées GPS
GEOCODING_URL = "http://api.openweathermap.org/geo/1.0/direct"
# Étape 2 — Météo complète via One Call API 3.0
ONE_CALL_URL  = "https://api.openweathermap.org/data/3.0/onecall"

DB_FILE = "securite.db"


# ============================================================
# PARTIE 1 — BASE DE DONNÉES
# ============================================================

def init_db():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS requetes (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            ville     TEXT NOT NULL,
            pays      TEXT,
            date_heure TEXT NOT NULL,
            temperature  REAL,
            humidite     INTEGER,
            vent_ms      REAL,
            meteo_desc   TEXT,
            niveau_risque TEXT,
            statut_http  INTEGER
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS alertes (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            ville       TEXT NOT NULL,
            type_alerte TEXT NOT NULL,
            severite    TEXT NOT NULL,
            message     TEXT,
            date_heure  TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


def sauvegarder_requete(ville, pays, temp, humidite, vent, desc, risque, statut):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("""
        INSERT INTO requetes
            (ville, pays, date_heure, temperature, humidite, vent_ms, meteo_desc, niveau_risque, statut_http)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (ville, pays, now, temp, humidite, vent, desc, risque, statut))
    conn.commit()
    conn.close()


def sauvegarder_alerte(ville, type_alerte, severite, message):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("""
        INSERT INTO alertes (ville, type_alerte, severite, message, date_heure)
        VALUES (?, ?, ?, ?, ?)
    """, (ville, type_alerte, severite, message, now))
    conn.commit()
    conn.close()


# ============================================================
# PARTIE 2 — GÉOCODAGE
# ============================================================

def geocoder_ville(ville):
    """
    Convertit un nom de ville en coordonnées GPS.
    
    Exemple d'URL : http://api.openweathermap.org/geo/1.0/direct?q=Paris&limit=1&appid=CLE
    Retourne : (lat, lon, pays) ou (None, None, None) si introuvable
    """
    params = {
        "q":     ville,
        "limit": 1,
        "appid": API_KEY
    }
    try:
        reponse  = requests.get(GEOCODING_URL, params=params, timeout=5)
        resultats = reponse.json()

        if not resultats:
            return None, None, None

        premier = resultats[0]
        return premier["lat"], premier["lon"], premier.get("country", "??")

    except Exception:
        return None, None, None


# ============================================================
# PARTIE 3 — LOGIQUE DE SÉCURITÉ
# ============================================================

def analyser_risques(donnees_meteo):
    """
    Analyse les données One Call API 3.0.
    Les données actuelles sont dans donnees_meteo["current"].
    """
    alertes = []
    current    = donnees_meteo["current"]
    temp       = current["temp"]
    vent       = current["wind_speed"]
    code_meteo = current["weather"][0]["id"]

    if 200 <= code_meteo <= 232:
        alertes.append({"type": "Orage électrique", "severite": "haute",
                         "message": "Évitez les espaces ouverts et les arbres isolés"})
    if vent > 15:
        alertes.append({"type": "Vent violent",
                         "severite": "haute" if vent > 25 else "moyenne",
                         "message": f"Vents à {vent} m/s — Risque de chute d'objets"})
    if temp > 38:
        alertes.append({"type": "Canicule", "severite": "haute",
                         "message": f"{temp}°C — Hydratez-vous, évitez le soleil"})
    if temp < -10:
        alertes.append({"type": "Grand froid", "severite": "haute",
                         "message": f"{temp}°C — Couvrez-vous, risque d'hypothermie"})
    if 600 <= code_meteo <= 622:
        alertes.append({"type": "Chutes de neige", "severite": "moyenne",
                         "message": "Chaussez des équipements adaptés"})
    if code_meteo == 741:
        alertes.append({"type": "Brouillard", "severite": "faible",
                         "message": "Visibilité réduite — Conduisez prudemment"})

    if any(a["severite"] == "haute" for a in alertes):
        niveau = "danger"
    elif any(a["severite"] == "moyenne" for a in alertes):
        niveau = "vigilance"
    else:
        niveau = "sûr"

    return niveau, alertes


# ============================================================
# PARTIE 4 — ROUTES FLASK
# ============================================================

@app.route("/")
def accueil():
    return render_template("index.html")


@app.route("/api/meteo/<ville>")
def get_meteo(ville):
    """
    Flux en 2 étapes :
      1. Geocoding API  → "Paris" devient lat=48.85, lon=2.35, pays="FR"
      2. One Call API 3.0 → météo complète avec ces coordonnées
    """

    # --- Étape 1 : Géocodage ---
    lat, lon, pays = geocoder_ville(ville)

    if lat is None:
        sauvegarder_requete(ville, None, None, None, None, None, "erreur", 404)
        return jsonify({"succes": False, "erreur": f"Ville '{ville}' introuvable"}), 404

    # --- Étape 2 : One Call API 3.0 ---
    params = {
        "lat":     lat,
        "lon":     lon,
        "appid":   API_KEY,
        "units":   "metric",
        "lang":    "fr",
        "exclude": "minutely,hourly,daily,alerts"  # On garde uniquement 'current'
    }

    try:
        reponse = requests.get(ONE_CALL_URL, params=params, timeout=5)
        donnees = reponse.json()
        statut  = reponse.status_code

    except requests.exceptions.Timeout:
        return jsonify({"succes": False, "erreur": "Délai dépassé"}), 504
    except Exception as e:
        return jsonify({"succes": False, "erreur": str(e)}), 500

    if statut == 200 and "current" in donnees:
        current  = donnees["current"]
        temp     = current["temp"]
        humidite = current["humidity"]
        vent     = current["wind_speed"]
        desc     = current["weather"][0]["description"]

        niveau_risque, alertes = analyser_risques(donnees)

        sauvegarder_requete(ville, pays, temp, humidite, vent, desc, niveau_risque, 200)
        for alerte in alertes:
            sauvegarder_alerte(ville, alerte["type"], alerte["severite"], alerte["message"])

        return jsonify({
            "succes":        True,
            "ville":         ville,
            "pays":          pays,
            "temperature":   round(temp, 1),
            "humidite":      humidite,
            "vent":          vent,
            "description":   desc,
            "niveau_risque": niveau_risque,
            "alertes":       alertes
        })

    else:
        sauvegarder_requete(ville, pays, None, None, None, None, "erreur", statut)
        erreur_msg = donnees.get("message", "Erreur One Call API")
        return jsonify({"succes": False, "erreur": erreur_msg}), statut


@app.route("/api/historique")
def get_historique():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM requetes ORDER BY id DESC LIMIT 20")
    lignes = [dict(ligne) for ligne in cursor.fetchall()]
    conn.close()
    return jsonify({"succes": True, "donnees": lignes})


@app.route("/api/stats")
def get_stats():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    total = cursor.execute("SELECT COUNT(*) FROM requetes").fetchone()[0]

    niveaux = cursor.execute("""
        SELECT niveau_risque, COUNT(*) as nb FROM requetes
        WHERE niveau_risque IS NOT NULL GROUP BY niveau_risque
    """).fetchall()

    top_alertes = cursor.execute("""
        SELECT type_alerte, COUNT(*) as nb FROM alertes
        GROUP BY type_alerte ORDER BY nb DESC LIMIT 6
    """).fetchall()

    top_villes = cursor.execute("""
        SELECT ville, COUNT(*) as nb FROM requetes
        WHERE statut_http = 200 GROUP BY ville ORDER BY nb DESC LIMIT 5
    """).fetchall()

    timeline = cursor.execute("""
        SELECT DATE(date_heure) as jour, COUNT(*) as nb FROM requetes
        WHERE date_heure >= DATE('now', '-7 days')
        GROUP BY jour ORDER BY jour ASC
    """).fetchall()

    conn.close()

    return jsonify({
        "succes":      True,
        "total":       total,
        "niveaux":     [{"niveau": r[0], "nb": r[1]} for r in niveaux],
        "top_alertes": [{"type": r[0], "nb": r[1]} for r in top_alertes],
        "top_villes":  [{"ville": r[0], "nb": r[1]} for r in top_villes],
        "timeline":    [{"jour": r[0], "nb": r[1]} for r in timeline]
    })


# ============================================================
# DÉMARRAGE DU SERVEUR
# ============================================================
if __name__ == "__main__":
    init_db()
    print("✅  Base de données initialisée")
    print("🚀  Serveur démarré sur http://localhost:5000")
    print("⚠️   N'oubliez pas de configurer votre clé API OpenWeatherMap !")
    app.run(debug=True, port=5000)
