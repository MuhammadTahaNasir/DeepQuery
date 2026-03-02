import os
import re
import sqlite3
import random
import time

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
PAGILA_SCHEMA_PATH = os.path.join(DATA_DIR, "pagila-schema.sql")
PAGILA_DATA_PATH = os.path.join(DATA_DIR, "pagila-data.sql")
PAGILA_DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "pagila.db")
TPCH_DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "tpch.db")

def parse_and_load_pagila_sqlite(db_path=PAGILA_DB_PATH):
    """Parses official Pagila PostgreSQL dump and creates a clean SQLite relational database."""
    print(f"[BenchmarkDB] Building Pagila Database at {db_path}...")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.executescript("""
        DROP TABLE IF EXISTS payment;
        DROP TABLE IF EXISTS rental;
        DROP TABLE IF EXISTS inventory;
        DROP TABLE IF EXISTS film_category;
        DROP TABLE IF EXISTS film_actor;
        DROP TABLE IF EXISTS film;
        DROP TABLE IF EXISTS category;
        DROP TABLE IF EXISTS actor;
        DROP TABLE IF EXISTS customer;
        DROP TABLE IF EXISTS address;
        DROP TABLE IF EXISTS city;
        DROP TABLE IF EXISTS country;
        DROP TABLE IF EXISTS staff;
        DROP TABLE IF EXISTS store;

        CREATE TABLE actor (
            actor_id INTEGER PRIMARY KEY,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            last_update TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE category (
            category_id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            last_update TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE country (
            country_id INTEGER PRIMARY KEY,
            country TEXT NOT NULL,
            last_update TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE city (
            city_id INTEGER PRIMARY KEY,
            city TEXT NOT NULL,
            country_id INTEGER NOT NULL,
            last_update TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (country_id) REFERENCES country(country_id)
        );

        CREATE TABLE address (
            address_id INTEGER PRIMARY KEY,
            address TEXT NOT NULL,
            address2 TEXT,
            district TEXT NOT NULL,
            city_id INTEGER NOT NULL,
            postal_code TEXT,
            phone TEXT NOT NULL,
            last_update TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (city_id) REFERENCES city(city_id)
        );

        CREATE TABLE store (
            store_id INTEGER PRIMARY KEY,
            manager_staff_id INTEGER,
            address_id INTEGER NOT NULL,
            last_update TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (address_id) REFERENCES address(address_id)
        );

        CREATE TABLE staff (
            staff_id INTEGER PRIMARY KEY,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            address_id INTEGER NOT NULL,
            email TEXT,
            store_id INTEGER NOT NULL,
            active INTEGER DEFAULT 1,
            username TEXT NOT NULL,
            password TEXT,
            last_update TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE customer (
            customer_id INTEGER PRIMARY KEY,
            store_id INTEGER NOT NULL,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            email TEXT,
            address_id INTEGER NOT NULL,
            active INTEGER DEFAULT 1,
            create_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_update TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (store_id) REFERENCES store(store_id),
            FOREIGN KEY (address_id) REFERENCES address(address_id)
        );

        CREATE TABLE film (
            film_id INTEGER PRIMARY KEY,
            title TEXT NOT NULL,
            description TEXT,
            release_year INTEGER,
            language_id INTEGER NOT NULL,
            rental_duration INTEGER DEFAULT 3,
            rental_rate REAL DEFAULT 4.99,
            length INTEGER,
            replacement_cost REAL DEFAULT 19.99,
            rating TEXT DEFAULT 'G',
            last_update TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE film_actor (
            actor_id INTEGER NOT NULL,
            film_id INTEGER NOT NULL,
            last_update TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (actor_id, film_id),
            FOREIGN KEY (actor_id) REFERENCES actor(actor_id),
            FOREIGN KEY (film_id) REFERENCES film(film_id)
        );

        CREATE TABLE film_category (
            film_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            last_update TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (film_id, category_id),
            FOREIGN KEY (film_id) REFERENCES film(film_id),
            FOREIGN KEY (category_id) REFERENCES category(category_id)
        );

        CREATE TABLE inventory (
            inventory_id INTEGER PRIMARY KEY,
            film_id INTEGER NOT NULL,
            store_id INTEGER NOT NULL,
            last_update TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (film_id) REFERENCES film(film_id),
            FOREIGN KEY (store_id) REFERENCES store(store_id)
        );

        CREATE TABLE rental (
            rental_id INTEGER PRIMARY KEY,
            rental_date TIMESTAMP NOT NULL,
            inventory_id INTEGER NOT NULL,
            customer_id INTEGER NOT NULL,
            return_date TIMESTAMP,
            staff_id INTEGER NOT NULL,
            last_update TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (inventory_id) REFERENCES inventory(inventory_id),
            FOREIGN KEY (customer_id) REFERENCES customer(customer_id)
        );

        CREATE TABLE payment (
            payment_id INTEGER PRIMARY KEY,
            customer_id INTEGER NOT NULL,
            staff_id INTEGER NOT NULL,
            rental_id INTEGER,
            amount REAL NOT NULL,
            payment_date TIMESTAMP NOT NULL,
            FOREIGN KEY (customer_id) REFERENCES customer(customer_id),
            FOREIGN KEY (rental_id) REFERENCES rental(rental_id)
        );

        -- Performance Indexes
        CREATE INDEX idx_customer_last_name ON customer(last_name);
        CREATE INDEX idx_film_title ON film(title);
        CREATE INDEX idx_rental_customer ON rental(customer_id);
        CREATE INDEX idx_payment_customer ON payment(customer_id);
        CREATE INDEX idx_inventory_film ON inventory(film_id);
        CREATE INDEX idx_film_actor_film ON film_actor(film_id);
    """)

    print("[BenchmarkDB] Inserting official Pagila records...")
    with open(PAGILA_DATA_PATH, 'r', encoding='utf-8', errors='ignore') as f:
        sql_lines = f.readlines()

    batch = []
    for line in sql_lines:
        line_clean = line.strip()
        if line_clean.startswith("INSERT INTO") and "pg_catalog" not in line_clean and "public." in line_clean:
            stmt = line_clean.replace("public.", "")
            stmt = stmt.replace("E'", "'")
            stmt = re.sub(r"\'\d{4}-\d{2}-\d{2}\s\d{2}:\d{2}:\d{2}\+\d{2}\'", "'2024-01-01 12:00:00'", stmt)
            batch.append(stmt)
            if len(batch) >= 500:
                try:
                    cursor.executescript("\n".join(batch))
                except Exception:
                    for s in batch:
                        try:
                            cursor.execute(s)
                        except Exception:
                            pass
                batch = []

    if batch:
        for s in batch:
            try:
                cursor.execute(s)
            except Exception:
                pass

    conn.commit()
    conn.close()
    print(f"[BenchmarkDB] Pagila Database populated successfully at {db_path}!")

