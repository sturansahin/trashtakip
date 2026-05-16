"""
Seed data için gerçek password hash'leri üretir.
Kullanım: python generate_hashes.py
"""
from werkzeug.security import generate_password_hash

passwords = {
    'admin': 'Admin@2026!',
    'operator1': 'Ops@2026!',
    'operator2': 'Ops@2026!',
    'driver1': 'Driver@2026!',
    'driver2': 'Driver@2026!',
    'driver3': 'Driver@2026!',
    'driver4': 'Driver@2026!',
    'driver5': 'Driver@2026!',
    'viewer1': 'View@2026!',
    'viewer2': 'View@2026!',
}

print("-- Gerçek password hash'leri (seed.sql için)")
print("-- Üretim zamanı: otomatik")
print()
for username, password in passwords.items():
    h = generate_password_hash(password, method='pbkdf2:sha256', salt_length=16)
    print(f"-- {username}: {password}")
    print(f"-- Hash: {h}")
    print()
