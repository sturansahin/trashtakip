"""
Akıllı Belediye – Çöp Kamyonu Takip Sistemi
Uygulama Yapılandırması
"""
import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Temel yapılandırma"""
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-change-in-production')
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'jwt-secret-change-in-production')
    JWT_ACCESS_TOKEN_EXPIRES = 3600          # 1 saat
    JWT_REFRESH_TOKEN_EXPIRES = 7 * 24 * 3600  # 7 gün

    # Veritabanı
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL',
        'mysql+pymysql://akilli_belediye_user:AkilliBelediye2026!@localhost:3306/akilli_belediye'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_POOL_SIZE = 10
    SQLALCHEMY_POOL_TIMEOUT = 30
    SQLALCHEMY_POOL_RECYCLE = 3600
    SQLALCHEMY_MAX_OVERFLOW = 20

    # OpenRouteService
    ORS_API_KEY = os.environ.get('ORS_API_KEY', '')
    ORS_BASE_URL = 'https://api.openrouteservice.org/v2'
    ALLOW_LOCAL_ROUTE_FALLBACK = os.environ.get(
        'ALLOW_LOCAL_ROUTE_FALLBACK', 'false'
    ).lower() in ('1', 'true', 'yes')

    # CORS
    CORS_ORIGINS = os.environ.get('CORS_ORIGINS', 'http://localhost:8080').split(',')

    # Rate Limiting
    RATELIMIT_STORAGE_URL = 'memory://'
    RATELIMIT_DEFAULT = '100/minute'

    # Hesap Kilitleme
    MAX_FAILED_LOGIN_ATTEMPTS = 5
    ACCOUNT_LOCK_DURATION_MINUTES = 15

    # GPS Simülasyon
    GPS_UPDATE_INTERVAL_SECONDS = 2
    GPS_SEGMENT_DURATION_SECONDS = 4


class DevelopmentConfig(Config):
    """Geliştirme ortamı"""
    DEBUG = True
    SQLALCHEMY_ECHO = True  # SQL sorgularını logla


class ProductionConfig(Config):
    """Production ortamı"""
    DEBUG = False
    SQLALCHEMY_ECHO = False

    # Production'da daha sıkı ayarlar
    SQLALCHEMY_POOL_SIZE = 20
    SQLALCHEMY_MAX_OVERFLOW = 40


class TestingConfig(Config):
    """Test ortamı"""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False
    RATELIMIT_ENABLED = False


config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}
