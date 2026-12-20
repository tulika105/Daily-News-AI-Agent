# 🌍 Daily News AI Agent

An autonomous AI-powered news intelligence agent that fetches top global headlines, summarizes them with an LLM, and delivers a clean HTML digest to your inbox—running serverless on **Google Cloud Run** and triggered daily by **Cloud Scheduler**.

## 🚀 Features
- Fetches real-time top headlines using **NewsAPI**
- Cleans, filters, and deduplicates the top 5 articles
- Generates concise 2–3 sentence summaries using **`openai/gpt-oss-120b`** via **Groq**
- Sends formatted HTML emails with clickable links via **Gmail SMTP**
- Exposes a **FastAPI** HTTP service (`GET /health`, `POST /run`) for containerized cloud execution
- Runs privately on **Google Cloud Run** (scales to zero when idle) and triggers daily at **8:00 AM IST** via **Cloud Scheduler**

<img width="1155" height="290" alt="Screenshot 2026-01-18 142619" src="https://github.com/user-attachments/assets/54cd4e31-c394-470a-95c7-c7b98a4394b3" />

## 🧠 Tech Stack
- **Language & API:** Python 3.10+, FastAPI, Uvicorn
- **LLM:** `openai/gpt-oss-120b` via Groq API
- **Data & Delivery:** NewsAPI, Gmail SMTP (`SMTP_SSL`)
- **Testing:** `pytest` (mocked unit tests, zero external API calls)
- **Cloud & Containers:** Docker, Artifact Registry, Cloud Build, Secret Manager, Cloud Run, Cloud Scheduler

## 🏗️ Project Structure
```text
.
├── app.py                  # FastAPI service (GET /health, POST /run)
├── news_fetcher.py         # Fetches top headlines from NewsAPI
├── utils.py                # Cleans & deduplicates top articles
├── summarizer.py           # Summarizes articles using Groq (openai/gpt-oss-120b)
├── emailer.py              # Sends HTML digest via Gmail SMTP
├── tests/                  # Unit tests (pytest)
│   ├── test_app.py
│   ├── test_emailer.py
│   ├── test_news_fetcher.py
│   ├── test_summarizer.py
│   └── test_utils.py
├── Dockerfile              # Non-root Python 3.10-slim container on port 8080
├── .dockerignore
└── requirements.txt
```

---

## ⚙️ Local Setup & Testing

1. **Create and activate a virtual environment**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. **Install dependencies**
   ```powershell
   python -m pip install -r requirements.txt
   ```

3. **Create a `.env` file**
   ```env
   NEWS_API_KEY=your_newsapi_key
   GROQ_API_KEY=your_groq_api_key
   EMAIL=your_email@gmail.com
   EMAIL_APP_PASSWORD=your_gmail_app_password
   ```

4. **Run unit tests**
   ```powershell
   python -m pip install pytest
   python -m pytest -v
   ```

5. **Run the HTTP server locally**
   ```powershell
   uvicorn app:app --host 127.0.0.1 --port 8080
   ```
   - Health check: `GET http://127.0.0.1:8080/health`
   - Trigger digest: `POST http://127.0.0.1:8080/run` (or use `http://127.0.0.1:8080/docs`)

6. **Test in Docker locally**
   ```powershell
   docker build -t news-ai-agent .
   docker run --rm -p 8080:8080 --env-file .env news-ai-agent
   ```

---

## ☁️ End-to-End GCP Cloud Run Deployment

### Architecture
- **Artifact Registry:** Stores the Docker container image (`agents` repo).
- **Secret Manager:** Stores `news-api-key`, `groq-api-key`, and `email-app-password` encrypted at rest.
- **IAM Service Accounts (Least Privilege):**
  - `news-agent-sa`: Cloud Run runtime identity—granted **only** `roles/secretmanager.secretAccessor` on the 3 secrets.
  - `scheduler-sa`: Cloud Scheduler identity—granted **only** `roles/run.invoker` on the Cloud Run service.
- **Cloud Run (`news-ai-agent`):** Private service (`--no-allow-unauthenticated`), scales `0 → 2` instances.
- **Cloud Scheduler (`daily-news-job`):** Sends an OIDC-authenticated `POST /run` daily at `0 8 * * *` (`Asia/Kolkata`).

### Deployment Steps (PowerShell)

1. **Authenticate & set up a dedicated GCP project**
   Creates an isolated project for this agent and links a billing account (Cloud Run and Artifact Registry require billing enabled, even on the free tier).
   ```powershell
   gcloud auth login
   gcloud projects create YOUR_PROJECT_ID --name="News AI Agent Dev"
   gcloud billing projects link YOUR_PROJECT_ID --billing-account=YOUR_BILLING_ID
   gcloud config set project YOUR_PROJECT_ID
   ```
   *(Tip: Set a small budget alert in **Billing > Budgets & alerts** to guard against unexpected usage.)*

2. **Enable required GCP APIs**
   New GCP projects have all service APIs disabled by default. Enable only the APIs this agent uses:
   ```powershell
   gcloud services enable run.googleapis.com artifactregistry.googleapis.com cloudbuild.googleapis.com secretmanager.googleapis.com cloudscheduler.googleapis.com logging.googleapis.com monitoring.googleapis.com
   ```

