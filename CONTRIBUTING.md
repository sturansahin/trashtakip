# 🤝 Katkı Kılavuzu – CONTRIBUTING.md

## Başlamadan Önce

1. `README.md` ve `docs/IMPLEMENTATION.md` dosyalarını okuyun
2. Bir issue oluşturun veya mevcut bir issue'yu üstlenin
3. Aşağıdaki kurallara uyun

---

## Geliştirme Ortamı

```bash
# 1. Repo'yu fork et ve klonla
git clone https://github.com/your-username/akilli-belediye.git
cd akilli-belediye

# 2. Backend kurulumu
cd backend
python -m venv venv
venv\Scripts\activate       # Windows
pip install -r requirements.txt
pip install pytest pytest-cov pytest-flask

# 3. .env dosyasını oluştur
cp .env.example .env
# Gerekli değerleri doldur

# 4. Veritabanını hazırla
mysql -u root -p < database/schema.sql
mysql -u root -p akilli_belediye < database/seed.sql

# 5. Geliştirme sunucusunu başlat
flask --app app run --debug
```

---

## Branch Adlandırma

| Tür | Format | Örnek |
|-----|--------|-------|
| Yeni özellik | `feature/kisa-aciklama` | `feature/driver-panel` |
| Hata düzeltme | `fix/kisa-aciklama` | `fix/jwt-refresh-bug` |
| Döküman | `docs/kisa-aciklama` | `docs/api-examples` |
| Refactoring | `refactor/kisa-aciklama` | `refactor/auth-service` |

```bash
git checkout -b feature/yeni-ozellik
```

---

## Commit Mesajı Standartları

[Conventional Commits](https://www.conventionalcommits.org/) formatı kullanılır:

```
<tip>(<kapsam>): <kısa açıklama>

[opsiyonel gövde]

[opsiyonel footer]
```

**Tipler:**

| Tip | Açıklama |
|-----|----------|
| `feat` | Yeni özellik |
| `fix` | Hata düzeltme |
| `docs` | Sadece döküman değişikliği |
| `refactor` | Davranış değiştirmeyen kod değişikliği |
| `test` | Test ekleme veya düzeltme |
| `chore` | Bağımlılık güncelleme, build ayarları |

**Örnekler:**
```
feat(auth): add refresh token rotation
fix(trucks): prevent duplicate plate registration
docs(api): add pagination response examples
test(rbac): add driver access restriction tests
```

---

## Pull Request Süreci

1. Branch'inizi güncel tutun:
   ```bash
   git fetch origin
   git rebase origin/main
   ```

2. Testlerin geçtiğinden emin olun:
   ```bash
   pytest --cov=. --cov-fail-under=70
   ```

3. PR başlığı commit formatına uygun olsun: `feat(scope): description`

4. PR açıklamasına şunları yazın:
   - Ne değişti ve neden
   - Test nasıl çalıştırılır
   - Breaking change varsa belirt

5. En az 1 reviewer onayı gereklidir

---

## Kod Standartları

- **Python**: PEP 8, max satır uzunluğu 100 karakter
- **SQL**: Tablo ve kolon adları PascalCase/camelCase (şemaya uygun)
- **Docstring**: Tüm public fonksiyon ve sınıflarda zorunlu
- **Linting**: `flake8` veya `ruff` kullanın

```python
# ✅ Doğru
def authenticate_user(username: str, password: str) -> tuple:
    """
    Kullanıcıyı doğrular ve token üretir.

    Args:
        username: Kullanıcı adı
        password: Düz metin şifre

    Returns:
        (access_token, refresh_token, error_message) tuple
    """
    ...

# ❌ Yanlış
def auth(u, p):
    ...
```

---

## Issue Şablonu

Hata bildirirken şunları ekleyin:
- Ortam (OS, Python versiyonu, Flask versiyonu)
- Beklenen davranış
- Gerçekleşen davranış
- Yeniden üretme adımları
- Hata logu (varsa)
