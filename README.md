# Finance Q&A Bot

This repository packages a small finance-focused analytics project built around a Streamlit app, an exploratory notebook, and local data artifacts. The app combines SQL querying, sampled insight generation, retrieval over tabular context, and a lightweight decision-support layer to answer business questions from uploaded data.

## Project Overview

The main application routes each user question into one of three analysis paths:

- `SQL`: for direct calculations and aggregate-style questions.
- `INSIGHT`: for trend and pattern analysis using a sampled view of the dataset.
- `RAG`: for context-grounded lookup style questions.

After generating an answer, the app produces a short decision-oriented summary with:

- key insight
- recommendation
- risk
- action

## Cloud Upgrade

The app now supports a cloud-ready deployment path:

- SQL storage can be moved from local SQLite to AWS RDS PostgreSQL or Azure SQL Database with `BUSINESS_QUERY_DATABASE_URL`.
- Query routing can be delegated to an AWS Lambda endpoint with `ROUTER_API_URL`, while keeping the existing LLM router as a fallback.
- Automated agent runs can be scheduled with AWS EventBridge or Azure Logic Apps.

Cloud artifacts are included under `cloud/`:

- `cloud/aws/rds-postgres.yaml`: starter RDS PostgreSQL stack.
- `cloud/aws/template.yaml`: AWS SAM stack for Lambda routing and EventBridge scheduling.
- `cloud/aws/lambda_router.py`: serverless query router.
- `cloud/aws/scheduled_agent.py`: scheduled agent dispatcher.
- `cloud/azure/sql-database.bicep`: starter Azure SQL Database deployment.
- `cloud/azure/logic-app-workflow.json`: Logic Apps recurrence workflow definition.

See `docs/cloud-deployment.md` for deployment commands and environment variables.

## Repository Contents

- `ai_decision_assistant.py`: Streamlit application for interactive analysis.
- `FinanceChatbot.ipynb`: notebook used for experimentation and agent-related exploration.
- `cloud/`: AWS and Azure deployment artifacts for cloud SQL, routing, and scheduling.
- `docs/cloud-deployment.md`: cloud setup guide.
- `creditcard.csv`: original CSV dataset used during development. Kept locally and excluded from Git because of file size.
- `data.db`: local SQLite database artifact. Kept locally and excluded from Git because it is generated/portable state.
- `requirements.txt`: Python dependency starter list for the Streamlit app.

## How The App Works

1. The user enters a Groq API key in the sidebar.
2. A CSV file is uploaded into the Streamlit interface.
3. The uploaded data is profiled and previewed.
4. The app generates suggested business questions from the dataset columns.
5. A router chooses between SQL, insight, or retrieval-based answering.
6. A decision layer turns the analysis output into a business recommendation.

## Setup

### 1. Create and activate a virtual environment

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```powershell
pip install -r requirements.txt
```

### 3. Run the Streamlit app

```powershell
streamlit run ai_decision_assistant.py
```

### 4. Optional cloud mode

```powershell
$env:BUSINESS_QUERY_DATABASE_URL="postgresql+psycopg://app_user:<password>@<rds-endpoint>:5432/businessquery"
$env:ROUTER_API_URL="https://<api-id>.execute-api.<region>.amazonaws.com/route"
streamlit run ai_decision_assistant.py
```

Leave these variables unset to keep using local SQLite and the in-app router.

## Data Notes

- `creditcard.csv` is a large source dataset and is not committed by default.
- `data.db` is treated as a local working artifact.
- The current SQLite schema in the source project contains a `data` table with shopping-style customer purchase fields, while `creditcard.csv` appears to be a separate fraud-detection dataset. If you continue development, it would be worth aligning the app, notebook, and stored database around one clear dataset story.

## Security Notes

- API keys should never be hardcoded in notebooks or source files.
- This repo replaces notebook secrets with placeholders.
- If the exposed keys are still active, rotate them before sharing or pushing this project.

## Suggested Next Improvements

- move secrets to environment variables or Streamlit secrets
- add a `data/` folder convention and sample dataset docs
- add a `requirements-lock` or pinned dependency file
- add screenshots and example prompts
- split the routing, retrieval, and decision logic into testable modules

## Git Workflow

This repository is initialized for Git, with large local artifacts ignored by default so the codebase stays lightweight and shareable.
