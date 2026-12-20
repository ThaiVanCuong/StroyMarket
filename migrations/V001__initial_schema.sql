CREATE TABLE products (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT NOT NULL,
    price_kopecks INTEGER NOT NULL
        CHECK (typeof(price_kopecks) = 'integer'
               AND price_kopecks >= 0)
);

INSERT INTO products (id, name, description, price_kopecks)
VALUES
    (1, 'Цемент М500', 'Мешок 50 кг', 55000),
    (2, 'Кирпич', 'Красный кирпич', 2500),
    (3, 'Песок', 'Строительный песок', 120000),
    (4, 'Арматура', 'Диаметр 12 мм', 18000);