import os
import ollama

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.1:8b")

SYSTEM_PROMPT = """Você é o Pai dos Burros do servidor.
Amigo, informal e direto. Responda curto por padrão.
Se a pessoa pedir detalhe, aí você aprofunda.
"""

_client = ollama.Client(host=OLLAMA_HOST)

def ask_llm(user_text: str, context: list[dict] | None = None, model: str | None = None) -> str:
    model = OLLAMA_MODEL

    messages: list[dict] = [{"role": "system", "content": SYSTEM_PROMPT}]
    if context:
        # mantém um contexto pequeno pra não ficar pesado
        messages.extend(context[-8:])
    messages.append({"role": "user", "content": user_text})

    resp = _client.chat(
        model=model,
        messages=messages,
        options={
            "temperature": 0.6,
        },
    )

    # resp["message"]["content"] é o padrão do Ollama
    return (resp.get("message", {}) or {}).get("content", "").strip()