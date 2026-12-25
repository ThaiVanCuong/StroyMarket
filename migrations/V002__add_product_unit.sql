ALTER TABLE products
ADD COLUMN unit TEXT NOT NULL DEFAULT 'не указано';

UPDATE products
SET unit = CASE id
    WHEN 1 THEN 'мешок'
    WHEN 2 THEN 'шт.'
    WHEN 3 THEN 'м³'
    WHEN 4 THEN 'м'
    ELSE unit
END;