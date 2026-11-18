import csv
import json
from contextlib import contextmanager
from datetime import date

import psycopg2

from connect import get_connection, run_sql_file

CSV_FILE = "contacts.csv"
JSON_FILE = "contacts.json"
PHONE_TYPES = ("home", "work", "mobile")

# Контакт + группа + все телефоны одной строкой
SELECT_CONTACTS = """
    SELECT c.id, c.name, c.email, c.birthday, g.name,
           (SELECT string_agg(p.phone || ' (' || p.type || ')', ', ' ORDER BY p.id)
            FROM phones p WHERE p.contact_id = c.id)
    FROM contacts c
    LEFT JOIN groups g ON g.id = c.group_id
"""

SORT_OPTIONS = {
    "1": ("name", "c.name"),
    "2": ("birthday", "c.birthday NULLS LAST, c.name"),
    "3": ("date added", "c.created_at, c.id"),
}


# ---------------------------------------------------------------- helpers
@contextmanager
def transaction(conn):
    """connect.py включает autocommit; для импортов нужна одна транзакция."""
    conn.autocommit = False
    try:
        yield
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.autocommit = True


def parse_date(value):
    value = (value or "").strip()
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        print(f"  ! invalid date '{value}' (expected YYYY-MM-DD) - ignored")
        return None


def norm_type(value):
    value = (value or "").strip().lower()
    return value if value in PHONE_TYPES else "mobile"


def print_contacts(rows):
    if not rows:
        print("No contacts found.")
        return
    print(f"{'ID':>4} | {'Name':<22} | {'Email':<26} | {'Birthday':<10} | {'Group':<7} | Phones")
    print("-" * 105)
    for cid, name, email, bday, grp, phones in rows:
        print(f"{cid:>4} | {name:<22} | {(email or '-'):<26} | "
              f"{str(bday or '-'):<10} | {(grp or '-'):<7} | {phones or '-'}")


def fetch_contacts(conn, where="", params=(), order="c.id"):
    # order приходит только из белого списка SORT_OPTIONS / констант
    sql = f"{SELECT_CONTACTS} {where} ORDER BY {order}"
    with conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def get_group_id(cur, name):
    name = (name or "").strip()
    if not name:
        return None
    cur.execute("SELECT id FROM groups WHERE lower(name) = lower(%s)", (name,))
    row = cur.fetchone()
    if row:
        return row[0]
    cur.execute("INSERT INTO groups (name) VALUES (%s) RETURNING id", (name,))
    return cur.fetchone()[0]


def find_contact(cur, name):
    cur.execute("SELECT id FROM contacts WHERE name = %s ORDER BY id LIMIT 1", (name,))
    row = cur.fetchone()
    return row[0] if row else None


def add_phone_row(cur, cid, phone, ptype):
    cur.execute(
        "INSERT INTO phones (contact_id, phone, type) VALUES (%s, %s, %s) "
        "ON CONFLICT (contact_id, phone) DO NOTHING",
        (cid, phone, norm_type(ptype)),
    )


def create_contact(cur, c):
    gid = get_group_id(cur, c.get("group"))
    cur.execute(
        "INSERT INTO contacts (name, email, birthday, group_id) "
        "VALUES (%s, %s, %s, %s) RETURNING id",
        (c["name"], c.get("email"), c.get("birthday"), gid),
    )
    cid = cur.fetchone()[0]
    for p in c.get("phones", []):
        add_phone_row(cur, cid, p["phone"], p.get("type"))
    return cid


def overwrite_contact(cur, cid, c):
    gid = get_group_id(cur, c.get("group"))
    cur.execute(
        "UPDATE contacts SET email = %s, birthday = %s, group_id = %s WHERE id = %s",
        (c.get("email"), c.get("birthday"), gid, cid),
    )
    cur.execute("DELETE FROM phones WHERE contact_id = %s", (cid,))
    for p in c.get("phones", []):
        add_phone_row(cur, cid, p["phone"], p.get("type"))


def merge_contact(cur, cid, c):
    """Для CSV: заполнить только непустые поля и добавить новые телефоны."""
    gid = get_group_id(cur, c.get("group"))
    cur.execute(
        "UPDATE contacts SET email = COALESCE(%s, email), "
        "birthday = COALESCE(%s, birthday), group_id = COALESCE(%s, group_id) "
        "WHERE id = %s",
        (c.get("email"), c.get("birthday"), gid, cid),
    )
    for p in c.get("phones", []):
        add_phone_row(cur, cid, p["phone"], p.get("type"))


