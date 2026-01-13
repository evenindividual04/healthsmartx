# HealthSmart

A trust-critical healthcare platform with consent-driven access control, immutable audit ledger, and zero-knowledge proof age verification.

![Python](https://img.shields.io/badge/Python-3.12-blue)
![Next.js](https://img.shields.io/badge/Next.js-16-black)
![License](https://img.shields.io/badge/License-MIT-green)

## Features

### 🔐 Consent-Driven Access Control
- No data access without explicit patient authorization
- Time-bound, scope-restricted permissions
- Instant consent revocation

### 📋 Immutable Audit Ledger
- Hash-chained event log (append-only)
- Every access attempt is logged and verifiable
- Tamper-evident design with cryptographic integrity

### 🌍 Region-Aware Data Routing
- Deterministic patient-to-region mapping
- Data residency compliance built-in
- Supports multi-region deployments

### 🔏 Zero-Knowledge Proof Age Verification
- Prove age ≥ 18 without revealing date of birth
- Schnorr-style proof of knowledge
- Client-side proof generation (DOB never leaves device)

## Tech Stack

**Backend:**
- Python 3.12 + FastAPI
- SQLAlchemy ORM with SQLite (PostgreSQL-ready)
- JWT authentication with role-based access
- Pydantic v2 for validation

**Frontend:**
- Next.js 16 with App Router
- TypeScript
- Custom component library with glassmorphism design
- Client-side ZKP cryptography (Web Crypto API)

## Quick Start

### Prerequisites
- Python 3.12+
- Node.js 18+
- npm or pnpm

### Backend Setup

```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -e .

# Run the server
uvicorn app.main:app --reload --port 8000
```

The API will be available at http://localhost:8000

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev
```

The frontend will be available at http://localhost:3000

## Demo Credentials

| Role    | Username  | Password    |
|---------|-----------|-------------|
| Patient | patient1  | patient123  |
| Doctor  | doctor1   | doctor123   |
| Admin   | admin     | admin123    |

## API Endpoints

### Authentication
- `POST /auth/login` - Login with username/password
- `POST /auth/register` - Register new user
- `GET /auth/me` - Get current user info

### Consent Management
- `POST /consents` - Grant consent
- `POST /consents/{id}/revoke` - Revoke consent
- `POST /access/check` - Check access with consent validation

### Audit Ledger
- `GET /ledger/events` - List audit events
- `GET /ledger/verify` - Verify ledger integrity

### ZKP Age Verification
- `POST /eligibility/challenge` - Request verification challenge
- `POST /eligibility/verify/age` - Submit and verify age proof

## Project Structure

```
healthsmart/
├── app/                    # Backend application
│   ├── api/               # FastAPI route handlers
│   ├── core/              # Config, middleware, auth
│   ├── db/                # Database models and session
│   ├── schemas/           # Pydantic schemas
│   ├── services/          # Business logic
│   └── zkp/               # Zero-knowledge proof implementation
├── frontend/              # Next.js frontend
│   └── src/
│       ├── app/           # Pages (App Router)
│       ├── components/    # Reusable UI components
│       └── lib/           # API client, ZKP library
└── tests/                 # Pytest test suite
```

## Testing

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=app --cov-report=html
```

## Security Considerations

- **JWT tokens** are short-lived (30 min) and scope-restricted
- **Passwords** are hashed with bcrypt
- **Rate limiting** prevents abuse (60 req/min)
- **CORS** is configurable for production
- **ZKP proofs** are single-use (replay protection via nonces)

## License

MIT License - see [LICENSE](LICENSE) for details.
