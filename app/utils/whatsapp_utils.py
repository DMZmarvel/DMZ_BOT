import json
import logging
import requests
import re
from flask import current_app

from app.utils.session_store import ensure_profile, save_profile

# ---------- Static Text Blocks ---------- #



WELCOME = (
    "👋 Hi! Welcome to *CODEDMZ*.\n"
    "I'm here to help you with Websites, Automation Bots, Training, or Custom Software.\n\n"
    "Before we begin, what's your *full name*?"
)

MENU = (
    "Great to meet you, *{name}*! 🎉\n\n"
    "What would you like to do today?\n"
    "1️⃣ Build a Website / Web App\n"
    "2️⃣ Get a WhatsApp Automation Bot\n"
    "3️⃣ Start Tech Training (Software Eng / Full-Stack)\n"
    "4️⃣ Custom Software / API Integrations\n"
    "5️⃣ Talk to a Human Agent"
)

HUMAN_ESC_MSG = (
    "👍 Okay! Connecting you to a *CODEDMZ* support agent now…\n"
    "They will reply shortly."
)

def clean_text(text):
    text = re.sub(r"\【.*?\】", "", text)
    text = re.sub(r"\*\*(.*?)\*\*", r"*\1*", text)
    return text.strip()

# ---------- WhatsApp Sender ---------- #

def _wa_send(recipient, message):
    headers = {
        "Authorization": f"Bearer {current_app.config['ACCESS_TOKEN']}",
        "Content-Type": "application/json"
    }
    url = (
        f"https://graph.facebook.com/"
        f"{current_app.config['VERSION']}/"
        f"{current_app.config['PHONE_NUMBER_ID']}/messages"
    )
    body = {
        "messaging_product": "whatsapp",
        "to": recipient,
        "type": "text",
        "text": {"preview_url": False, "body": message}
    }
    resp = requests.post(url, json=body, headers=headers)
    logging.info(f"API Response → {resp.text}")
    return resp

def is_valid_whatsapp_message(body):
    return (
        body.get("object")
        and body.get("entry")
        and body["entry"][0].get("changes")
        and body["entry"][0]["changes"][0].get("value")
        and body["entry"][0]["changes"][0]["value"].get("messages")
    )

# ---------- Admin Notification ---------- #

def notify_admin(text):
    admin = current_app.config.get("ADMIN_WAID")
    if admin:
        _wa_send(admin, "🔔 *New Lead Update*\n" + text)

# ---------- SALES FLOW ENGINE ---------- #

def process_whatsapp_message(body, ai_callback):
    
    wa_id = body["entry"][0]["changes"][0]["value"]["contacts"][0]["wa_id"]

    msg = body["entry"][0]["changes"][0]["value"]["messages"][0]["text"]["body"].strip()

    prof = ensure_profile(wa_id)

    # If in human takeover mode → bot stops responding
    if prof.get("human_mode"):
        return

    stage = prof["stage"]

    # 1️⃣ Stage: Awaiting Name
    if stage == "awaiting_name":
        if len(msg) < 2:
            _wa_send(wa_id, "Please enter your *full name* 🙏")
            return
        prof["name"] = msg
        prof["stage"] = "menu"
        save_profile(wa_id, prof)
        _wa_send(wa_id, f"Thanks, *{msg}*!")
        _wa_send(wa_id, MENU.format(name=msg))
        notify_admin(f"Lead Name: {msg}\nWhatsApp: {wa_id}")
        return

    # 2️⃣ Stage: Menu Selection
    if stage == "menu":
        choice = msg.lower()

        if choice in ["1", "website", "web"]:
            prof["service"] = "website"
            prof["stage"] = "collect_budget"
            save_profile(wa_id, prof)
            _wa_send(wa_id,
                "Great! 🧱 *Website Development*\n"
                "To guide you properly, what's your *budget range*?\n"
                "Example: 100k–300k"
            )
            return

        if choice in ["2", "bot", "automation", "whatsapp"]:
            prof["service"] = "bot"
            prof["stage"] = "collect_budget"
            save_profile(wa_id, prof)
            _wa_send(wa_id,
                "🤖 *WhatsApp Automation Bot*\n"
                "What’s your *budget range* for automation?\n"
                "Example: 50k–200k"
            )
            return

        if choice in ["3", "training", "learn", "course"]:
            prof["service"] = "training"
            prof["stage"] = "collect_email"
            save_profile(wa_id, prof)
            _wa_send(wa_id,
                "🚀 *Tech Training (SE / Full-Stack)*\n"
                "Drop your *email* so we can send the training brochure."
            )
            return

        if choice in ["4", "custom", "software", "api"]:
            prof["service"] = "custom"
            prof["stage"] = "collect_requirements"
            save_profile(wa_id, prof)
            _wa_send(wa_id,
                "🧩 *Custom Software*\n"
                "Describe your project in 1–2 sentences."
            )
            return

        if choice in ["5", "human", "agent", "real person"]:
            prof["human_mode"] = True
            save_profile(wa_id, prof)
            _wa_send(wa_id, HUMAN_ESC_MSG)
            notify_admin(f"Lead Requested HUMAN:\nName: {prof['name']}\nWA: {wa_id}")
            return

        _wa_send(wa_id, "Please choose a number 1–5.")
        _wa_send(wa_id, MENU.format(name=prof["name"]))
        return

    # 3️⃣ Stage: Budget Collection
    if stage == "collect_budget":
        prof["budget"] = msg
        prof["stage"] = "collect_timeline"
        save_profile(wa_id, prof)
        _wa_send(wa_id, "Noted! What's your *timeline*?\nExample: 1–2 weeks")
        return

    # 4️⃣ Stage: Timeline Collection
    if stage == "collect_timeline":
        prof["timeline"] = msg
        prof["stage"] = "collect_email"
        save_profile(wa_id, prof)
        _wa_send(wa_id, "Perfect! Lastly, what's your *email address*?")
        return

    # 5️⃣ Stage: Email Collection
    if stage == "collect_email":
        prof["email"] = msg
        prof["stage"] = "ai_chat"
        save_profile(wa_id, prof)

        _wa_send(wa_id,
            "🎉 Awesome! I'm preparing a quick summary...\n"
            "Ask me *anything* about pricing, development, timelines, or your project."
        )

        notify_admin(
            f"🔥 New Qualified Lead\n"
            f"Name: {prof['name']}\n"
            f"Service: {prof['service']}\n"
            f"Budget: {prof['budget']}\n"
            f"Timeline: {prof['timeline']}\n"
            f"Email: {prof['email']}\n"
            f"WA: {wa_id}"
        )
        return

    # 6️⃣ Stage: AI Chat Mode
    if stage == "ai_chat":
        ai_msg = ai_callback(msg, wa_id, prof["name"])
        ai_msg = clean_text(ai_msg)
        _wa_send(wa_id, ai_msg)
        return
