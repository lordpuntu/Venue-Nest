from flask import Flask, jsonify
from flask_cors import CORS

from app.config import Config
from app.extensions import db, migrate


def create_app(config_object=Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_object)

    CORS(
        app,
        resources={r"/api/*": {"origins": app.config["ALLOWED_ORIGINS"]}},
        supports_credentials=True,
    )

    db.init_app(app)
    migrate.init_app(app, db)

    # Import models so SQLAlchemy metadata is populated
    from app import models  # noqa: F401

    from app.routes.auth import auth_bp
    from app.routes.halls import halls_bp
    from app.routes.bookings import bookings_bp
    from app.routes.otp import otp_bp
    from app.routes.documents import documents_bp
    from app.routes.payments import payments_bp
    from app.routes.notifications import notifications_bp
    from app.routes.fraud import fraud_bp
    from app.routes.elevenlabs_webhooks import elevenlabs_bp
    from app.routes.reviews import reviews_bp
    from app.routes.contact import contact_bp
    from app.routes.owner import owner_bp
    from app.routes.admin import admin_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(halls_bp)
    app.register_blueprint(bookings_bp)
    app.register_blueprint(otp_bp)
    app.register_blueprint(documents_bp)
    app.register_blueprint(payments_bp)
    app.register_blueprint(notifications_bp)
    app.register_blueprint(fraud_bp)
    app.register_blueprint(elevenlabs_bp)
    app.register_blueprint(reviews_bp)
    app.register_blueprint(contact_bp)
    app.register_blueprint(owner_bp)
    app.register_blueprint(admin_bp)

    @app.after_request
    def apply_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "service": "venuenest-api"}), 200

    @app.errorhandler(413)
    def handle_file_too_large(_err):
        return jsonify({"error": "Uploaded file exceeds maximum allowed size."}), 413

    return app
