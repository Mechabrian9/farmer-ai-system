# 🌾 Farmer AI System

An AI-powered WhatsApp assistant that helps farmers with weather insights, crop advice, and market information.

---

## 🚀 Features

- 🌍 Language detection (English & Swahili)
- 🧠 Intent detection (greetings, farming, market)
- ⚡ Rule-based fast responses
- 🤖 AI fallback using Ollama (phi3 model)
- 💬 WhatsApp Cloud API integration
- 🌦️ Weather data collection system

---

## 🧠 How It Works

User → WhatsApp → Flask API  
→ Intent Detection → Rule Engine  
→ AI (Ollama) → Response  

---

## 🛠️ Tech Stack

- Python (Flask)
- WhatsApp Cloud API
- Ollama (LLM)
- YAML (config)
- REST APIs

---

## ⚙️ Setup

```bash
git clone https://github.com/YOUR_USERNAME/farmer-ai-system.git
cd farmer-ai-system
pip install -r requirements.txt
```

---

## ▶️ Run Bot

```bash
python bot/app.py
```

---

## 📂 Structure

```
src/     → Weather + backend logic  
bot/     → WhatsApp AI assistant  
data/    → Stored weather data  
```

---

## 👤 Author

Mecha Brian Ombogo
