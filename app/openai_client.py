import os
from openai import AzureOpenAI

AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
AZURE_OPENAI_DEPLOYMENT = os.getenv("AZURE_OPENAI_DEPLOYMENT")
AZURE_OPENAI_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION")

def get_client() -> AzureOpenAI:
    return AzureOpenAI(
        api_key=AZURE_OPENAI_API_KEY,
        azure_endpoint=AZURE_OPENAI_ENDPOINT,
        api_version=AZURE_OPENAI_API_VERSION
    )

def build_prompt_with_context(messages, schema_text: str, context_rows):
    context_block = "No database context rows.\n"
    if context_rows:
        lines = []
        for r in context_rows:
            rid = r.get("id", "unknown")
            title = r.get("title", "") or ""
            snippet = (r.get("content") or "")[:600]
            lines.append(f"[row:{rid}] {title}\n{snippet}")
        context_block = "\n\n".join(lines)

    system_a = {
        "role": "system",
        "content": (
            "You are a helpful assistant. You know the database schema and may also receive context rows. "
            "Use them to answer accurately. If you cite a fact from context rows, include the id like [row:123]. "
            "If something is not present in the provided context or schema, say so honestly."
        )
    }
    system_b = {"role": "system", "content": f"Database schema:\n{schema_text}"}
    system_c = {"role": "system", "content": f"Context rows:\n{context_block}"}

    # keep recent turns only
    history = [m for m in messages if m["role"] in ("user", "assistant")][-12:]

    return [system_a, system_b, system_c, *history]

def chat_completion(messages):
    client = get_client()
    resp = client.chat.completions.create(
        model=AZURE_OPENAI_DEPLOYMENT,
        messages=messages,
        temperature=1,
        max_tokens=700,
        top_p=1,
        frequency_penalty=0,
        presence_penalty=0
    )
    return resp.choices[0].message.content or ""
