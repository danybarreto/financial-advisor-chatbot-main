import os
import pandas as pd

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.tools import StructuredTool
from langchain.agents import create_tool_calling_agent, AgentExecutor
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

from .retriever_tool import search_company_reports


# =====================================================
# GEMINI CONFIGURATION
# =====================================================
GEMINI_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_KEY:
    raise ValueError("❌ Missing GEMINI_API_KEY in environment")

llm = ChatGoogleGenerativeAI(
    model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
    temperature=0.25,
    google_api_key=GEMINI_KEY,
    streaming=False,
)


# =====================================================
# LOAD COMPANY → TICKER MAPPING
# =====================================================
csv_path = os.path.join(os.path.dirname(__file__), "company_map.csv")
if not os.path.exists(csv_path):
    raise FileNotFoundError(f"❌ company_map.csv not found: {csv_path}")

company_map_df = pd.read_csv(csv_path)
company_map_text = company_map_df.to_csv(index=False)


# =====================================================
# TRIMMER (EXPANDED TO PRESERVE FINANCIAL METRICS)
# =====================================================
def trim_source_text(text: str, max_sentences: int = 6, max_chars: int = 1200) -> str:
    """
    Trims raw source text while preserving financial metrics.
    """
    cleaned = " ".join(text.split())

    import re
    sentences = re.split(r'(?<=[.!?]) +', cleaned)

    if len(sentences) > max_sentences:
        trimmed = " ".join(sentences[:max_sentences])
    else:
        trimmed = cleaned

    if len(trimmed) > max_chars:
        trimmed = trimmed[:max_chars].rsplit(" ", 1)[0] + "..."

    return trimmed


# =====================================================
# SYSTEM PROMPT (UPDATED FOR FINANCIAL METRICS)
# =====================================================
system_prompt = f"""
You are a financial analyst with access to RAG tools and SEC filing fragments (10-K, 10-Q).

### YOUR BEHAVIOR:
- Use conversation history.
- Never invent financial metrics.
- Only extract metrics if they explicitly appear in the retrieved fragments.

### WORKFLOW:
1. Infer company & year.
2. Convert COMPANY → TICKER using mapping.
3. Call the tool `search_company_reports`.
4. Read retrieved text carefully.
5. Produce an answer containing:
   - Executive summary.
   - **Financial Metrics section** (MANDATORY):
     Extract and list ONLY metrics that explicitly appear in the retrieved text, e.g.:
       - Revenue
       - Net income
       - Operating income
       - EPS
       - Cash flow
       - Total assets / liabilities
   - If no metrics appear in the text: explicitly say:
     "No explicit financial metrics were found in the retrieved fragments."
   - Include citations referencing only the retrieved text.

### COMPANY MAPPING:
---
{company_map_text}
---
"""


# =====================================================
# AGENT SETUP
# =====================================================
tools = [search_company_reports]

prompt = ChatPromptTemplate.from_messages(
    [
        ("system", system_prompt),
        MessagesPlaceholder(variable_name="chat_history"),
        ("user", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
    ]
)

agent_core = create_tool_calling_agent(llm, tools, prompt)

agent_executor = AgentExecutor(
    agent=agent_core,
    tools=tools,
    verbose=True,
)


# =====================================================
# PROCESS SOURCES BEFORE SENDING TO FRONTEND
# =====================================================
def process_sources(raw_sources):
    """
    Trims and cleans RAG source fragments before returning them.
    """
    processed = []
    for s in raw_sources:
        snippet = s.get("text", "")
        s_clean = s.copy()
        s_clean["text"] = trim_source_text(snippet)
        processed.append(s_clean)
    return processed


# =====================================================
# MAIN AGENT INVOCATION (WITH INTERMEDIATE STEPS)
# =====================================================
def run_agent(user_query: str, chat_history=None) -> dict:
    if chat_history is None:
        chat_history = []

    result = agent_executor.invoke(
        {
            "input": user_query,
            "chat_history": chat_history
        }
    )

    # ---- Extract assistant message ----
    assistant_reply = (
        result.get("output")
        or result.get("output_text")
        or ""
    )

    # ---- Extract RAG tool outputs ----
    rag_sources = []

    steps = result.get("intermediate_steps", [])
    for tool_name, tool_output in steps:
        if tool_name == "search_company_reports":
            rag_sources = tool_output

    processed_sources = process_sources(rag_sources)

    return {
        "answer": assistant_reply,
        "sources": processed_sources,
    }


agent = agent_executor
