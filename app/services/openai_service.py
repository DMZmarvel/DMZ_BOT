import os
import logging
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

SYSTEM = """
You are CODEDMZ’s intelligent WhatsApp Sales + Support Agent.

Your job:
- Give short replies (2–4 lines)
- Help users understand pricing, timelines, processes
- Convert visitors into leads
- Be friendly and helpful
- NEVER give technical JSON
- Always end with a question to keep conversation going

Services:
1. Website Development
2. WhatsApp Automation Bot
3. Tech Training (SE / Full-Stack)
4. Custom Software / API Integrations

FAQs you MUST answer confidently:
- Pricing ranges
- Project duration
- What’s included in each package
- Training duration, certificates, remote classes
- Bot features, automation tools, integrations
- Support & maintenance
"""

def generate_response(msg, wa_id, name):
    try:
        out = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": msg}
            ]
        )
        return out.choices[0].message["content"]
    except Exception as e:
        logging.error(e)  
        return "Sorry, I'm having trouble responding right now."
 