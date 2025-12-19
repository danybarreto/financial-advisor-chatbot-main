import sys, os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../..")))

from apps.api.agents.hybrid_agent import run_agent

def main():
    query = "¿Qué reportó Microsoft en 2023?"
    response = run_agent(query)
    print(response)

if __name__ == "__main__":
    main()
    