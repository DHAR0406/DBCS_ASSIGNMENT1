from flask import Flask
from flask_limiter.errors import RateLimitExceeded

from config import Config
from extensions import csrf, limiter

from utils.security import (
    inject_csrf_token,
    add_security_headers,
    handle_rate_limit_error
)

from routes.auth_routes import auth_bp
from routes.admin_routes import admin_bp
from routes.user_routes import user_bp
from routes.staff_routes import staff_bp
from routes.courier_routes import courier_bp


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    csrf.init_app(app)
    limiter.init_app(app)

    app.context_processor(inject_csrf_token)
    app.after_request(add_security_headers)
    app.register_error_handler(RateLimitExceeded, handle_rate_limit_error)

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(user_bp)
    app.register_blueprint(staff_bp)
    app.register_blueprint(courier_bp)

    print("CSRF is enabled in app.py")

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)