-- TSIS 1: расширенная модель данных.
-- Скрипт идемпотентный: его можно запускать повторно и поверх схемы Practice 7/8.

-- Базовая таблица (если её ещё нет). phone оставлен для совместимости
-- с функциями Practice 8 и сделан необязательным.
CREATE TABLE IF NOT EXISTS contacts (
    id    SERIAL PRIMARY KEY,
    name  VARCHAR(100) NOT NULL,
    phone VARCHAR(20)
);
ALTER TABLE contacts ALTER COLUMN phone DROP NOT NULL;

-- 3.1.4 Группы
CREATE TABLE IF NOT EXISTS groups (
    id   SERIAL PRIMARY KEY,
    name VARCHAR(50) UNIQUE NOT NULL
);

INSERT INTO groups (name) VALUES ('Family'), ('Work'), ('Friend'), ('Other')
ON CONFLICT (name) DO NOTHING;

-- 3.1.2 email, 3.1.3 birthday, группа, дата добавления (для сортировки)
ALTER TABLE contacts
    ADD COLUMN IF NOT EXISTS email      VARCHAR(100),
    ADD COLUMN IF NOT EXISTS birthday   DATE,
    ADD COLUMN IF NOT EXISTS group_id   INTEGER REFERENCES groups(id),
    ADD COLUMN IF NOT EXISTS created_at TIMESTAMP NOT NULL DEFAULT now();

-- 3.1.1 Несколько телефонов на контакт (1-to-many)
CREATE TABLE IF NOT EXISTS phones (
    id         SERIAL PRIMARY KEY,
    contact_id INTEGER     NOT NULL REFERENCES contacts(id) ON DELETE CASCADE,
    phone      VARCHAR(20) NOT NULL,
    type       VARCHAR(10) CHECK (type IN ('home', 'work', 'mobile')),
    UNIQUE (contact_id, phone)
);

-- Перенос старых телефонов из contacts.phone в phones (как 'mobile')
INSERT INTO phones (contact_id, phone, type)
SELECT id, phone, 'mobile' FROM contacts WHERE phone IS NOT NULL
ON CONFLICT (contact_id, phone) DO NOTHING;
