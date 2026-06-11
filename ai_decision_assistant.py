# ============================================
# AI Decision Support Assistant (TOP 1% FINAL)
# SQL + Sampling + RAG + Decision Intelligence
# ============================================

import pandas as pd
import streamlit as st
import io
import json
import os
import time
import urllib.error
import urllib.request
from sqlalchemy import create_engine

# LLM
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_community.utilities import SQLDatabase

# RAG
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document

# ============================================
# UI CONFIG
# ============================================
st.set_page_config(page_title="AI Decision Assistant", layout="wide")
st.title("📊 AI Decision Support Assistant (AI + Analytics)")

# Sidebar Settings
st.sidebar.title("⚙️ Settings")
sample_size = st.sidebar.slider("Sample Size", 20, 200, 50)

DATABASE_URL = os.getenv("BUSINESS_QUERY_DATABASE_URL", "sqlite:///data.db")
DATA_TABLE_NAME = os.getenv("BUSINESS_QUERY_TABLE", "data")
ROUTER_API_URL = os.getenv("ROUTER_API_URL")

st.sidebar.caption(
    "Database: cloud SQL" if DATABASE_URL != "sqlite:///data.db" else "Database: local SQLite"
)

# ============================================
# API KEY
# ============================================
api_key = st.sidebar.text_input("Enter Groq API Key", type="password")

if not api_key:
    st.warning("Enter API key to continue")
    st.stop()

# ============================================
# LLM SETUP
# ============================================
llm = ChatGroq(
    groq_api_key=api_key,
    model_name="llama-3.1-8b-instant"
)


def call_serverless_router(question):
    """Call an optional AWS Lambda/Azure Function router before local routing."""
    if not ROUTER_API_URL:
        return None

    payload = json.dumps({"question": question}).encode("utf-8")
    request = urllib.request.Request(
        ROUTER_API_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=8) as response:
            body = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return None

    route = str(body.get("route", "")).strip().upper()
    return route if route in ["SQL", "INSIGHT", "RAG"] else None

@st.cache_data
def generate_suggestions_list(columns):
    prompt = f"""
You are a data analyst.

Given these dataset columns:
{columns}

Generate 5 useful business questions.

Rules:
- Mix analytical (SQL) and insight questions
- Keep them practical
- One question per line
- No numbering

Output:
"""
    
    result = llm.invoke(prompt).content.split("\n")
    return [q.strip() for q in result if q.strip()]
# ============================================
# FILE UPLOAD
# ============================================
uploaded_file = st.file_uploader("Upload CSV", type=["csv"])

if uploaded_file is None:
    st.info("Upload a CSV file to begin")
    st.stop()

df = pd.read_csv(io.BytesIO(uploaded_file.read()), nrows=5000)

# ============================================
# DATA PROFILING
# ============================================
st.subheader("📊 Dataset Summary")
st.write("Rows:", len(df))
st.write("Columns:", len(df.columns))
st.write("Missing Values:")
st.write(df.isnull().sum())

st.subheader("Preview")
st.dataframe(df.head())

st.write("📌 Columns:", df.columns.tolist())

# ============================================
# DYNAMIC SUGGESTIONS
# ============================================
st.subheader("💡 Suggested Questions")

suggestions = generate_suggestions_list(df.columns.tolist())

for q in suggestions:
    if st.button(q):
        query = q

# ============================================
# SQL SETUP
# ============================================
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
with engine.begin() as conn:
    df.to_sql(DATA_TABLE_NAME, conn, if_exists="replace", index=False)

db = SQLDatabase(engine, include_tables=[DATA_TABLE_NAME])
schema = db.get_table_info()

sql_prompt = ChatPromptTemplate.from_template("""
You are an expert data analyst.

Given schema:
{schema}

Rules:
- Use EXACT column names
- Wrap columns with spaces in double quotes
- Use aggregation when needed
- Return ONLY SQL

Question:
{question}
""")

sql_chain = (
    {"schema": lambda _: schema, "question": lambda x: x}
    | sql_prompt
    | llm
    | StrOutputParser()
)

# ============================================
# SAMPLING (INSIGHTS)
# ============================================
def generate_sample_context(df, size):
    size = min(size, len(df))
    sample_df = df.sample(size, random_state=42)
    return sample_df.to_string(index=False)

