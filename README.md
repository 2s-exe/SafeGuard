# 🛡️ SafeGuard — Sécurité des Personnes

Projet Python/Flask pour surveiller les risques météo et sauvegarder
chaque requête dans une base de données SQLite.

---

## 📁 Structure du projet

```
safeguard/
├── app.py                  ← Serveur Flask (backend Python)
├── requirements.txt        ← Bibliothèques à installer
├── securite.db             ← Base SQLite (créée automatiquement)
└── templates/
    └── index.html          ← Page web (frontend)
```

---

## 🚀 Installation et lancement

### Étape 1 — Installer les dépendances
```bash
pip install -r requirements.txt
```

### Étape 2 — Obtenir une clé API gratuite
1. Créez un compte sur https://openweathermap.org/api
2. Copiez votre clé API gratuite
3. Ouvrez `app.py` et remplacez :
   ```python
   API_KEY = "VOTRE_CLE_API_ICI"
   ```
   par votre vraie clé.

### Étape 3 — Lancer le serveur
```bash
python app.py
```

### Étape 4 — Ouvrir le site
Ouvrez votre navigateur sur : **http://localhost:5000**

---

## 🗄️ Structure de la base de données

### Table `requetes`
| Colonne       | Type    | Description                     |
|---------------|---------|---------------------------------|
| id            | INTEGER | Identifiant auto-incrémenté     |
| ville         | TEXT    | Nom de la ville recherchée      |
| pays          | TEXT    | Code pays (FR, US, CI...)       |
| date_heure    | TEXT    | Horodatage de la requête        |
| temperature   | REAL    | Température en °C               |
| humidite      | INTEGER | Humidité en %                   |
| vent_ms       | REAL    | Vitesse du vent en m/s          |
| meteo_desc    | TEXT    | Description météo               |
| niveau_risque | TEXT    | "sûr", "vigilance" ou "danger"  |
| statut_http   | INTEGER | Code HTTP (200, 404, 500...)    |

### Table `alertes`
| Colonne     | Type | Description                         |
|-------------|------|-------------------------------------|
| id          | INT  | Identifiant auto-incrémenté         |
| ville       | TEXT | Ville concernée                     |
| type_alerte | TEXT | Ex: "Orage", "Canicule"             |
| severite    | TEXT | "haute", "moyenne" ou "faible"      |
| message     | TEXT | Message de recommandation           |
| date_heure  | TEXT | Horodatage                          |

---

## 🌐 Routes de l'API Flask

| Méthode | URL                    | Description                            |
|---------|------------------------|----------------------------------------|
| GET     | /                      | Affiche la page web                    |
| GET     | /api/meteo/<ville>     | Données météo + sécurité + sauvegarde  |
| GET     | /api/historique        | 20 dernières requêtes de la DB         |
| GET     | /api/stats             | Statistiques pour les graphiques       |