# ---------------------------------------------------------------- init
def init_db(conn):
    for path in ("schema.sql", "functions.sql", "procedures.sql"):
        run_sql_file(conn, path)
    print("Schema, functions and procedures are ready.")


# ---------------------------------------------------------------- add contact
def add_contact(conn):
    name = input("Name: ").strip()
    if not name:
        print("Name cannot be empty.")
        return
    contact = {
        "name": name,
        "email": input("Email (optional): ").strip() or None,
        "birthday": parse_date(input("Birthday YYYY-MM-DD (optional): ")),
        "group": input("Group (Family/Work/Friend/Other, optional): ").strip(),
        "phones": [],
    }
    print("Phones: 'number type' (type: home/work/mobile), empty line to finish")
    while True:
        line = input("> ").strip()
        if not line:
            break
        number, _, ptype = line.partition(" ")
        contact["phones"].append({"phone": number, "type": ptype})
    with transaction(conn), conn.cursor() as cur:
        if find_contact(cur, name):
            print("A contact with this name already exists. Use 'Add phone' instead.")
            return
        create_contact(cur, contact)
    print("Contact added.")


# ---------------------------------------------------------------- 3.4 procedures
def add_phone_cmd(conn):
    name = input("Contact name: ").strip()
    phone = input("Phone: ").strip()
    ptype = input("Type (home/work/mobile): ").strip().lower()
    with conn.cursor() as cur:
        cur.execute("CALL add_phone(%s, %s, %s)", (name, phone, ptype))
    print("Phone added.")


def move_to_group_cmd(conn):
    name = input("Contact name: ").strip()
    group = input("Group name (created if missing): ").strip()
    with conn.cursor() as cur:
        cur.execute("CALL move_to_group(%s, %s)", (name, group))
    print("Contact moved.")


# ---------------------------------------------------------------- 3.2 search & filter
def filter_by_group(conn):
    with conn.cursor() as cur:
        cur.execute("SELECT name FROM groups ORDER BY id")
        groups = [r[0] for r in cur.fetchall()]
    print("Groups:", ", ".join(groups))
    group = input("Group: ").strip()
    print_contacts(fetch_contacts(conn, "WHERE lower(g.name) = lower(%s)", (group,), "c.name"))


def search_by_email(conn):
    part = input("Email part (e.g. gmail): ").strip()
    print_contacts(fetch_contacts(conn, "WHERE c.email ILIKE %s", (f"%{part}%",), "c.name"))


def search_all(conn):
    query = input("Search (name / email / birthday / group / phone): ").strip()
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM search_contacts(%s)", (query,))
        print_contacts(cur.fetchall())


def sorted_list(conn):
    print("Sort by: 1) name  2) birthday  3) date added")
    choice = input("Choice: ").strip()
    if choice not in SORT_OPTIONS:
        print("Invalid choice.")
        return
    label, order = SORT_OPTIONS[choice]
    print(f"Sorted by {label}:")
    print_contacts(fetch_contacts(conn, order=order))


def paginate(conn):
    try:
        size = int(input("Page size [5]: ").strip() or 5)
    except ValueError:
        print("Page size must be a number.")
        return
    if size <= 0:
        print("Page size must be positive.")
        return

    page = 0
    while True:
        # используем функцию из Practice 8, затем подтягиваем детали по id
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM get_contacts_paginated(%s, %s)", (size, page * size))
            ids = [r[0] for r in cur.fetchall()]
        if not ids:
            if page == 0:
                print("No contacts.")
                return
            print("(last page reached)")
            page -= 1
            continue

        print(f"\n--- Page {page + 1} ---")
        print_contacts(fetch_contacts(conn, "WHERE c.id = ANY(%s)", (ids,)))

        cmd = input("[next] / [prev] / [quit]: ").strip().lower()
        if cmd in ("n", "next"):
            page += 1
        elif cmd in ("p", "prev"):
            page = max(page - 1, 0)
        elif cmd in ("q", "quit"):
            break
        else:
            print("Unknown command.")


