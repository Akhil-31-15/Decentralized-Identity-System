# Decentralized Intelligent Identity Verification System (DIIVS)

<div align="center">
  <h3>A production-ready platform combining AI-powered verification, blockchain ledger integration, and a futuristic dark dashboard UI.</h3>
</div>

---

## 🌟 Overview

The **Decentralized Intelligent Identity Verification System (DIIVS)** is an advanced web application designed to securely and intelligently verify user identities. By leveraging Artificial Intelligence for fraud detection and risk assessment, coupled with a simulated blockchain for tamper-proof record keeping, DIIVS provides a robust, transparent, and highly secure identity management solution.

The platform features a premium, modern "glassmorphism" interface with live metrics, data visualization, and a seamless user experience.

### 🧠 Core Mechanics
- **AI-Powered Analysis**: Uploaded identities are processed through an AI pipeline that detects potential duplicates, assesses risk factors, and generates a confidence score based on data quality and formatting.
- **Tamper-Proof Blockchain Ledger**: Every successful or attempted verification is permanently recorded in a localized blockchain. Each record is cryptographically secured using SHA-256 hashing, ensuring that historical data cannot be altered without breaking the chain.
- **Real-Time Dashboard**: A responsive, dark-themed command center visualizes system health, risk distributions, and recent network activity using dynamic charts and live KPI counters.

---

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- Git

### Installation

1. **Clone the repository** (if you haven't already):
   ```bash
   git clone <your-repository-url>
   cd Decentralized Intelligent Identity Verification
   ```

2. **Create and activate a virtual environment**:
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application**:
   ```bash
   python app.py
   ```

5. **Access the platform**:
   Open your browser and navigate to **http://127.0.0.1:5000**

---

## 🗂️ Project Architecture

```
├── app.py                         # Application factory & entry point
├── config.py                      # Core configuration settings
├── requirements.txt               # Python dependencies
├── modules/
│   ├── models.py                  # SQLAlchemy database models
│   ├── database.py                # Database initialization & seed data
│   ├── services/
│   │   ├── ai_service.py          # AI logic (Duplicate check, scoring, risk)
│   │   ├── blockchain_service.py  # Blockchain and Block mechanics
│   │   └── hash_service.py        # Cryptographic SHA-256 hashing
│   └── routes/
│       ├── api.py                 # RESTful API endpoints
│       └── views.py               # Front-end HTML rendering
├── templates/                     # Jinja2 HTML templates (Dashboard, Forms, Explorer)
└── static/                        # CSS, JavaScript, and user uploads
```

---

## 🔌 REST API Endpoints

| Method | Endpoint                     | Description                          |
|--------|------------------------------|--------------------------------------|
| POST   | `/api/register`              | Process a new identity verification  |
| GET    | `/api/stats`                 | Retrieve dashboard KPIs              |
| GET    | `/api/verifications`         | Fetch paginated verification records |
| GET    | `/api/blockchain`            | Retrieve the entire blockchain ledger|
| GET    | `/api/blockchain/validate`   | Verify cryptographic chain integrity |
| GET    | `/api/verify/<id_number>`    | Look up a specific identity by ID    |

---

## 🎨 UI & Design Features
- **Dark Futuristic Aesthetic**: Premium deep-space themes with neon accents and frosted glass effects.
- **Dynamic Visualizations**: Integration of Chart.js for real-time risk distribution and confidence metrics.
- **Micro-interactions**: Smooth transitions, loading animations, and an intuitive drag-and-drop file upload interface.
- **Block Explorer**: A dedicated interface to inspect the underlying blockchain structure and verify block hashes.

---

## ⚙️ Configuration

System parameters can be adjusted in `config.py`:
- `CONFIDENCE_HIGH`, `CONFIDENCE_MEDIUM`, `CONFIDENCE_LOW` — Thresholds for risk categorization.
- `UPLOAD_FOLDER` — Directory path for securely storing uploaded document images.
- `SQLALCHEMY_DATABASE_URI` — SQLite database connection string.

---

## 🛡️ Security Note
This project uses a simulated blockchain and local file storage. It is intended for educational, portfolio, and demonstration purposes. In a true production environment deployed to the public web, cloud storage (like AWS S3) and a distributed ledger network would replace local counterparts.
