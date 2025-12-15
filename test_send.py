from app import create_app
from app.utils.whatsapp_utils import _wa_send

app = create_app()

with app.app_context():
    _wa_send("2349151352746", "Test message from bot")
