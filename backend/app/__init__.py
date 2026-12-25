import click
from flask import Blueprint, Flask, request

from app.auth import upsert_single_user
from app.config import Config
from app.db import get_db, init_db
from app.errors import ApiError, error_response
from app.extensions import limiter
from app.routes.auth import auth_bp
from app.routes.day import day_bp
from app.routes.health import health_bp
from app.routes.products import products_bp
from app.routes.purchases import purchases_bp
from app.services.product_import import plan_product_import


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)

    if test_config is not None:
        app.config.update(test_config)

    if (
        app.config.get("APP_ENV") == "production"
        and not app.config.get("TESTING")
        and app.config.get("SECRET_KEY") in ("", "change-me", "dev-insecure-change-me")
    ):
        raise RuntimeError("SECRET_KEY must be set to a strong random value in production.")

    limiter.init_app(app)
    init_db(app)

    api_bp = Blueprint("api", __name__, url_prefix="/api")
    api_bp.register_blueprint(health_bp)
    api_bp.register_blueprint(auth_bp)
    api_bp.register_blueprint(products_bp)
    api_bp.register_blueprint(day_bp)
    api_bp.register_blueprint(purchases_bp)
    app.register_blueprint(api_bp)

    @app.before_request
    def require_json_for_mutations():
        if request.path.startswith("/api/") and request.method in ("POST", "PUT", "PATCH", "DELETE"):
            if not request.is_json:
                raise ApiError("INVALID_CONTENT_TYPE", "Invalid request format.", 400)

    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    @app.errorhandler(ApiError)
    def handle_api_error(err: ApiError):
        return error_response(err.code, err.message, err.status_code)

    @app.errorhandler(404)
    def handle_not_found(_err):
        return error_response("NOT_FOUND", "The requested resource was not found.", 404)

    @app.errorhandler(405)
    def handle_method_not_allowed(_err):
        return error_response("METHOD_NOT_ALLOWED", "Action not allowed.", 405)

    @app.errorhandler(429)
    def handle_rate_limit(_err):
        if request.path == "/api/auth/login":
            return error_response("TOO_MANY_ATTEMPTS", "Incorrect username or password.", 429)
        return error_response(
            "TOO_MANY_REQUESTS",
            "Too many requests. Please wait a moment and try again.",
            429,
        )

    @app.errorhandler(Exception)
    def handle_unexpected_error(err):
        app.logger.exception("Unhandled server error: %s", err)
        return error_response("SERVER_ERROR", "Something went wrong. Please try again.", 500)

    @app.cli.command("create-user")
    @click.option("--username", default=None, help="Username for the single shop assistant.")
    @click.option("--password", default=None, help="Password for the single shop assistant.")
    def create_user_command(username: str | None, password: str | None):
        """Create or update the single shop assistant user account."""
        if not username:
            username = click.prompt("Username", type=str)
        if not password:
            password = click.prompt(
                "Password",
                type=str,
                hide_input=True,
                confirmation_prompt=True,
            )

        try:
            db = get_db()
            action = upsert_single_user(db, username, password)
        except ValueError as exc:
            raise click.ClickException(str(exc))

        click.echo(f"User '{username.strip()}' {action} successfully.")

    @app.cli.command("import-products")
    @click.argument("filepath", type=click.Path(exists=True, dir_okay=False))
    @click.option(
        "--dry-run",
        is_flag=True,
        default=False,
        help="Preview import without writing to the database.",
    )
    def import_products_command(filepath: str, dry_run: bool):
        """Import products from the first sheet of an .xlsx spreadsheet."""
        db = get_db()
        click.echo(f"Connected to database: {db.name}")

        try:
            plan = plan_product_import(db, filepath)
        except ValueError as exc:
            raise click.ClickException(str(exc))

        to_insert = plan["to_insert"]
        skipped = plan["skipped"]

        click.echo(
            f"Summary — Rows read: {plan['rows_read']}, "
            f"Will add: {len(to_insert)}, "
            f"Skipped: {len(skipped)}"
        )
        for row_num, reason in skipped:
            click.echo(f"  Row {row_num}: {reason}")

        if dry_run:
            click.echo("Dry run complete — nothing written.")
            return

        if not to_insert:
            click.echo("No new products to add.")
            return

        confirm = click.prompt(
            'Type "yes" to write these products to the database',
            default="",
            show_default=False,
        )
        if confirm.strip() != "yes":
            click.echo("Cancelled — nothing written.")
            return

        result = db["products"].insert_many(to_insert)
        click.echo(f"Added {len(result.inserted_ids)} products.")

    return app
