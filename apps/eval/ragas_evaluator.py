import os
import pandas as pd
import ast
from datasets import Dataset
from dotenv import load_dotenv

# --- Imports de LangChain y Gemini ---
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_google_genai import GoogleGenerativeAIEmbeddings

# --- Imports de Ragas ---
from ragas import evaluate
from ragas.metrics import (
    faithfulness,
    answer_relevancy,
    context_precision, 
    context_recall,
)

# 1. CARGA DE VARIABLES DE ENTORNO
load_dotenv(dotenv_path='.env.backend') 
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    raise ValueError("❌ Error: GEMINI_API_KEY no encontrada.")

# Establecer la clave API como variable de entorno.
os.environ["GOOGLE_API_KEY"] = GEMINI_API_KEY 

# 2. CONFIGURACIÓN DE MODELOS GEMINI (LLM y Embeddings)
print("⚙️ Configurando modelos Gemini...")

# Modelo de Chat (LLM Juez) - FIX FINAL: Usando gemini-2.5-flash
gemini_llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    model_kwargs={"generation_config": {"temperature": 0}}
)

# Modelo de Embeddings (Modelo estable)
gemini_embeddings = GoogleGenerativeAIEmbeddings(
    model="models/embedding-001", 
)

# 3. CARGA Y PREPARACIÓN DE DATOS
FILE_PATH = 'data/eval/ragas/ragas_dataset_clean.csv' 
print(f"📂 Leyendo archivo desde: {os.path.abspath(FILE_PATH)}")

try:
    df = pd.read_csv(FILE_PATH)
except FileNotFoundError:
    print(f"❌ Error: No se encuentra el archivo CSV en la ruta esperada: {os.path.abspath(FILE_PATH)}")
    exit()

# FUNCIÓN DE LIMPIEZA Y EXTRACCIÓN DE CONTEXTOS
def safe_literal_eval(val):
    if not isinstance(val, str):
        return val 
    
    try:
        evaluated_list = ast.literal_eval(val)
    except:
        return [val]
    
    if isinstance(evaluated_list, list) and evaluated_list and isinstance(evaluated_list[0], dict) and 'text' in evaluated_list[0]:
        return [item['text'] for item in evaluated_list if 'text' in item]
    
    elif isinstance(evaluated_list, list) and all(isinstance(item, str) for item in evaluated_list):
        return evaluated_list
    
    return [val]

df['contexts'] = df['contexts'].apply(safe_literal_eval)

# Usar el dataset completo (si falla por concurrencia, usar df.head(5))
dataset = Dataset.from_pandas(df.head(5)) 


# 4. EJECUCIÓN DE LA EVALUACIÓN
metrics = [
    faithfulness,
    answer_relevancy,
    context_precision, 
    context_recall,
]

print("\n🚀 Iniciando evaluación con Ragas y Gemini (puede tardar)...")

try:
    results = evaluate(
        dataset=dataset,
        metrics=metrics,
        llm=gemini_llm,
        embeddings=gemini_embeddings,
    )

    # 5. RESULTADOS
    print("\n--- ✅ RESULTADOS FINALES ---")
    print(results)
    
    # Guardar resultados
    output_path = "apps/eval/ragas_results_ticker_year.csv"
    results.to_pandas().to_csv(output_path, index=False)
    print(f"\n💾 Resultados guardados en: {output_path}")

except Exception as e:
    print(f"\n❌ Ocurrió un error inesperado durante la evaluación: {e}")