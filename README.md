# 🏥 MediNova AI — Healthcare Management System

AI-powered full-stack healthcare management web application with disease prediction, treatment planning, billing, analytics, and secure admin access.

---

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Train the ML Model

```bash
python model/train_model.py
```

### 3. Run the Application

```bash
python app.py
```

Visit: **http://127.0.0.1:5000**

---

## 🔐 Admin Credentials

| Field    | Value      |
|----------|------------|
| Username | `admin`    |
| Password | `admin123` |

> Credentials are stored hashed with Werkzeug in `config.py`. Change `ADMIN_PASSWORD_HASH` before production use.

---

## 📁 Project Structure

```
MediNova AI/
├── app.py                   # Flask application (all routes)
├── config.py                # Admin credentials, billing defaults, settings
├── requirements.txt         # Python dependencies
├── settings.json            # Runtime settings (auto-created, editable via Settings UI)
├── patients.xlsx            # Excel patient database (auto-created)
│
├── dataset/
│   └── diseases.csv         # Synthetic training dataset (840 rows, 7 diseases)
│
├── model/
│   ├── train_model.py       # ML training script
│   ├── disease_model.pkl    # Trained Random Forest model
│   └── label_encoder.pkl    # Label encoder for disease classes
│
├── utils/
│   ├── predictor.py         # ML prediction service + treatment plans
│   ├── pdf_generator.py     # ReportLab PDF report generator
│   ├── excel_handler.py     # openpyxl Excel integration
│   └── patient_utils.py     # RegID, JSON save/load, billing, settings
│
├── templates/
│   ├── base.html            # Base layout (navbar, footer, dark mode)
│   ├── landing.html         # Landing page (3 option cards)
│   ├── login.html           # Admin login
│   ├── forgot_password.html # Demo password reset
│   ├── new_patient.html     # Patient registration + symptom form
│   ├── existing_patient.html# Search by RegID
│   ├── patient_dashboard.html # Diagnosis + treatment + billing
│   ├── admin_dashboard.html # Admin panel with patient table
│   ├── analytics.html       # Chart.js revenue analytics
│   ├── settings.html        # Fee and theme settings
│   ├── privacy.html         # Privacy policy
│   └── 404.html             # Error page
│
├── static/
│   ├── css/style.css        # Neumorphism + glassmorphism design system
│   └── js/main.js           # Dark mode, animations, form UX
│
└── patient_records/         # Individual JSON file per patient
```

---

## 🌐 Pages & Routes

| Route | Description |
|---|---|
| `/` | Landing page — 3 access options |
| `/new-patient` | Register + AI diagnosis form |
| `/existing-patient` | Search records by RegID |
| `/patient/<reg_id>` | Patient dashboard |
| `/patient/<reg_id>/report` | Download PDF report |
| `/login` | Admin login |
| `/logout` | Admin logout |
| `/forgot-password` | Demo password reset |
| `/admin` | Admin dashboard |
| `/admin/analytics` | Revenue analytics |
| `/admin/settings` | System settings |
| `/admin/export` | Download patients.xlsx |
| `/api/chart-data` | Chart.js JSON API |
| `/privacy` | Privacy policy |

---

## 🤖 ML Model

- **Algorithm**: Random Forest Classifier (200 trees, max depth 10)
- **Features**: Fever, Cough, Headache, Fatigue (binary), Duration (days)
- **Diseases**: Common Cold, Flu, COVID-19, Malaria, Dengue, Typhoid, Migraine
- **Dataset**: 840 synthetic samples (120 per disease)
- **Output**: Disease name, confidence %, risk level, 7-day treatment plan

### Risk Mapping

| Disease | Risk | Status |
|---|---|---|
| Common Cold, Flu, Migraine | Low | Stable |
| COVID-19, Typhoid | Moderate | Moderate |
| Dengue, Malaria | High | Critical |

---

## 🆔 Register ID Format

```
PAT + YYYYMMDD + HHMMSS  (India time — Asia/Kolkata)
Example: PAT20260414114523
```

---

## 📄 PDF Reports

Generated with **ReportLab** — includes:
- Patient information table
- Reported symptoms
- AI diagnosis + confidence bar
- Clinical explanation note
- 7-day treatment plan (color-coded per day)
- Billing summary

---

## 💳 Billing

Configurable via Admin → Settings:
- **Consultation Fee**: default ₹500
- **Medicine Cost**: default ₹250
- **Total**: auto-calculated per patient

---

## 📊 Analytics (Chart.js)

- **Line Chart**: Revenue trends over time
- **Bar Chart**: Daily earnings
- **Doughnut Chart**: Disease distribution
- **Views**: Daily / Weekly / Monthly toggle
- **Summary**: Total, average, peak revenue

---

## 🎨 UI Design

- **Theme**: White neumorphism with soft shadows
- **Glassmorphism**: Navbar, panels with `backdrop-filter`
- **Dark Mode**: Toggle button, persisted in `localStorage`
- **Animations**: Fade-in on scroll, counter animations, confidence bar
- **Responsive**: Sidebar collapses on mobile

---

## ⚙️ Configuration (`config.py`)

```python
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD_HASH = generate_password_hash("admin123")  # Change this!
DEFAULT_CONSULTATION_FEE = 500.0
DEFAULT_MEDICINE_COST = 250.0
HIGH_RISK_CONFIDENCE = 80.0  # Alert threshold
```

---

## ⚠️ Disclaimer

> This system is for **educational and demo purposes only**. It is not a certified medical device. Do not use for actual clinical diagnosis or treatment in a real healthcare setting.
