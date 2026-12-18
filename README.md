# AgroAI — Enterprise Agrochemical Intelligence Platform

Unified enterprise agrochemical business intelligence platform featuring four independent AI modules:
1. Regulatory & Product Document Intelligence
2. Seasonal Demand & Inventory Forecasting
3. Field-Trial Evidence Intelligence
4. Customer Complaint & Incident Intelligence

## Architecture
- **Frontend**: Next.js (TypeScript, static export), Tailwind CSS, GSAP, Recharts (`frontend/`)
- **Backend**: Python FastAPI, modular service layer, JWT RBAC, SQLAlchemy (`backend/`)
- **Database & Storage**: Supabase PostgreSQL & Supabase Storage
- **AI Providers**: Local Ollama (`qwen3:1.7b` for development) and GroqCloud OpenAI-compatible API (`openai/gpt-oss-120b` via `AI_PROVIDER=groq` for Render production)
- **Deployment**: Render Static Site (frontend) + Render Web Service (backend) via `render.yaml`

## Local Development

### 1. Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example .env
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend
```bash
cd frontend
npm install
# Create .env.local with NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1
npm run dev
```

### 3. Demo Credentials (Foundation Mode)
When running without a live database or with seeded demo accounts:
- **Admin**: `admin@agroai.io` / `AgroAdmin!2026`
- **Analyst**: `analyst@agroai.io` / `AgroAnalyst!2026`
- **Viewer**: `viewer@agroai.io` / `AgroViewer!2026`
