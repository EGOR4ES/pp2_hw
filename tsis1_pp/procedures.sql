-- 2. Upsert: вставить нового или обновить телефон существующего
CREATE OR REPLACE PROCEDURE upsert_contact(p_name VARCHAR, p_phone VARCHAR)
LANGUAGE plpgsql AS $$
BEGIN
    IF EXISTS (SELECT 1 FROM contacts WHERE name = p_name) THEN
        UPDATE contacts SET phone = p_phone WHERE name = p_name;
    ELSE
        INSERT INTO contacts(name, phone) VALUES (p_name, p_phone);
    END IF;
END;
$$;

-- 3. Массовая вставка с проверкой телефона.
-- Возвращает (через INOUT) список некорректных данных вида 'имя:телефон'.
-- Корректный телефон: необязательный '+', затем 10-15 цифр.
CREATE OR REPLACE PROCEDURE insert_many_contacts(
    p_names  VARCHAR[],
    p_phones VARCHAR[],
    INOUT p_invalid TEXT[]
)
LANGUAGE plpgsql AS $$
DECLARE
    i INT;
    n INT := COALESCE(array_length(p_names, 1), 0);
BEGIN
    p_invalid := ARRAY[]::TEXT[];

    IF n <> COALESCE(array_length(p_phones, 1), 0) THEN
        RAISE EXCEPTION 'names and phones arrays must have the same length';
    END IF;

    FOR i IN 1..n LOOP
        IF p_names[i] IS NULL OR btrim(p_names[i]) = ''
           OR p_phones[i] IS NULL OR p_phones[i] !~ '^\+?[0-9]{10,15}$' THEN
            p_invalid := p_invalid || (COALESCE(p_names[i], 'NULL') || ':' || COALESCE(p_phones[i], 'NULL'));
        ELSE
            CALL upsert_contact(p_names[i], p_phones[i]);
        END IF;
    END LOOP;
END;
$$;

-- 5. Удаление по имени или телефону
CREATE OR REPLACE PROCEDURE delete_contact(p_value VARCHAR)
LANGUAGE plpgsql AS $$
BEGIN
    DELETE FROM contacts WHERE name = p_value OR phone = p_value;
    IF NOT FOUND THEN
        RAISE NOTICE 'No contact found for "%"', p_value;
    END IF;
END;
$$;


-- ======================= TSIS 1: новые объекты =======================

-- 3.4.1 Добавить телефон существующему контакту
CREATE OR REPLACE PROCEDURE add_phone(
    p_contact_name VARCHAR,
    p_phone        VARCHAR,
    p_type         VARCHAR
)
LANGUAGE plpgsql AS $$
DECLARE
    v_id INT;
BEGIN
    IF p_type IS NULL OR p_type NOT IN ('home', 'work', 'mobile') THEN
        RAISE EXCEPTION 'Invalid phone type "%": use home, work or mobile', p_type;
    END IF;

    SELECT id INTO v_id FROM contacts WHERE name = p_contact_name ORDER BY id LIMIT 1;
    IF v_id IS NULL THEN
        RAISE EXCEPTION 'Contact "%" not found', p_contact_name;
    END IF;

    INSERT INTO phones (contact_id, phone, type) VALUES (v_id, p_phone, p_type);
END;
$$;

-- 3.4.2 Перенести контакт в группу (группа создаётся, если её нет)
CREATE OR REPLACE PROCEDURE move_to_group(
    p_contact_name VARCHAR,
    p_group_name   VARCHAR
)
LANGUAGE plpgsql AS $$
DECLARE
    v_cid INT;
    v_gid INT;
BEGIN
    SELECT id INTO v_cid FROM contacts WHERE name = p_contact_name ORDER BY id LIMIT 1;
    IF v_cid IS NULL THEN
        RAISE EXCEPTION 'Contact "%" not found', p_contact_name;
    END IF;

    SELECT id INTO v_gid FROM groups WHERE lower(name) = lower(p_group_name);
    IF v_gid IS NULL THEN
        INSERT INTO groups (name) VALUES (p_group_name) RETURNING id INTO v_gid;
    END IF;

    UPDATE contacts SET group_id = v_gid WHERE id = v_cid;
END;
$$;

-- 3.4.3 Расширенный поиск: имя, email, birthday, группа и ВСЕ телефоны
CREATE OR REPLACE FUNCTION search_contacts(p_query TEXT)
RETURNS TABLE(id INT, name VARCHAR, email VARCHAR, birthday DATE,
              group_name VARCHAR, phones TEXT) AS $$
BEGIN
    RETURN QUERY
    SELECT c.id, c.name, c.email, c.birthday, g.name,
           (SELECT string_agg(p.phone || ' (' || p.type || ')', ', ' ORDER BY p.id)
            FROM phones p WHERE p.contact_id = c.id)
    FROM contacts c
    LEFT JOIN groups g ON g.id = c.group_id
    WHERE c.name          ILIKE '%' || p_query || '%'
       OR c.email         ILIKE '%' || p_query || '%'
       OR c.birthday::text ILIKE '%' || p_query || '%'
       OR g.name          ILIKE '%' || p_query || '%'
       OR EXISTS (SELECT 1 FROM phones p
                  WHERE p.contact_id = c.id AND p.phone ILIKE '%' || p_query || '%')
    ORDER BY c.id;
END;
$$ LANGUAGE plpgsql;
