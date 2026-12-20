import sqlite3

from contextlib import closing
from app import create_app
from app.db import initialize_database


def test_application_start():
    app = create_app({"TESTING": True})
    client = app.test_client()

    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {
        "application": "StroyMarket",
        "status": "ok"
    }


def test_catalog(tmp_path):
    db_path = tmp_path / "test.sqlite3"
    initialize_database(db_path)

    app = create_app({
        "TESTING": True,
        "DATABASE_PATH": str(db_path)
    })

    client = app.test_client()
    response = client.get("/")

    assert response.status_code == 200

    html = response.get_data(as_text=True)

    assert html.count('class="product-card"') == 4

    expected_products = [
        ("Цемент М500", "Мешок 50 кг", "550,00 ₽"),
        ("Кирпич", "Красный кирпич", "25,00 ₽"),
        ("Песок", "Строительный песок", "1 200,00 ₽"),
        ("Арматура", "Диаметр 12 мм", "180,00 ₽")
    ]

    for name, description, price in expected_products:
        assert name in html
        assert description in html
        assert price in html


def test_catalog_reads_database(tmp_path):
    db_path = tmp_path / "test.sqlite3"
    initialize_database(db_path)

    with closing(sqlite3.connect(db_path)) as conn:
        conn.execute("""
            UPDATE products
            SET name = ?,
                description = ?,
                price_kopecks = ?
            WHERE id = 1
        """, (
            "Тестовый товар",
            "Изменённое описание",
            12345
        ))

        conn.commit()

    app = create_app({
        "TESTING": True,
        "DATABASE_PATH": str(db_path)
    })

    client = app.test_client()
    response = client.get("/")

    assert response.status_code == 200

    html = response.get_data(as_text=True)

    assert "Тестовый товар" in html
    assert "Изменённое описание" in html
    assert "123,45 ₽" in html
    assert "Цемент М500" not in html