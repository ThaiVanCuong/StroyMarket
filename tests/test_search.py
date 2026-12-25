import re
import sqlite3

import pytest

from contextlib import closing
from html import unescape


ALL_PRODUCTS = [
    "Цемент М500",
    "Кирпич",
    "Песок",
    "Арматура",
]


def get_card_names(html):
    names = re.findall(
        r'<article class="product-card">.*?'
        r'<h2>(.*?)</h2>.*?</article>',
        html,
        re.DOTALL
    )

    return [unescape(name.strip()) for name in names]


@pytest.mark.parametrize(
    "query, expected_names",
    [
        ("Цемент М500", ["Цемент М500"]),
        ("цем", ["Цемент М500"]),
        ("КИРПИЧ", ["Кирпич"]),
        ("песок", ["Песок"]),
        ("  арматура  ", ["Арматура"]),
        ("", ALL_PRODUCTS),
        ("   ", ALL_PRODUCTS),
        ("Дерево", []),
        ("р", ["Кирпич", "Арматура"]),
        ("Мешок", []),
        ("%", []),
        ("' OR 1=1 --", []),
    ],
    ids=[
        "full_name",
        "partial_name",
        "uppercase_cyrillic",
        "lowercase_cyrillic",
        "trim_spaces",
        "empty_query",
        "whitespace_query",
        "no_results",
        "multiple_results",
        "name_only",
        "special_character",
        "sql_like_input",
    ]
)
def test_search_results(
    catalog_client, query, expected_names
):
    response = catalog_client.get(
        "/",
        query_string={"q": query}
    )

    assert response.status_code == 200

    html = response.get_data(as_text=True)

    assert get_card_names(html) == expected_names

    if not expected_names:
        assert "Товары не найдены." in html

    elif query.strip():
        assert (
            f"Найдено товаров: {len(expected_names)}"
            in html
        )

    else:
        assert "Товаров в каталоге: 4" in html


def test_search_form_and_reset(catalog_client):
    response = catalog_client.get(
        "/",
        query_string={"q": "цем"}
    )

    assert response.status_code == 200

    html = response.get_data(as_text=True)

    assert 'name="q"' in html
    assert 'value="цем"' in html
    assert "Найти" in html
    assert "Сбросить" in html

    assert re.search(
        r'<a\s+href="/"\s+class="reset-button">',
        html
    )

    reset_response = catalog_client.get("/")

    assert reset_response.status_code == 200

    assert get_card_names(
        reset_response.get_data(as_text=True)
    ) == ALL_PRODUCTS


def test_search_preserves_product_details(catalog_client):
    response = catalog_client.get(
        "/",
        query_string={"q": "цемент"}
    )

    assert response.status_code == 200

    html = response.get_data(as_text=True)

    assert get_card_names(html) == ["Цемент М500"]

    assert "Мешок 50 кг" in html
    assert "550,00 ₽" in html
    assert '<span class="unit">/ мешок</span>' in html


def test_search_reads_database(
    catalog_client, catalog_db
):
    with closing(sqlite3.connect(catalog_db)) as conn:
        conn.execute("""
            UPDATE products
            SET name = ?
            WHERE id = 2
        """, ("Тестовый блок",))

        conn.commit()

    response = catalog_client.get(
        "/",
        query_string={"q": "БЛОК"}
    )

    assert response.status_code == 200

    assert get_card_names(
        response.get_data(as_text=True)
    ) == ["Тестовый блок"]

    response = catalog_client.get(
        "/",
        query_string={"q": "кирпич"}
    )

    assert response.status_code == 200

    assert get_card_names(
        response.get_data(as_text=True)
    ) == []


def test_search_does_not_change_database(
    catalog_client, catalog_db
):
    def snapshot():
        with closing(
            sqlite3.connect(catalog_db)
        ) as conn:
            return tuple(conn.iterdump())

    before = snapshot()

    queries = [
        "цемент",
        "КИРПИЧ",
        "Дерево",
        "",
        "   ",
        "' OR 1=1 --",
    ]

    for query in queries:
        response = catalog_client.get(
            "/",
            query_string={"q": query}
        )

        assert response.status_code == 200

    after = snapshot()

    assert before == after

    with closing(sqlite3.connect(catalog_db)) as conn:
        assert conn.execute(
            "SELECT COUNT(*) FROM products"
        ).fetchone()[0] == 4

        assert conn.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0] == "ok"