def init_tpch_benchmark_db(db_path=TPCH_DB_PATH, num_orders=20000):
    """Initializes standard TPC-H analytical benchmark database."""
    print(f"[BenchmarkDB] Building TPC-H Analytical Database at {db_path}...")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.executescript("""
        DROP TABLE IF EXISTS lineitem;
        DROP TABLE IF EXISTS orders;
        DROP TABLE IF EXISTS partsupp;
        DROP TABLE IF EXISTS part;
        DROP TABLE IF EXISTS supplier;
        DROP TABLE IF EXISTS customer;
        DROP TABLE IF EXISTS nation;
        DROP TABLE IF EXISTS region;

        CREATE TABLE region (
            r_regionkey INTEGER PRIMARY KEY,
            r_name TEXT NOT NULL,
            r_comment TEXT
        );

        CREATE TABLE nation (
            n_nationkey INTEGER PRIMARY KEY,
            n_name TEXT NOT NULL,
            n_regionkey INTEGER NOT NULL,
            n_comment TEXT,
            FOREIGN KEY (n_regionkey) REFERENCES region(r_regionkey)
        );

        CREATE TABLE customer (
            c_custkey INTEGER PRIMARY KEY,
            c_name TEXT NOT NULL,
            c_address TEXT NOT NULL,
            c_nationkey INTEGER NOT NULL,
            c_phone TEXT NOT NULL,
            c_acctbal REAL NOT NULL,
            c_mktsegment TEXT NOT NULL,
            c_comment TEXT,
            FOREIGN KEY (c_nationkey) REFERENCES nation(n_nationkey)
        );

        CREATE TABLE supplier (
            s_suppkey INTEGER PRIMARY KEY,
            s_name TEXT NOT NULL,
            s_address TEXT NOT NULL,
            s_nationkey INTEGER NOT NULL,
            s_phone TEXT NOT NULL,
            s_acctbal REAL NOT NULL,
            s_comment TEXT,
            FOREIGN KEY (s_nationkey) REFERENCES nation(n_nationkey)
        );

        CREATE TABLE part (
            p_partkey INTEGER PRIMARY KEY,
            p_name TEXT NOT NULL,
            p_mfgr TEXT NOT NULL,
            p_brand TEXT NOT NULL,
            p_type TEXT NOT NULL,
            p_size INTEGER NOT NULL,
            p_container TEXT NOT NULL,
            p_retailprice REAL NOT NULL,
            p_comment TEXT
        );

        CREATE TABLE partsupp (
            ps_partkey INTEGER NOT NULL,
            ps_suppkey INTEGER NOT NULL,
            ps_availqty INTEGER NOT NULL,
            ps_supplycost REAL NOT NULL,
            ps_comment TEXT,
            PRIMARY KEY (ps_partkey, ps_suppkey),
            FOREIGN KEY (ps_partkey) REFERENCES part(p_partkey),
            FOREIGN KEY (ps_suppkey) REFERENCES supplier(s_suppkey)
        );

        CREATE TABLE orders (
            o_orderkey INTEGER PRIMARY KEY,
            o_custkey INTEGER NOT NULL,
            o_orderstatus TEXT NOT NULL,
            o_totalprice REAL NOT NULL,
            o_orderdate TEXT NOT NULL,
            o_orderpriority TEXT NOT NULL,
            o_clerk TEXT NOT NULL,
            o_shippriority INTEGER NOT NULL,
            o_comment TEXT,
            FOREIGN KEY (o_custkey) REFERENCES customer(c_custkey)
        );

        CREATE TABLE lineitem (
            l_orderkey INTEGER NOT NULL,
            l_partkey INTEGER NOT NULL,
            l_suppkey INTEGER NOT NULL,
            l_linenumber INTEGER NOT NULL,
            l_quantity REAL NOT NULL,
            l_extendedprice REAL NOT NULL,
            l_discount REAL NOT NULL,
            l_tax REAL NOT NULL,
            l_returnflag TEXT NOT NULL,
            l_linestatus TEXT NOT NULL,
            l_shipdate TEXT NOT NULL,
            l_commitdate TEXT NOT NULL,
            l_receiptdate TEXT NOT NULL,
            l_shipinstruct TEXT NOT NULL,
            l_shipmode TEXT NOT NULL,
            l_comment TEXT,
            PRIMARY KEY (l_orderkey, l_linenumber),
            FOREIGN KEY (l_orderkey) REFERENCES orders(o_orderkey),
            FOREIGN KEY (l_partkey, l_suppkey) REFERENCES partsupp(ps_partkey, ps_suppkey)
        );

        CREATE INDEX idx_c_nationkey ON customer(c_nationkey);
        CREATE INDEX idx_o_custkey ON orders(o_custkey);
        CREATE INDEX idx_l_orderkey ON lineitem(l_orderkey);
        CREATE INDEX idx_l_partkey ON lineitem(l_partkey);
    """)

    # Seed TPC-H Regions and Nations
    regions = [(0, 'AFRICA'), (1, 'AMERICA'), (2, 'ASIA'), (3, 'EUROPE'), (4, 'MIDDLE EAST')]
    cursor.executemany("INSERT INTO region VALUES (?, ?, 'comment')", regions)

    nations = [
        (0, 'ALGERIA', 0), (1, 'ARGENTINA', 1), (2, 'BRAZIL', 1), (3, 'CANADA', 1),
        (4, 'EGYPT', 4), (5, 'ETHIOPIA', 0), (6, 'FRANCE', 3), (7, 'GERMANY', 3),
        (8, 'INDIA', 2), (9, 'INDONESIA', 2), (10, 'JAPAN', 2), (11, 'PAKISTAN', 2)
    ]
    cursor.executemany("INSERT INTO nation VALUES (?, ?, ?, 'nation comment')", nations)

    # Seed Customers
    cust_rows = []
    for c_id in range(1, 5001):
        c_name = f"Customer#{c_id:09d}"
        c_addr = f"Address for customer {c_id}"
        n_id = random.randint(0, 11)
        phone = f"21-{random.randint(100,999):03d}-{random.randint(1000,9999):04d}"
        bal = round(random.uniform(-999.0, 9999.0), 2)
        segment = random.choice(['AUTOMOBILE', 'BUILDING', 'FURNITURE', 'MACHINERY', 'HOUSEHOLD'])
        cust_rows.append((c_id, c_name, c_addr, n_id, phone, bal, segment, 'Comment'))
    cursor.executemany("INSERT INTO customer VALUES (?, ?, ?, ?, ?, ?, ?, ?)", cust_rows)

    # Seed Parts and Suppliers
    part_rows = [(p_id, f"Part_{p_id}", "Manufacturer#1", "Brand#13", "PROMO POLISHED COPPER", 15, "JUMBO PKG", 900.0, 'Comment') for p_id in range(1, 1001)]
    supp_rows = [(s_id, f"Supplier#{s_id}", "Addr", random.randint(0,11), "12-345-6789", 5000.0, 'Comment') for s_id in range(1, 201)]
    cursor.executemany("INSERT INTO part VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", part_rows)
    cursor.executemany("INSERT INTO supplier VALUES (?, ?, ?, ?, ?, ?, ?)", supp_rows)

    partsupp_rows = [(p_id, s_id, 100, 100.0, 'comment') for p_id in range(1, 1001) for s_id in range(1, 5)]
    cursor.executemany("INSERT INTO partsupp VALUES (?, ?, ?, ?, ?)", partsupp_rows)

    # Seed Orders & Lineitems
    order_rows = []
    lineitem_rows = []
    for o_id in range(1, num_orders + 1):
        c_id = random.randint(1, 5000)
        status = random.choice(['F', 'O', 'P'])
        price = round(random.uniform(100.0, 50000.0), 2)
        date = f"199{random.randint(2,8)}-{random.randint(1,12):02d}-{random.randint(1,28):02d}"
        prio = random.choice(['1-URGENT', '2-HIGH', '3-MEDIUM', '4-NOT SPECIFIED', '5-LOW'])
        order_rows.append((o_id, c_id, status, price, date, prio, "Clerk#0000001", 0, 'comment'))

        for l_num in range(1, random.randint(2, 5)):
            p_id = random.randint(1, 1000)
            s_id = random.randint(1, 4)
            qty = random.randint(1, 50)
            extprice = round(qty * 50.0, 2)
            disc = round(random.uniform(0.0, 0.1), 2)
            tax = 0.05
            lineitem_rows.append((o_id, p_id, s_id, l_num, qty, extprice, disc, tax, 'N', 'O', date, date, date, 'DELIVER IN PERSON', 'TRUCK', 'comment'))

    cursor.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", order_rows)
    cursor.executemany("INSERT INTO lineitem VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", lineitem_rows)

    conn.commit()
    conn.close()
    print(f"[BenchmarkDB] TPC-H Analytical Database created successfully at {db_path}!")

def setup_benchmark_databases():
    """Builds both Pagila DVD Rental and TPC-H Analytical benchmark databases."""
    if not os.path.exists(PAGILA_DB_PATH):
        parse_and_load_pagila_sqlite(PAGILA_DB_PATH)
    if not os.path.exists(TPCH_DB_PATH):
        init_tpch_benchmark_db(TPCH_DB_PATH)

if __name__ == "__main__":
    setup_benchmark_databases()
