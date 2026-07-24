from flask import Flask, request, jsonify
import requests
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

VERIFY_TOKEN = os.getenv("VERIFY_TOKEN")
WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN")
PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID")

OLLAMA_URL = "http://localhost:11434/api/generate"

# ================================
# 🌍 1. LANGUAGE DETECTION
# ================================
def detect_language(message):
    swahili_words = [
        "habari", "shamba", "mahindi", "kupanda", "mbolea",
        "wadudu", "mvua", "udongo", "bei", "soko", "niaje"
    ]

    msg = message.lower()

    for word in swahili_words:
        if word in msg:
            return "swahili"

    return "english"

# ================================
# 🧠 2. INTENT DETECTION
# ================================
def detect_intent(message):
    msg = message.lower()

    if any(word in msg for word in ["hello", "hi", "hey", "habari", "niaje"]):
        return "greeting"

    elif any(word in msg for word in ["price", "market", "bei", "soko"]):
        return "market"

    elif any(word in msg for word in [
        "plant", "maize", "fertilizer", "pest", "soil",
        "kupanda", "mahindi", "mbolea", "wadudu", "udongo"
    ]):
        return "farming"

    return "ai"

# ================================
# ⚡ 3. RULE-BASED RESPONSES
# ================================
def handle_intent(intent, message, lang):
    if intent == "greeting":
        if lang == "swahili":
            return "Habari 👋 Mimi ni msaidizi wako wa kilimo. Uliza kuhusu mahindi, wadudu au mbolea 🌽"
        else:
            return "Hello 👋 I am your smart farming assistant. Ask me about crops, pests, or planting 🌽"

    elif intent == "market":
        if lang == "swahili":
            return "📊 Bei hutegemea eneo. Niambie uko county gani nikusaidie vizuri."
        else:
            return "📊 Market prices depend on your location. Tell me your county for better estimates."

    return None

# ================================
# 🤖 4. AI CALL (OLLAMA)
# ================================
def ask_ai(user_message, lang):
    try:
        language_instruction = (
            "Respond in Swahili." if lang == "swahili"
            else "Respond in English."
        )

        response = requests.post(
            OLLAMA_URL,
            json={
                "model": "phi3",
                "prompt": f"""
You are an expert Kenyan agricultural assistant.

Rules:
- {language_instruction}
- Use simple language
- Be practical and concise
- Focus on crops like maize, beans, vegetables
- Use Kenyan farming context (rain seasons, soil)

User: {user_message}
Assistant:
""",
                "stream": False
            },
            
        )

        data = response.json()
        return data.get("response", "")

    except Exception as e:
        print("❌ Ollama Error:", e)
        return "⚠️ AI haipatikani kwa sasa." if lang == "swahili" else "⚠️ AI is currently unavailable."

# ================================
# 🧠 5. MAIN LOGIC ENGINE
# ================================
def generate_reply(user_message):
    try:
        # Step 1: Detect language
        lang = detect_language(user_message)

        # Step 2: Detect intent
        intent = detect_intent(user_message)

        # Step 3: Rule-based response
        rule_response = handle_intent(intent, user_message, lang)
        if rule_response:
            return rule_response

        # Step 4: AI fallback
        ai_response = ask_ai(user_message, lang)

        return ai_response.strip()

    except Exception as e:
        print("❌ Logic Error:", e)
        return "Hitilafu imetokea." if " " in user_message else "Something went wrong."

# ================================
# 📤 6. SEND WHATSAPP MESSAGE
# ================================
def send_whatsapp_message(to, message):
    url = f"https://graph.facebook.com/v18.0/{PHONE_NUMBER_ID}/messages"

    headers = {
        "Authorization": f"Bearer {WHATSAPP_TOKEN}",
        "Content-Type": "application/json"
    }

    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "text": {"body": message}
    }

    response = requests.post(url, headers=headers, json=payload)
    print("📤 WhatsApp Response:", response.json())

# ================================
# 🔐 7. WEBHOOK VERIFICATION
# ================================
@app.route("/webhook", methods=["GET"])
def verify():
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")

    print("TOKEN FROM META:", token)
    print("EXPECTED TOKEN:", VERIFY_TOKEN)

    if token == VERIFY_TOKEN:
        return challenge
    return "Verification failed", 403

# ================================
# 📩 8. RECEIVE MESSAGES
# ================================
@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.get_json()
    print("📩 Incoming:", data)

    try:
        if "entry" in data:
            changes = data["entry"][0]["changes"][0]["value"]

            if "messages" in changes:
                message = changes["messages"][0]
                phone_number = message["from"]

                # Handle text safely
                if "text" in message:
                    text = message["text"]["body"]
                else:
                    text = "Unsupported message type"

                print("📱 From:", phone_number)
                print("💬 Text:", text)

                # 🧠 Generate reply
                reply = generate_reply(text)

                # 📤 Send reply
                send_whatsapp_message(phone_number, reply)

    except Exception as e:
        print("❌ Webhook Error:", e)

    return "OK", 200

# ================================
# ▶️ RUN SERVER
# ================================
if __name__ == "__main__":
    app.run(port=5000, debug=True)
