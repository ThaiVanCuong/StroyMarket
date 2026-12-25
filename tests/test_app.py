import re
import sqlite3

from contextlib import closing


def test_application_start(catalog_client):
    response = catalog_client.get("/health")

    assert response.status_code == 200

    assert response.get_json() == {
        "application": "StroyMarket",
        "status": "ok"
    }


def test_tc01_open_catalog(catalog_client):
    response = catalog_client.get("/")

    assert response.status_code == 200

    html = response.get_data(as_text=True)

    assert html.count('class="product-card"') == 4


def test_tc02_product_data_and_prices(
    catalog_client, catalog_db
):
    with closing(sqlite3.connect(catalog_db)) as conn:
        products = conn.execute("""
            SELECT name, description, price_kopecks
            FROM products
            ORDER BY id
        """).fetchall()

    assert len(products) == 4

    response = catalog_client.get("/")

    assert response.status_code == 200

    html = response.get_data(as_text=True)

    cards = re.findall(
        r'<article class="product-card">(.*?)</article>',
        html,
        re.DOTALL
    )

    assert len(cards) == len(products)

    expected_prices = [
        "550,00 ₽",
        "25,00 ₽",
        "1 200,00 ₽",
        "180,00 ₽"
    ]

    for card, product, expected_price in zip(
        cards, products, expected_prices
    ):
        name, description, price_kopecks = product

        assert name in card
        assert description in card
        assert expected_price in card



def test_catalog_reads_database(
    catalog_client, catalog_db
):
    with closing(sqlite3.connect(catalog_db)) as conn:
        conn.execute("""
            UPDATE products
            SET name = ?,
                description = ?,
                price_kopecks = ?,
                unit = ?
            WHERE id = 1
        """, (
            "Тестовый товар",
            "Изменённое описание",
            12345,
            "кг"
        ))

        conn.commit()

    response = catalog_client.get("/")

    assert response.status_code == 200

    html = response.get_data(as_text=True)

    assert "Тестовый товар" in html
    assert "Изменённое описание" in html
    assert "123,45 ₽" in html
    assert '<span class="unit">/ кг</span>' in html
    assert "Цемент М500" not in html

def test_catalog_displays_product_units(catalog_client):
    response = catalog_client.get("/")

    assert response.status_code == 200

    html = response.get_data(as_text=True)

    cards = re.findall(
        r'<article class="product-card">(.*?)</article>',
        html,
        re.DOTALL
    )

    expected = [
        ("Цемент М500", "мешок"),
        ("Кирпич", "шт."),
        ("Песок", "м³"),
        ("Арматура", "м"),
    ]

    assert len(cards) == len(expected)

    for card, (name, unit) in zip(cards, expected):
        assert name in card
        assert f'<span class="unit">/ {unit}</span>' in card
def test_tc02_price_preserves_kopeck(
    catalog_client, catalog_db
):
    with closing(sqlite3.connect(catalog_db)) as conn:
        conn.execute("""
            UPDATE products
            SET price_kopecks = ?
            WHERE id = 2
        """, (2501,))

        conn.commit()

    response = catalog_client.get("/")

    assert response.status_code == 200

    html = response.get_data(as_text=True)

    cards = re.findall(
        r'<article class="product-card">(.*?)</article>',
        html,
        re.DOTALL
    )

    brick_card = next(
        card for card in cards
        if "<h2>Кирпич</h2>" in card
    )

    assert "25,01 ₽" in brick_card
    assert "25,00 ₽" not in brick_card