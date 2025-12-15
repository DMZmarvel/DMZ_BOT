import shelve
from contextlib import contextmanager

DB_PATH = "users_db"

@contextmanager
def _open():
    db = shelve.open(DB_PATH, writeback=True)
    try:
        yield db
    finally:
        db.close()

def get_profile(wa_id):
    with _open() as db:
        return db.get(wa_id)

def save_profile(wa_id, profile: dict):
    with _open() as db:
        db[wa_id] = profile

def ensure_profile(wa_id):
    with _open() as db:
        if wa_id not in db:
            db[wa_id] = {
                "stage": "awaiting_name",
                "name": None,
                "service": None,
                "budget": None,
                "timeline": None,
                "email": None,
                "human_mode": False,
            }
        return db[wa_id]
