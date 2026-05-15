"""
Akıllı Belediye – Çöp Kamyonu Takip Sistemi
Flask Uygulama Fabrikası (Application Factory Pattern)
"""
import os
from flask import Flask, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

from config import config

# Uzantı örnekleri (uygulama dışında oluşturuluyor)
db = SQLAlchemy()
limiter = Limiter(key_func=get_remote_address)


def create_app(config_name=None):
    """
    Uygulama fabrikası.
    Her çağrıda izole bir Flask uygulaması döndürür.
    Test, development ve production için farklı config kullanılabilir.
    """
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')

    app = Flask(__name__)
    app.config.from_object(config[config_name])

    # Uzantıları başlat
    db.init_app(app)
    CORS(app, origins=app.config['CORS_ORIGINS'])
    limiter.init_app(app)

    # Güvenlik başlıkları
    @app.after_request
    def set_security_headers(response):
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['X-XSS-Protection'] = '1; mode=block'
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        if not app.debug:
            response.headers['Strict-Transport-Security'] = (
                'max-age=31536000; includeSubDomains'
            )
        return response

    # Blueprint'leri kaydet
    _register_blueprints(app)

    # Hata işleyicileri
    _register_error_handlers(app)

    return app


def _register_blueprints(app):
    """Tüm Blueprint'leri uygulamaya kaydet."""
    from routes.auth_routes import auth_bp
    from routes.user_routes import user_bp
    from routes.truck_routes import truck_bp
    from routes.driver_routes import driver_bp
    from routes.route_routes import route_bp
    from routes.assignment_routes import assignment_bp
    from routes.gps_routes import gps_bp
    from routes.collection_routes import collection_bp
    from routes.report_routes import report_bp
    from routes.health_routes import health_bp

    app.register_blueprint(auth_bp,       url_prefix='/api/auth')
    app.register_blueprint(user_bp,        url_prefix='/api/users')
    app.register_blueprint(truck_bp,       url_prefix='/api/trucks')
    app.register_blueprint(driver_bp,      url_prefix='/api/drivers')
    app.register_blueprint(route_bp,       url_prefix='/api/routes')
    app.register_blueprint(assignment_bp,  url_prefix='/api/assignments')
    app.register_blueprint(gps_bp,         url_prefix='/api/trucks')
    app.register_blueprint(collection_bp,  url_prefix='/api/collections')
    app.register_blueprint(report_bp,      url_prefix='/api/reports')
    app.register_blueprint(health_bp,      url_prefix='/api')


def _register_error_handlers(app):
    """Global hata işleyicileri."""

    @app.errorhandler(400)
    def bad_request(e):
        return jsonify({'success': False, 'error': {'code': 'BAD_REQUEST', 'message': str(e)}}), 400

    @app.errorhandler(401)
    def unauthorized(e):
        return jsonify({'success': False, 'error': {'code': 'UNAUTHORIZED', 'message': 'Kimlik doğrulama gerekli'}}), 401

    @app.errorhandler(403)
    def forbidden(e):
        return jsonify({'success': False, 'error': {'code': 'FORBIDDEN', 'message': 'Yetersiz yetki'}}), 403

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({'success': False, 'error': {'code': 'NOT_FOUND', 'message': 'Kaynak bulunamadı'}}), 404

    @app.errorhandler(429)
    def rate_limit_exceeded(e):
        return jsonify({'success': False, 'error': {'code': 'RATE_LIMIT', 'message': 'Çok fazla istek. Lütfen bekleyin.'}}), 429

    @app.errorhandler(500)
    def internal_error(e):
        db.session.rollback()
        return jsonify({'success': False, 'error': {'code': 'INTERNAL_ERROR', 'message': 'Sunucu hatası'}}), 500


if __name__ == '__main__':
    app = create_app('development')
    app.run(host='0.0.0.0', port=5000, debug=True)
