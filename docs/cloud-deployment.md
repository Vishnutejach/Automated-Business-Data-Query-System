# Cloud Deployment Guide

This project now supports a local development mode and a cloud mode:

- Local mode uses `sqlite:///data.db`.
- Cloud mode uses `BUSINESS_QUERY_DATABASE_URL` to write uploaded CSV data into AWS RDS PostgreSQL or Azure SQL Database.
- Optional serverless routing uses `ROUTER_API_URL` to call an AWS Lambda router before falling back to the in-app LLM router.
- Scheduled agent runs can be fired by AWS EventBridge or Azure Logic Apps.

## 1. Move SQL Storage To AWS RDS

Deploy the starter RDS PostgreSQL stack:

```powershell
aws cloudformation deploy `
  --template-file cloud/aws/rds-postgres.yaml `
  --stack-name business-query-rds `
  --parameter-overrides DBPassword="<strong-password>" AllowedCidr="<your-ip>/32"
```

After deployment, set the app database URL:

```powershell
$env:BUSINESS_QUERY_DATABASE_URL="postgresql+psycopg://app_user:<password>@<rds-endpoint>:5432/businessquery"
$env:BUSINESS_QUERY_TABLE="data"
streamlit run ai_decision_assistant.py
```

For production, restrict `AllowedCidr`, use AWS Secrets Manager for credentials, enable deletion protection, and place the app in a private network path to RDS.

## 2. Or Move SQL Storage To Azure SQL Database

Deploy the starter Azure SQL Database resources:

```powershell
az deployment group create `
  --resource-group "<resource-group>" `
  --template-file cloud/azure/sql-database.bicep `
  --parameters sqlServerName="<globally-unique-server>" `
               administratorLogin="app_user" `
               administratorLoginPassword="<strong-password>" `
               allowedClientIp="<your-ip>"
```

Install the Microsoft ODBC Driver 18 for SQL Server and the Python driver, then set:

```powershell
pip install pyodbc
```

```powershell
$env:BUSINESS_QUERY_DATABASE_URL="mssql+pyodbc://app_user:<password>@<server>.database.windows.net:1433/businessquery?driver=ODBC+Driver+18+for+SQL+Server&Encrypt=yes&TrustServerCertificate=no"
$env:BUSINESS_QUERY_TABLE="data"
streamlit run ai_decision_assistant.py
```

## 3. Use AWS Lambda For Serverless Routing Logic

The router Lambda classifies questions into `SQL`, `INSIGHT`, or `RAG` without starting the full Streamlit app.

Deploy it with AWS SAM:

```powershell
sam build --template-file cloud/aws/template.yaml
sam deploy --guided
```

Use the `RouterApiUrl` stack output as:

```powershell
$env:ROUTER_API_URL="https://<api-id>.execute-api.<region>.amazonaws.com/route"
streamlit run ai_decision_assistant.py
```

If the Lambda endpoint is unavailable, the app automatically falls back to the existing LLM router.

## 4. Schedule Agent Runs

### AWS EventBridge

`cloud/aws/template.yaml` includes `ScheduledAgentFunction`, invoked by EventBridge on `AgentScheduleExpression`.

Example deployment parameters:

```powershell
sam deploy `
  --parameter-overrides `
    AgentWebhookUrl="https://your-agent-endpoint.example.com/run" `
    AgentScheduleExpression="cron(0 9 * * ? *)" `
    AgentPayloadJson='{"source":"eventbridge","job":"daily-business-query-run"}'
```

### Azure Logic Apps

Use `cloud/azure/logic-app-workflow.json` as the workflow definition. Set `agentWebhookUrl` to your agent endpoint and adjust `frequency` or `interval` for the desired cadence.

## Environment Variables

| Name | Purpose | Example |
| --- | --- | --- |
| `BUSINESS_QUERY_DATABASE_URL` | SQLAlchemy connection string for cloud SQL. | `postgresql+psycopg://...` |
| `BUSINESS_QUERY_TABLE` | Destination table for uploaded data. | `data` |
| `ROUTER_API_URL` | Optional serverless router endpoint. | `https://.../route` |
| `AGENT_WEBHOOK_URL` | Webhook called by scheduled agent Lambda. | `https://.../run` |
| `AGENT_PAYLOAD_JSON` | JSON body for scheduled runs. | `{"job":"daily"}` |
