# 🛡️ IDS Web App – Intrusion Detection System

[![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-2.3.x-lightgrey?logo=flask)](https://flask.palletsprojects.com/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![GitHub last commit](https://img.shields.io/github/last-commit/Cyborg001-code/ids-webapp)](https://github.com/Cyborg001-code/ids-webapp/commits/main)
[![GitHub repo size](https://img.shields.io/github/repo-size/Cyborg001-code/ids-webapp)](https://github.com/Cyborg001-code/ids-webapp)
[![GitHub stars](https://img.shields.io/github/stars/Cyborg001-code/ids-webapp?style=social)](https://github.com/Cyborg001-code/ids-webapp/stargazers)

---

## 🚀 Quick Overview

A **local, self‑contained Intrusion Detection System (IDS)** that analyzes network traffic (PCAPs or live SPAN port) to detect malicious activities using **Machine Learning**.

**Key Features:**
- 📁 **Upload PCAP files** for offline analysis  
- 🔴 **Real‑time attack detection** (DDoS, Port Scans, Brute Force)  
- 📊 **Interactive dark‑theme dashboard** with live charts  
- 📡 **Live capture** from network interfaces (SPAN port)  
- 🤖 **ML models**: Random Forest, XGBoost, Isolation Forest  
- 💾 **SQLite storage** for flows and alerts  

---

## 📸 Screenshots

| Dashboard | Alerts Table |
|:---:|:---:|
| <img src="https://via.placeholder.com/800x400?text=Dark+Dashboard+with+Charts" alt="Dashboard" width="400"> | <img src="https://via.placeholder.com/800x400?text=Alerts+Table" alt="Alerts" width="400"> |
| *Live traffic charts and attack statistics* | *Recent alerts with severity and confidence* |

---

## 🧠 How It Works

1. **Data Ingestion**: PCAP upload or live capture via `scapy`.  
2. **Flow Extraction**: Group packets into bidirectional flows (5‑tuple or destination‑only).  
3. **Feature Engineering**: Compute 12+ features (packet rate, byte rate, flags, inter‑arrival times).  
4. **Model Inference**: Pre‑trained Random Forest (tuned on CIC‑IDS2017) classifies flows as `BENIGN` or attack type.  
5. **Alerting**: Stores alerts in SQLite with severity (low/medium/high).  
6. **Dashboard**: Visualises statistics, attack timeline, and recent alerts with auto‑refresh.

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|------------|
| **Backend** | Flask (Python) |
| **ML** | Scikit‑learn, XGBoost |
| **Packet Processing** | Scapy |
| **Database** | SQLite (via SQLAlchemy) |
| **Frontend** | Bootstrap 5, Chart.js |
| **Deployment** | Docker (optional) |

---

## ⚡ Quick Start

### 1. Clone the repository
```bash
git clone https://github.com/Cyborg001-code/ids-webapp.git
cd ids-webapp

2. Create and activate a virtual environment
bash
python -m venv venv
source venv/bin/activate      # Linux/Mac
# or
venv\Scripts\activate          # Windows
3. Install dependencies
bash
pip install -r requirements.txt
4. Run the application
bash
python run.py
5. Open your browser
text
http://127.0.0.1:5000/dashboard/
🧪 Testing the System
Upload a PCAP
Go to /upload/ and select a PCAP file.

The system extracts flows, runs predictions, and displays results.

Live Capture
Click "Start" on the dashboard to capture live traffic from your network interface.

Alerts appear in real‑time.

Synthetic Attack PCAP
You can generate a test PCAP with:

bash
python generate_attack_pcap.py   # creates attack.pcap
Then upload it – you should see DDoS alerts.

📊 Model Performance
Model	Accuracy	Macro F1	AUC‑ROC
Random Forest (tuned)	99.54%	0.9954	–
XGBoost	99.40%	0.9940	–
Isolation Forest	51.47%	0.3689	0.8017
Trained on CIC‑IDS2017 flow dataset (225k samples).

🗂️ Project Structure
text
ids-webapp/
├── app/
│   ├── routes/          # Flask blueprints (upload, live, dashboard)
│   ├── services/        # Core logic (flow extraction, inference, alerting)
│   ├── models/          # SQLAlchemy models
│   ├── ml/              # Training scripts and feature alignment
│   ├── templates/       # HTML templates (dark dashboard)
│   └── static/          # CSS/JS (if any)
├── data/
│   ├── models/          # Pre‑trained models and scaler
│   ├── uploads/         # Uploaded PCAPs
│   └── ids.db           # SQLite database
├── logs/                # Rotating log files
├── docker/              # Dockerfile & docker‑compose (optional)
├── requirements.txt
├── run.py
└── README.md
🤝 Contributing
Contributions are welcome! Please open an issue or submit a pull request.

Fork the repository.

Create a feature branch.

Commit your changes.

Push and open a PR.

📜 License
This project is licensed under the MIT License – see the LICENSE file for details.

🙌 Acknowledgements
CIC‑IDS2017 Dataset – University of New Brunswick.

Scapy – Packet manipulation library.

Chart.js – Beautiful charts.

📞 Contact
Author: Cyborg001-code

GitHub: Cyborg001-code

Project Link: https://github.com/Cyborg001-code/ids-webapp

⭐ Show Your Support
Give a ⭐ if this project helped you!