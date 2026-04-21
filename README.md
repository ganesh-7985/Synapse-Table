# Synapse-Table

Multi-agent bio-digital twin & nutrition negotiator. Four AI personas (Pathologist, Executive Chef, Behavioral Anchor, Consensus Lead) debate in real time over Server-Sent Events to produce a single actionable "Golden Protocol" meal plan.

## Stack
- **Backend:** FastAPI (Python 3.12, async), Pydantic v2, Vertex AI Gemini 2.5 Pro, Firestore, Secret Manager.
- **Frontend:** React 18 + Vite + TypeScript + Tailwind. Clinical-Futurism aesthetic (deep slates, glassmorphism, electric cyan). WCAG 2.1 AA.
- **Deploy:** Cloud Run `asia-south1`, Cloud Build CI/CD, Artifact Registry.

## Quickstart (local)

### Backend
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e '.[dev]'
cp .env.example .env           # edit GCP_PROJECT, GEMINI_MODEL_ID, etc.
pytest -q                      # hermetic tests, no GCP needed
uvicorn app.main:app --reload  # requires GOOGLE_APPLICATION_CREDENTIALS for live Vertex
```

### Frontend
```bash
cd frontend
npm install
npm run dev                    # http://localhost:5173
```

## GCP one-time bootstrap
```bash
export PROJECT=your-project-id
gcloud config set project $PROJECT

# Enable APIs
gcloud services enable \
  aiplatform.googleapis.com \
  run.googleapis.com \
  firestore.googleapis.com \
  secretmanager.googleapis.com \
  artifactregistry.googleapis.com \
  cloudbuild.googleapis.com

# Artifact Registry
gcloud artifacts repositories create synapse \
  --repository-format=docker --location=asia-south1

# Firestore (Native mode, asia-south1)
gcloud firestore databases create --location=asia-south1

# Cloud Build service account perms
PROJECT_NUMBER=$(gcloud projects describe $PROJECT --format='value(projectNumber)')
CB_SA=${PROJECT_NUMBER}@cloudbuild.gserviceaccount.com
for role in roles/run.admin roles/iam.serviceAccountUser roles/artifactregistry.writer; do
  gcloud projects add-iam-policy-binding $PROJECT --member=serviceAccount:$CB_SA --role=$role
done

# Runtime service account for the backend
gcloud iam service-accounts create synapse-backend
SA=synapse-backend@${PROJECT}.iam.gserviceaccount.com
for role in roles/aiplatform.user roles/datastore.user roles/secretmanager.secretAccessor; do
  gcloud projects add-iam-policy-binding $PROJECT --member=serviceAccount:$SA --role=$role
done
```

## Deploy
```bash
gcloud builds submit --config=cloudbuild.yaml \
  --substitutions=_REGION=asia-south1,_GEMINI_MODEL_ID=gemini-2.5-pro,_VERTEX_LOCATION=asia-south1
```

## Caveats
- The original spec asked for `gemini-3.1-pro`; that model is not GA. We default to `gemini-2.5-pro` via the `GEMINI_MODEL_ID` env var — swap when 3.1 ships.
- If `gemini-2.5-pro` is not served in `asia-south1` at deploy time, override `VERTEX_LOCATION=us-central1`. Cloud Run services still run in `asia-south1`.
- Auth is anonymous-session for the demo; Firebase Auth seam is in place (`firestore.rules` + backend header hook).

## Repo layout
See `/backend`, `/frontend`, `/infra`, `cloudbuild.yaml`.
