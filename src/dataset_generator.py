import os
import sqlite3
import pandas as pd
import numpy as np
import joblib
from sklearn.preprocessing import StandardScaler
from src.benchmark_db import PAGILA_DB_PATH, TPCH_DB_PATH, setup_benchmark_databases
from src.feature_extractor import extract_full_feature_vector

DATASET_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "dataset.csv")
SCALER_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "scaler.pkl")

FEATURE_COLUMNS = [
    'query_length',
    'num_tables',
    'num_joins',
    'num_where_conditions',
    'num_aggregations',
    'num_subqueries',
    'has_select_star',
    'has_order_by',
    'has_group_by',
    'func_in_where',
    'estimated_cost',
    'estimated_rows',
    'index_scan_ratio',
    'execution_time_ms'
]

def get_real_world_pagila_tasks():
    """Returns real-world candidate query tasks for Pagila DVD Rental Database."""
    return [
        # Task 1: Find Action movies released with specific length
        (PAGILA_DB_PATH, [
            "SELECT * FROM film f JOIN film_category fc ON f.film_id = fc.film_id JOIN category c ON fc.category_id = c.category_id WHERE c.name = 'Action';",
            "SELECT f.film_id, f.title, f.length, f.rating FROM film f JOIN film_category fc ON f.film_id = fc.film_id JOIN category c ON fc.category_id = c.category_id WHERE c.name = 'Action';",
            "SELECT * FROM film f WHERE LOWER(f.title) LIKE '%action%';",
            "SELECT f.film_id, f.title FROM film f WHERE f.film_id IN (SELECT film_id FROM film_category WHERE category_id = 1);",
        ]),
        # Task 2: Customers with high total rental payments
        (PAGILA_DB_PATH, [
            "SELECT * FROM customer c JOIN payment p ON c.customer_id = p.customer_id WHERE p.amount > 5.00;",
            "SELECT c.customer_id, c.first_name, c.last_name, SUM(p.amount) as total_spent FROM customer c JOIN payment p ON c.customer_id = p.customer_id GROUP BY c.customer_id, c.first_name, c.last_name HAVING SUM(p.amount) > 100.00;",
            "SELECT c.customer_id, c.first_name, c.last_name, (SELECT SUM(p.amount) FROM payment p WHERE p.customer_id = c.customer_id) FROM customer c WHERE c.last_name LIKE 'SMITH%';",
            "SELECT * FROM customer c WHERE LOWER(c.last_name) = 'smith';",
        ]),
        # Task 3: Most active actors and their film count
        (PAGILA_DB_PATH, [
            "SELECT a.actor_id, a.first_name, a.last_name, COUNT(fa.film_id) as total_films FROM actor a JOIN film_actor fa ON a.actor_id = fa.actor_id GROUP BY a.actor_id, a.first_name, a.last_name;",
            "SELECT a.actor_id, a.first_name, a.last_name, (SELECT COUNT(*) FROM film_actor fa WHERE fa.actor_id = a.actor_id) as total_films FROM actor a;",
            "SELECT * FROM actor a JOIN film_actor fa ON a.actor_id = fa.actor_id;",
        ]),
        # Task 4: Store rental activity with customer address
        (PAGILA_DB_PATH, [
            "SELECT r.rental_id, r.rental_date, c.first_name, c.last_name, a.address FROM rental r JOIN customer c ON r.customer_id = c.customer_id JOIN address a ON c.address_id = a.address_id WHERE r.rental_date >= '2005-05-01';",
            "SELECT * FROM rental r, customer c, address a WHERE r.customer_id = c.customer_id AND c.address_id = a.address_id AND SUBSTR(r.rental_date, 1, 7) = '2005-05';",
            "SELECT r.rental_id, r.rental_date, c.first_name FROM rental r JOIN customer c ON r.customer_id = c.customer_id WHERE LOWER(c.first_name) = 'mary';",
        ])
    ]

