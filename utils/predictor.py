"""Prediction service — loads model once and exposes predict()."""
import os
import joblib
import numpy as np
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH   = os.path.join(BASE_DIR, "model", "disease_model.pkl")
ENCODER_PATH = os.path.join(BASE_DIR, "model", "label_encoder.pkl")

# Lazy-load singletons
_model   = None
_encoder = None

EXPLANATIONS = {
    "Common Cold":  "Your symptoms suggest a mild upper respiratory infection commonly caused by rhinoviruses.",
    "Flu":          "High fever combined with cough and fatigue are classic influenza indicators.",
    "COVID-19":     "Fever, cough, and prolonged fatigue lasting several days align with COVID-19 patterns.",
    "Malaria":      "High fever with headache and fatigue in the reported duration is characteristic of malaria.",
    "Dengue":       "Severe headache, high fever, and significant fatigue suggest dengue fever.",
    "Typhoid":      "Persistent high fever with prolonged duration and fatigue indicate likely typhoid.",
    "Migraine":     "Intense headache without significant fever or cough points to a migraine episode.",
}

RISK_MAP = {
    "Common Cold": ("Low",      "Stable"),
    "Flu":         ("Low",      "Stable"),
    "Migraine":    ("Low",      "Stable"),
    "COVID-19":    ("Moderate", "Moderate"),
    "Typhoid":     ("Moderate", "Moderate"),
    "Dengue":      ("High",     "Critical"),
    "Malaria":     ("High",     "Critical"),
}

TREATMENT_PLANS = {
    "Common Cold": [
        "Day 1: Rest completely. Stay warm and hydrated. Saline nasal drops.",
        "Day 2: Warm fluids (soup, herbal tea). OTC decongestant if needed.",
        "Day 3: Steam inhalation twice daily. Honey-lemon drink.",
        "Day 4: Gentle walks allowed. Continue hydration.",
        "Day 5: Vitamin C supplements. Monitor fever.",
        "Day 6: Light exercise. Reduce decongestant if symptom-free.",
        "Day 7: Full recovery expected. Follow up if symptoms persist.",
    ],
    "Flu": [
        "Day 1: Bed rest. Antipyretic (Paracetamol 500mg) for fever. Isolate.",
        "Day 2: Oseltamivir (Tamiflu) if prescribed. Electrolyte drinks.",
        "Day 3: Continue antiviral. Steam inhalation. Light food.",
        "Day 4: Monitor temperature 3×/day. Warm compress for body ache.",
        "Day 5: Gradual activity. Nutritious meals. Vitamin D supplement.",
        "Day 6: Reduce medication if fever-free for 24h.",
        "Day 7: Resume normal diet. Revisit doctor if cough persists.",
    ],
    "COVID-19": [
        "Day 1: Isolate immediately. Paracetamol for fever. Pulse-ox monitoring.",
        "Day 2: Vitamins C, D, Zinc supplements. Rest. Hydrate well.",
        "Day 3: Prone position breathing exercises. Track O2 levels.",
        "Day 4: Light meals. Gargle warm salt water. Continue isolation.",
        "Day 5: Monitor for breathlessness. Seek ER if O2 < 94%.",
        "Day 6: Breathing exercises 3×/day. Gradual recovery.",
        "Day 7: PCR test if symptomatic. Doctor consultation for clearance.",
    ],
    "Malaria": [
        "Day 1: Artemether-Lumefantrine (as prescribed). Bed rest. Anti-pyretic.",
        "Day 2: Continue antimalarial. High fluid intake. Avoid cold exposure.",
        "Day 3: Blood smear test if not done. Iron-rich foods.",
        "Day 4: Monitor fever patterns. Continue full course of antimalarials.",
        "Day 5: Physical rest. Nutritious diet. Avoid self-medication.",
        "Day 6: Doctor review. Blood count check.",
        "Day 7: Complete antimalarial course. Resume activity gradually.",
    ],
    "Dengue": [
        "Day 1: Hospital admission recommended. IV fluids. Platelet monitoring.",
        "Day 2: NO Aspirin or Ibuprofen. Paracetamol only. Rest.",
        "Day 3: Papaya leaf extract (natural). Daily CBC test.",
        "Day 4: Strict bed rest. Monitor for rash, bleeding gums.",
        "Day 5: Platelet transfusion if < 20,000. Electrolyte fluids.",
        "Day 6: Recovery phase. Light diet. Continue monitoring.",
        "Day 7: Follow-up platelet count. Gradual discharge if stable.",
    ],
    "Typhoid": [
        "Day 1: Start antibiotics (Azithromycin/Ciprofloxacin as prescribed). Rest.",
        "Day 2: Soft diet — khichdi, curd, boiled vegetables. Hydrate.",
        "Day 3: Continue antibiotics. Avoid spicy/oily food.",
        "Day 4: Widal test if not done. Temperature log twice daily.",
        "Day 5: Complete antibiotic course (14 days total). Light activity.",
        "Day 6: Probiotic supplement to restore gut flora.",
        "Day 7: Doctor follow-up. Blood culture if fever persists.",
    ],
    "Migraine": [
        "Day 1: Dark quiet room. Sumatriptan (if prescribed) at onset.",
        "Day 2: Cold/hot compress on forehead. Avoid triggers (light, noise).",
        "Day 3: Magnesium supplement. Caffeine (small amount) may help.",
        "Day 4: Stay hydrated. Skip screen time. Rest eyes.",
        "Day 5: Identify and log triggers in a diary.",
        "Day 6: Regular sleep schedule. Light yoga/stretching.",
        "Day 7: Neurologist consult if episodes > 4/month.",
    ],
}


def _load():
    global _model, _encoder
    if _model is None:
        if not os.path.exists(MODEL_PATH):
            raise FileNotFoundError(
                "Model not found. Run: python model/train_model.py"
            )
        _model   = joblib.load(MODEL_PATH)
        _encoder = joblib.load(ENCODER_PATH)


def predict(
    fever: int, cough: int, headache: int, fatigue: int, duration: int,
    body_ache: int = 0, chills: int = 0, nausea: int = 0,
    rash: int = 0, joint_pain: int = 0, sore_throat: int = 0,
    body_temp: float = 37.0,   # °C — default = normal body temperature
) -> dict:
    """Return prediction dict with disease, confidence, risk, explanation, treatment plan."""
    _load()

    features = np.array([[
        fever, cough, headache, fatigue,
        body_ache, chills, nausea, rash, joint_pain, sore_throat,
        duration, body_temp,
    ]])

    proba    = _model.predict_proba(features)[0]
    idx      = int(np.argmax(proba))
    disease  = _encoder.inverse_transform([idx])[0]
    confidence = round(float(proba[idx]) * 100, 1)

    risk, status = RISK_MAP.get(disease, ("Low", "Stable"))
    explanation  = EXPLANATIONS.get(disease, "Please consult a physician for detailed assessment.")
    plan         = TREATMENT_PLANS.get(disease, ["Consult a physician."] * 7)

    # All disease probabilities
    all_proba = {
        _encoder.inverse_transform([i])[0]: round(float(p) * 100, 1)
        for i, p in enumerate(proba)
    }

    return {
        "disease":      disease,
        "confidence":   confidence,
        "risk":         risk,
        "status":       status,
        "explanation":  explanation,
        "treatment":    plan,
        "all_diseases": all_proba,
    }
