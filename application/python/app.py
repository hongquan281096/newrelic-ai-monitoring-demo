# app.py - AI chatbot service
#
# Uses the OpenAI Python SDK (v1). The New Relic Python agent auto-instruments the
# OpenAI client, so every chat completion becomes LlmChatCompletionSummary /
# LlmChatCompletionMessage events (model, tokens, latency, prompt + response) that
# show up under "AI Monitoring" in New Relic.
#
# LLM backend is configurable through environment variables:
#   OPENAI_API_KEY   - API key (any non-empty string for Ollama)
#   OPENAI_BASE_URL  - empty = api.openai.com ; http://ollama:11434/v1 = in-cluster Ollama (free)
#   MODEL            - model name, e.g. gpt-4o-mini or qwen2.5:0.5b
import os

import newrelic.agent

# Initialize New Relic (reads NEW_RELIC_CONFIG_FILE + NEW_RELIC_* env vars).
# Must run before importing the libraries it instruments (flask, openai).
newrelic.agent.initialize()

from flask import Flask, jsonify, request  # noqa: E402
from openai import OpenAI  # noqa: E402

app = Flask(__name__)

MODEL = os.getenv("MODEL", "gpt-4o-mini")
MAX_TOKENS = int(os.getenv("MAX_TOKENS", "150"))
client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY") or "not-set",
    base_url=os.getenv("OPENAI_BASE_URL") or None,
    timeout=float(os.getenv("OPENAI_TIMEOUT", "120")),
)


@app.route("/chat", methods=["POST"])
def chat():
    try:
        user_message = (request.get_json(silent=True) or {}).get("message")
        if not user_message:
            return jsonify({"error": "'message' is required"}), 400

        # OpenAI-compatible call - automatically instrumented by New Relic AI Monitoring
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": user_message},
            ],
            max_tokens=MAX_TOKENS,
        )

        usage = response.usage
        return jsonify(
            {
                "response": response.choices[0].message.content,
                "model": response.model,
                "tokens_used": usage.total_tokens if usage else None,
            }
        )
    except Exception as e:
        newrelic.agent.notice_error()
        return jsonify({"error": str(e)}), 500


@app.route("/health")
def health():
    return jsonify({"status": "healthy", "model": MODEL})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