insight_prompt = ChatPromptTemplate.from_template("""
You are a business analyst.

IMPORTANT:
- This is a SAMPLE of the dataset
- Do NOT assume exact percentages
- Use cautious language (appears, suggests)

Provide:
- Key patterns
- Trends
- Behavioral insights

Data:
{context}

Question:
{question}
""")

insight_chain = insight_prompt | llm | StrOutputParser()

# ============================================
# RAG SETUP
# ============================================
@st.cache_resource
def setup_rag(dataframe):
    docs = []
    for _, row in dataframe.head(1000).iterrows():
        text = ", ".join([f"{col}: {row[col]}" for col in dataframe.columns])
        docs.append(Document(page_content=text))

    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    )

    vectorstore = FAISS.from_documents(docs, embeddings)
    return vectorstore.as_retriever(search_kwargs={"k": 5})

retriever = setup_rag(df)

rag_prompt = ChatPromptTemplate.from_template("""
You are a business analyst.

Answer ONLY from the context.

If unsure, say "Not enough data".

Context:
{context}

Question:
{question}
""")

rag_chain = (
    {"context": retriever, "question": lambda x: x}
    | rag_prompt
    | llm
    | StrOutputParser()
)

# ============================================
# ROUTER
# ============================================
router_prompt = ChatPromptTemplate.from_template("""
Classify the query:

SQL → calculations
INSIGHT → patterns/trends
RAG → specific lookup

Return ONLY: SQL, INSIGHT, or RAG

Question:
{question}
""")

router_chain = router_prompt | llm | StrOutputParser()

def route_query(question):
    cloud_decision = call_serverless_router(question)
    if cloud_decision:
        return cloud_decision

    try:
        decision = router_chain.invoke({"question": question}).strip().upper()
        return decision if decision in ["SQL", "INSIGHT", "RAG"] else "INSIGHT"
    except:
        return "INSIGHT"

# ============================================
# DECISION LAYER
# ============================================
decision_prompt = ChatPromptTemplate.from_template("""
You are a business decision assistant.

Based on the analysis:

{analysis}

Provide:
1. Key Insight
2. Recommendation
3. Risk
4. Action
""")

decision_chain = decision_prompt | llm | StrOutputParser()

# ============================================
# QUERY INPUT
# ============================================
st.subheader("Ask a Question")

query = st.text_input("Enter your query", value=st.session_state.get("query", ""))

# ============================================
# EXECUTION
# ============================================
if query:
    start = time.time()

    try:
        route = route_query(query)
        st.caption(f"🧠 Routed to: {route}")

        # SQL
        if route == "SQL":
            st.info("🟢 SQL Engine")
            sql_query = sql_chain.invoke(query)
            result = db.run(sql_query)

            if isinstance(result, list) and len(result) > 0:
                result = result[0][0]

            answer = f"SQL:\n{sql_query}\n\nResult: {result}"

        # INSIGHT
        elif route == "INSIGHT":
            st.info("🟣 Insight Engine")
            context = generate_sample_context(df, sample_size)

            answer = insight_chain.invoke({
                "context": context,
                "question": query
            })

        # RAG
        else:
            st.info("🔵 RAG Engine")
            answer = rag_chain.invoke(query)

        st.subheader("📌 Answer")
        st.write(answer)

        # Decision Layer
        decision_output = decision_chain.invoke({"analysis": answer})

        st.subheader("💼 Business Decision")
        st.write(decision_output)

        # Metrics
        latency = round(time.time() - start, 2)
        st.caption(f"⏱ Response Time: {latency}s")

        # Download
        report = f"""
Query: {query}

Answer:
{answer}

Decision:
{decision_output}
"""
        st.download_button("📄 Download Report", report)

    except Exception as e:
        st.error(f"⚠️ Error: {e}")

# ============================================
# CHARTS
# ============================================
if st.checkbox("Show chart"):
    numeric_cols = df.select_dtypes(include="number").columns

    if len(numeric_cols) > 0:
        st.line_chart(df[numeric_cols])
    else:
        st.info("No numeric columns found")

# ============================================
# FOOTER
# ============================================
st.markdown("---")
st.caption("🚀 Hybrid AI System | SQL + RAG + Insights + Decision Intelligence")