# ---------------------------------------------------------------- 3.3 import / export
def export_json(conn):
    path = input(f"File [{JSON_FILE}]: ").strip() or JSON_FILE
    with conn.cursor() as cur:
        cur.execute(
            "SELECT c.id, c.name, c.email, c.birthday, g.name FROM contacts c "
            "LEFT JOIN groups g ON g.id = c.group_id ORDER BY c.id"
        )
        contacts = cur.fetchall()
        cur.execute("SELECT contact_id, phone, type FROM phones ORDER BY id")
        phones = {}
        for cid, phone, ptype in cur.fetchall():
            phones.setdefault(cid, []).append({"phone": phone, "type": ptype})

    data = [
        {
            "name": name,
            "email": email,
            "birthday": bday.isoformat() if bday else None,
            "group": grp,
            "phones": phones.get(cid, []),
        }
        for cid, name, email, bday, grp in contacts
    ]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"Exported {len(data)} contacts to {path}.")


def import_json(conn):
    path = input(f"File [{JSON_FILE}]: ").strip() or JSON_FILE
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        print(f"File not found: {path}")
        return
    except json.JSONDecodeError as e:
        print(f"Invalid JSON: {e}")
        return

    added = skipped = overwritten = 0
    with transaction(conn), conn.cursor() as cur:
        for item in data:
            name = (item.get("name") or "").strip()
            if not name:
                skipped += 1
                continue
            phones = []
            for p in item.get("phones") or []:
                if isinstance(p, str):
                    p = {"phone": p}
                if (p.get("phone") or "").strip():
                    phones.append({"phone": p["phone"].strip(), "type": p.get("type")})
            contact = {
                "name": name,
                "email": (item.get("email") or "").strip() or None,
                "birthday": parse_date(item.get("birthday")),
                "group": item.get("group"),
                "phones": phones,
            }

            cid = find_contact(cur, name)
            if cid is None:
                create_contact(cur, contact)
                added += 1
                continue

            answer = ""
            while answer not in ("s", "o"):
                answer = input(f"'{name}' already exists. [s]kip or [o]verwrite? ").strip().lower()
            if answer == "o":
                overwrite_contact(cur, cid, contact)
                overwritten += 1
            else:
                skipped += 1
    print(f"Done: {added} added, {overwritten} overwritten, {skipped} skipped.")


def import_csv(conn):
    path = input(f"File [{CSV_FILE}]: ").strip() or CSV_FILE
    try:
        with open(path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
    except FileNotFoundError:
        print(f"File not found: {path}")
        return

    # несколько строк с одним именем = несколько телефонов одного контакта
    contacts = {}
    for r in rows:
        get = lambda k: (r.get(k) or "").strip()
        name = get("name") or get("first_name")
        if not name:
            continue
        c = contacts.setdefault(
            name, {"name": name, "email": None, "birthday": None, "group": None, "phones": []}
        )
        c["email"] = get("email") or c["email"]
        c["birthday"] = parse_date(get("birthday")) or c["birthday"]
        c["group"] = get("group") or c["group"]
        if get("phone"):
            c["phones"].append({"phone": get("phone"), "type": get("phone_type")})

    added = merged = 0
    with transaction(conn), conn.cursor() as cur:
        for c in contacts.values():
            cid = find_contact(cur, c["name"])
            if cid is None:
                create_contact(cur, c)
                added += 1
            else:
                merge_contact(cur, cid, c)
                merged += 1
    print(f"CSV import: {added} added, {merged} merged into existing contacts.")


# ---------------------------------------------------------------- menu
MENU = {
    "0": ("Init DB (schema + functions + procedures)", init_db),
    "1": ("Import from CSV", import_csv),
    "2": ("Add contact (console)", add_contact),
    "3": ("Add phone to contact", add_phone_cmd),
    "4": ("Move contact to group", move_to_group_cmd),
    "5": ("Filter by group", filter_by_group),
    "6": ("Search by email", search_by_email),
    "7": ("Search (all fields + phones)", search_all),
    "8": ("List sorted (name / birthday / date added)", sorted_list),
    "9": ("Paginated navigation", paginate),
    "10": ("Export to JSON", export_json),
    "11": ("Import from JSON", import_json),
}


def main():
    conn = get_connection()
    try:
        while True:
            print("\n=== PhoneBook ===")
            for key, (title, _) in MENU.items():
                print(f"{key:>2}. {title}")
            print(" q. Quit")
            choice = input("Choice: ").strip().lower()
            if choice == "q":
                break
            if choice not in MENU:
                print("Invalid choice.")
                continue
            try:
                MENU[choice][1](conn)
            except psycopg2.Error as e:
                print("Database error:", (e.pgerror or str(e)).strip())
            except Exception as e:
                print("Error:", e)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
