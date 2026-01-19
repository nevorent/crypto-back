# SecureDoc: High-Assurance Document Exchange

**SecureDoc** is a Python FastAPI application designed for the secure exchange, signing, and verification of sensitive documents. It simulates a high-security environment (legal/military/finance) where data integrity, non-repudiation, and confidentiality are paramount.

## 🛡️ Security Architecture

The system is architected into four distinct security zones:

### Zone 0: Identity (PKI & Auth)
* **Zero-Retention Key Generation:** The server generates RSA Key Pairs (2048/4096-bit). The Private Key is delivered to the user immediately and **never stored** on the server.
* **Certificate Authority:** The server acts as an internal CA, storing only X.509 Public Certificates.
* **Key Validation:** Strict mathematical validation ($N, e$) ensures uploaded private keys match the user's active certificate before signing.

### Zone 1: Artifacts (Data at Rest)
* **Application-Level Encryption:** All documents are encrypted **before** database insertion using **AES-256-GCM** (Galois/Counter Mode).
* **Memory Hygiene:** Private keys are explicitly wiped from memory after use.
* **Strict Typing:** Pydantic DTOs prevent accidental leakage of internal models (e.g., password hashes).

### Zone 2: Transport (Secure Chat)
* **WebSockets:** Real-time document exchange.
* **Access Control:** Only the designated receiver and the sender can download the binary content of exchanged documents.

### Zone 3: Verification (The Trust Layer)
* **Mathematical Rigor:** Signatures are verified using $S^e \equiv H(M) \pmod N$.
* **Historical Validity:** Verification logic fetches the *specific* certificate used at the time of signing, allowing documents signed by now-revoked keys to remain valid (Non-Repudiation).

---

## 🏗️ Technical Stack

* **Framework:** FastAPI (Python 3.10+)
* **Database:** PostgreSQL (Async via `asyncpg` + SQLAlchemy 2.0)
* **Cryptography:** `cryptography` (Hazmat primitives)
* **Concurrency:** `asyncio` with ThreadPoolExecutor for CPU-bound crypto operations

---

## 🚀 Installation & Setup

### 1. Prerequisites
* Python 3.10 or higher
* PostgreSQL running locally or in Docker

### 2. Clone & Install
```bash
git clone [https://github.com/nevorent/crypto-back.git](https://github.com/nevorent/crypto-back.git)
cd crypto-back
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Environment Configuration
Create a `.env` file in the root directory. You must generate a secure 32-byte hex key for the storage encryption.

```bash
# Generate a master key
openssl rand -hex 32
```

`.env` Example:
```TOML
PROJECT_NAME="SecureDoc Production"
API_V1_STR="/api/v1"

# Database
POSTGRES_SERVER=localhost
POSTGRES_USER=postgres
POSTGRES_PASSWORD=yourpassword
POSTGRES_DB=securedoc_db
POSTGRES_PORT=5432

# Security
SECRET_KEY=CHANGE_THIS_TO_A_SECURE_RANDOM_STRING
ACCESS_TOKEN_EXPIRE_MINUTES=30
ALGORITHM=HS256

# Storage Encryption
# Paste the output of 'openssl rand -hex 32' here:
STORAGE_MASTER_KEY=e8f9a0...32_bytes_of_hex...
```

### 4. Database Migrations

We use **Alembic** for schema management.

```bash
# Apply migrations to create tables
alembic upgrade head
```

### 5. Run the Application

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

## 📖 API Documentation

### Key Endpoints
* `POST /auth/register`: Create account & generate PKI identity.
* `POST /documents/upload`: Upload PDF (AES-Encrypted automatically).
* `POST /documents/{id}/sign`: Upload Private Key to digitally sign a document.
* `GET /documents/{id}/verify/{user_id}`: verify specific signature.
* `WS /ws/`: Real-time notifications (Requires Auth Token).

---

## 🧪 Testing & Validation

### Signature Verification Flow
1.  **Register** User A and User B.
2.  **Upload** a PDF as User A.
3.  **Sign** the PDF using the `private_key.pem` returned during registration.
4.  **Send** the document to User B via Chat (`/messages/send`).
5.  **Verify** the signature via `GET /documents/{id}/verify/{user_a_id}`.

### Identity Rotation Flow
1.  User A calls `/users/me/pki/regenerate`.
2.  Old Certificate is marked `is_revoked=True`.
3.  **Old Documents:** Verification remains `VALID` (checks historical cert).
4.  **New Documents:** Must be signed with the **NEW** Private Key.

---

## 📂 Project Structure

```text
app/
├── api/            # Routes (Controllers)
├── core/           # Config, Security, Concurrency
├── db/             # Database Session & Base Models
├── models/         # SQLAlchemy Models (User, Document, Cert)
├── repositories/   # Data Access Layer (Strict separation)
├── schemas/        # Pydantic DTOs (Input/Output contracts)
├── services/       # Business Logic (Crypto, Auth, Validation)
└── main.py         # App Entrypoint
```