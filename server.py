from flask import Flask, request, jsonify
from flask_cors import CORS
import requests, uuid, time

app = Flask(__name__)
CORS(app)

AUTH_KEY = "MDFhMjU1ZTQtMGNiZi03NTcwLWE0ODItN2VhNTg5NDMxMDNlOmI0Mjk4NTQxLTk3OTYtNGQ4YS1iMTEwLTRlM2E4Yzk3ZjBmZg=="
SCOPE     = "GIGACHAT_API_PERS"
TOKEN_URL = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
CHAT_URL  = "https://gigachat.devices.sberbank.ru/api/v1/chat/completions"

token_cache = {"token": None, "expires": 0}

def get_token():
    if token_cache["token"] and time.time() < token_cache["expires"]:
        return token_cache["token"]
    r = requests.post(TOKEN_URL,
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
            "RqUID": str(uuid.uuid4()),
            "Authorization": "Basic " + AUTH_KEY
        },
        data={"scope": SCOPE},
        verify=False
    )
    r.raise_for_status()
    data = r.json()
    token_cache["token"] = data["access_token"]
    token_cache["expires"] = time.time() + 1700
    return token_cache["token"]

@app.route("/", methods=["POST"])
def chat():
    try:
        body  = request.json
        text  = body.get("text", "")
        photo = body.get("photo")
        mime  = body.get("mime", "image/png")

        tk = get_token()

        user_content = text if not photo else [
            {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{photo}"}},
            {"type": "text", "text": text or "Что на фото? Объясни как шестикласснику."}
        ]

        resp = requests.post(CHAT_URL,
            headers={
                "Authorization": "Bearer " + tk,
                "Content-Type": "application/json",
                "Accept": "application/json"
            },
            json={
                "model": "GigaChat",
                "messages": [
                    {"role": "system", "content": "Ты — ученик 6 класса. Пиши просто, как школьник. Если задача — решай пошагово по-простому. Без умных слов. Не используй знаки доллара $ для формул, не используй LaTeX. Пиши математику обычным текстом."},
                    {"role": "user", "content": user_content}
                ],
                "temperature": 0.7,
                "max_tokens": 1500
            },
            verify=False
        )
        resp.raise_for_status()
        answer = resp.json()["choices"][0]["message"]["content"]
        return jsonify({"answer": answer})

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/", methods=["GET"])
def index():
    return "OK", 200

import urllib3
urllib3.disable_warnings()

if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 8000))
    app.run(host="0.0.0.0", port=port)
