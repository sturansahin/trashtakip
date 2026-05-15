"""
Akıllı Belediye – Çöp Kamyonu Takip Sistemi
WSGI Entry Point (Gunicorn için)
"""
from app import create_app

app = create_app()

if __name__ == '__main__':
    app.run()