def get_real_world_tpch_tasks():
    """Returns official TPC-H Decision Support Analytical Benchmark query tasks."""
    return [
        # TPC-H Task 1: Pricing Summary Report (Q1 style)
        (TPCH_DB_PATH, [
            "SELECT l_returnflag, l_linestatus, SUM(l_quantity) as sum_qty, SUM(l_extendedprice) as sum_base_price, AVG(l_quantity) as avg_qty FROM lineitem WHERE l_shipdate <= '1998-12-01' GROUP BY l_returnflag, l_linestatus;",
            "SELECT * FROM lineitem WHERE SUBSTR(l_shipdate, 1, 4) = '1998' GROUP BY l_returnflag, l_linestatus;",
            "SELECT l_returnflag, l_linestatus, SUM(l_quantity) FROM lineitem GROUP BY l_returnflag, l_linestatus;",
        ]),
        # TPC-H Task 2: Shipping Priority (Q3 style)
        (TPCH_DB_PATH, [
            "SELECT l.l_orderkey, SUM(l.l_extendedprice * (1 - l.l_discount)) as revenue, o.o_orderdate, o.o_shippriority FROM customer c JOIN orders o ON c.c_custkey = o.o_custkey JOIN lineitem l ON o.o_orderkey = l.l_orderkey WHERE c.c_mktsegment = 'BUILDING' AND o.o_orderdate < '1995-03-15' GROUP BY l.l_orderkey, o.o_orderdate, o.o_shippriority ORDER BY revenue DESC;",
            "SELECT * FROM customer c, orders o, lineitem l WHERE c.c_custkey = o.o_custkey AND o.o_orderkey = l.l_orderkey AND LOWER(c.c_mktsegment) = 'building';",
            "SELECT o.o_orderkey, o.o_orderdate, c.c_name FROM orders o JOIN customer c ON o.o_custkey = c.c_custkey WHERE c.c_mktsegment = 'BUILDING';",
        ]),
        # TPC-H Task 3: Local Supplier Volume (Q5 style)
        (TPCH_DB_PATH, [
            "SELECT n.n_name, SUM(l.l_extendedprice * (1 - l.l_discount)) as revenue FROM customer c JOIN orders o ON c.c_custkey = o.o_custkey JOIN lineitem l ON o.o_orderkey = l.l_orderkey JOIN supplier s ON l.l_suppkey = s.s_suppkey JOIN nation n ON c.c_nationkey = n.n_nationkey WHERE n.n_name = 'PAKISTAN' GROUP BY n.n_name;",
            "SELECT * FROM customer c JOIN orders o ON c.c_custkey = o.o_custkey JOIN nation n ON c.c_nationkey = n.n_nationkey WHERE LOWER(n.n_name) = 'pakistan';",
            "SELECT c.c_custkey, c.c_name, n.n_name FROM customer c JOIN nation n ON c.c_nationkey = n.n_nationkey WHERE n.n_name = 'PAKISTAN';",
        ]),
        # TPC-H Task 4: Forecasting Revenue Change (Q6 style)
        (TPCH_DB_PATH, [
            "SELECT SUM(l_extendedprice * l_discount) as revenue FROM lineitem WHERE l_shipdate >= '1994-01-01' AND l_shipdate < '1995-01-01' AND l_discount BETWEEN 0.05 AND 0.07 AND l_quantity < 24;",
            "SELECT * FROM lineitem WHERE SUBSTR(l_shipdate, 1, 4) = '1994' AND l_discount >= 0.05;",
            "SELECT SUM(l_extendedprice) FROM lineitem WHERE l_shipdate LIKE '1994%';",
        ])
    ]

def build_dataset(output_csv=DATASET_PATH, scaler_out=SCALER_PATH):
    """Executes benchmark tasks, profiles queries, builds normalized dataset, and fits StandardScaler."""
    setup_benchmark_databases()

    pagila_tasks = get_real_world_pagila_tasks()
    tpch_tasks = get_real_world_tpch_tasks()
    all_tasks = pagila_tasks + tpch_tasks

    records = []
    print("[DatasetGenerator] Profiling Real-World Pagila & TPC-H queries...")

    for task_idx, (db_path, query_list) in enumerate(all_tasks):
        db_name = "Pagila" if "pagila" in db_path else "TPC-H"
        print(f"  Profiling Task {task_idx + 1}/{len(all_tasks)} [{db_name}] ({len(query_list)} query variants)...")
        conn = sqlite3.connect(db_path)
        for q_idx, query in enumerate(query_list):
            feats = extract_full_feature_vector(conn, query, execute=True)
            feats['task_id'] = task_idx
            feats['query_id'] = q_idx
            feats['db_name'] = db_name
            feats['sql_query'] = query
            records.append(feats)
        conn.close()

    df = pd.DataFrame(records)

    # Compute Normalized Cost and Target Score y in [0, 1]
    t_min = df.groupby('task_id')['execution_time_ms'].transform('min')
    t_max = df.groupby('task_id')['execution_time_ms'].transform('max')
    time_norm = (df['execution_time_ms'] - t_min) / (t_max - t_min + 1e-5)

    cost_min = df.groupby('task_id')['estimated_cost'].transform('min')
    cost_max = df.groupby('task_id')['estimated_cost'].transform('max')
    cost_norm = (df['estimated_cost'] - cost_min) / (cost_max - cost_min + 1e-5)

    penalty = (df['has_select_star'] * 0.15) + (df['func_in_where'] * 0.25) + ((1.0 - df['index_scan_ratio']) * 0.15)

    combined_cost = (0.45 * time_norm) + (0.35 * cost_norm) + penalty
    combined_cost = np.clip(combined_cost, 0.0, 1.0)

    df['performance_score'] = (1.0 - combined_cost).round(4)

    df.to_csv(output_csv, index=False)
    print(f"[DatasetGenerator] Real-world benchmark dataset saved with {len(df)} samples at {output_csv}")

    # Log transformation on right-skewed features
    X_raw = df[FEATURE_COLUMNS].copy()
    skewed_cols = ['query_length', 'estimated_cost', 'estimated_rows', 'execution_time_ms']
    for col in skewed_cols:
        X_raw[col] = np.log1p(X_raw[col])

    scaler = StandardScaler()
    scaler.fit(X_raw)
    joblib.dump(scaler, scaler_out)
    print(f"[DatasetGenerator] StandardScaler saved to {scaler_out}")

    return df

if __name__ == "__main__":
    build_dataset()