3. **Set session variables & create Artifact Registry**
   Stores project/region names in PowerShell variables and creates a private Docker repository (`agents`) in Artifact Registry. Keeping everything in the same `$REGION` minimizes latency and cross-region costs.
   ```powershell
   $PROJECT_ID = gcloud config get-value project
   $REGION = "asia-south1"
   $SERVICE = "news-ai-agent"
   $REPO = "agents"
   $SA_NAME = "news-agent-sa"
   $SA_EMAIL = "$SA_NAME@$PROJECT_ID.iam.gserviceaccount.com"
   $IMAGE = "$REGION-docker.pkg.dev/$PROJECT_ID/$REPO/$SERVICE"

   gcloud artifacts repositories create $REPO --repository-format=docker --location=$REGION --description="Agent images"
   ```

4. **Store secrets in Secret Manager**
   Never bake `.env` or API keys into a Docker image. This reads each secret from `.env` as raw UTF-8 bytes (avoiding PowerShell pipeline trailing `\r\n` newlines) and stores it encrypted in Secret Manager:
   ```powershell
   foreach ($pair in @(@("NEWS_API_KEY","news-api-key"), @("GROQ_API_KEY","groq-api-key"), @("EMAIL_APP_PASSWORD","email-app-password"))) {
     python -c "import os; from dotenv import load_dotenv; load_dotenv(); open('_tmp.txt','wb').write(os.environ['$($pair[0])'].strip().encode())"
     gcloud secrets create $($pair[1]) --replication-policy=automatic --data-file=_tmp.txt
     Remove-Item _tmp.txt
   }
   ```

5. **Create runtime service account & grant secret access**
   Instead of using the broad default Compute Engine service account, create a dedicated identity (`news-agent-sa`) and grant it **only** `secretAccessor` on those 3 secrets (least privilege):
   ```powershell
   gcloud iam service-accounts create $SA_NAME --display-name="News AI Agent runtime identity"
   foreach ($sec in @("news-api-key", "groq-api-key", "email-app-password")) {
     gcloud secrets add-iam-policy-binding $sec --member="serviceAccount:$SA_EMAIL" --role="roles/secretmanager.secretAccessor"
   }
   ```

6. **Build & push the image (Cloud Build)**
   Uploads your source (excluding `.venv/` and `.env` via `.dockerignore`), builds the Linux `amd64` container in the cloud, and tags it with the Git commit SHA for traceability and easy rollbacks:
   ```powershell
   $TAG = git rev-parse --short HEAD
   gcloud builds submit --tag "${IMAGE}:${TAG}" .
   ```
   *(Alternative if you already built locally on Windows: `gcloud auth configure-docker "$REGION-docker.pkg.dev"`, `docker tag news-ai-agent "${IMAGE}:${TAG}"`, `docker push "${IMAGE}:${TAG}"`.)*

7. **Deploy privately to Cloud Run**
   Deploys the container with injected secrets, scales `0 → 2` instances (so idle cost is \$0), and locks it down with `--no-allow-unauthenticated` so only authorized callers can trigger `/run`. *(Note: PowerShell requires `'"..."'` around `--set-secrets` and `--set-env-vars` so `gcloud.cmd` doesn't split on `=`.)*
   ```powershell
   gcloud run deploy $SERVICE --image "${IMAGE}:${TAG}" --region $REGION --service-account $SA_EMAIL --set-secrets '"NEWS_API_KEY=news-api-key:latest,GROQ_API_KEY=groq-api-key:latest,EMAIL_APP_PASSWORD=email-app-password:latest"' --set-env-vars '"EMAIL=your_email@gmail.com"' --cpu 1 --memory 512Mi --min-instances 0 --max-instances 2 --timeout 300 --no-allow-unauthenticated
   ```

8. **Verify live endpoints**
   Because the service is private, unauthenticated requests return `403 Forbidden`. Grant yourself `roles/run.invoker` and pass a short-lived identity token to verify `/health` and `/run`:
   ```powershell
   $URL = gcloud run services describe $SERVICE --region $REGION --format="value(status.url)"
   gcloud run services add-iam-policy-binding $SERVICE --region $REGION --member="user:your_email@gmail.com" --role="roles/run.invoker"

   $TOKEN = gcloud auth print-identity-token
   Invoke-RestMethod -Headers @{ Authorization = "Bearer $TOKEN" } "$URL/health"
   Invoke-RestMethod -Method Post -Headers @{ Authorization = "Bearer $TOKEN" } "$URL/run"
   ```

9. **Schedule daily runs at 8:00 AM IST**
   Creates a dedicated `scheduler-sa` identity with `roles/run.invoker` and a Cloud Scheduler job that sends an OIDC-authenticated `POST /run` every day at 8:00 AM IST:
   ```powershell
   gcloud iam service-accounts create scheduler-sa --display-name="Cloud Scheduler Invoker"
   gcloud run services add-iam-policy-binding $SERVICE --region $REGION --member="serviceAccount:scheduler-sa@$PROJECT_ID.iam.gserviceaccount.com" --role="roles/run.invoker"

   gcloud scheduler jobs create http daily-news-job --location=$REGION --schedule="0 8 * * *" --time-zone="Asia/Kolkata" --uri="$URL/run" --http-method=POST --oidc-service-account-email="scheduler-sa@$PROJECT_ID.iam.gserviceaccount.com" --oidc-token-audience="$URL"
   ```
   - Test-fire anytime: `gcloud scheduler jobs run daily-news-job --location=$REGION`
   - Pause/resume anytime in **Cloud Console > Cloud Scheduler** (or `gcloud scheduler jobs pause daily-news-job --location=$REGION`).
   - View logs in **Cloud Console > Cloud Run > news-ai-agent > Logs** (or `gcloud run services logs read $SERVICE --region $REGION --limit 50`).

---

## 📧 Sample Email
<img width="1524" height="613" alt="Screenshot 2026-02-08 180311" src="https://github.com/user-attachments/assets/a428c909-e03b-4c81-a2ca-6283277599f3" />
