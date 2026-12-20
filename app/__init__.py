from flask import Flask, render_template, current_app

from .config import Config
from .db import get_products


def format_price(price_kopecks):
    rubles, kopecks = divmod(price_kopecks, 100)

    rubles_text = f"{rubles:,}".replace(",", " ")

    return f"{rubles_text},{kopecks:02d}"


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)

    if test_config:
        app.config.update(test_config)

    @app.get("/")
    def index():
        products = get_products(
            current_app.config["DATABASE_PATH"]
        )

        for product in products:
            product["price_rubles"] = format_price(
                product["price_kopecks"]
            )

        return render_template(
            "catalog.html",
            products=products
        )

    @app.get("/health")
    def health():
        return {
            "application": "StroyMarket",
            "status": "ok"
        }

    return app