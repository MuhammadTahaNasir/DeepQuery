import re
import sqlite3
import time
import psutil
import numpy as np

def extract_static_features(sql_query: str) -> dict:
    """Extracts static AST / textual features from an SQL query string."""
    clean_sql = " ".join(sql_query.strip().split())
    upper_sql = clean_sql.upper()

    # Query length
    query_length = len(clean_sql)

    # Number of JOINs
    num_joins = len(re.findall(r'\b(JOIN|INNER JOIN|LEFT JOIN|RIGHT JOIN|CROSS JOIN)\b', upper_sql))

    # Number of Tables (basic heuristic based on FROM and JOIN keywords)
    from_matches = re.findall(r'\bFROM\s+([a-zA-Z0-9_]+)', upper_sql)
    join_matches = re.findall(r'\bJOIN\s+([a-zA-Z0-9_]+)', upper_sql)
    num_tables = len(set(from_matches + join_matches))
    if num_tables == 0:
        num_tables = 1

    # Number of WHERE conditions
    where_match = re.search(r'\bWHERE\b(.*?)(\bGROUP BY\b|\bORDER BY\b|\bLIMIT\b|$)', upper_sql)
    num_where_conditions = 0
    func_in_where = 0
    if where_match:
        where_clause = where_match.group(1)
        num_where_conditions = 1 + len(re.findall(r'\b(AND|OR)\b', where_clause))
        if re.search(r'\b(LOWER|UPPER|SUBSTR|LENGTH|ROUND|COALESCE|STRFTIME)\b\s*\(', where_clause):
            func_in_where = 1

    # Number of Aggregation functions
    num_aggregations = len(re.findall(r'\b(COUNT|SUM|AVG|MIN|MAX)\b\s*\(', upper_sql))

    # Number of Subqueries (count of SELECT beyond the primary one)
    select_count = len(re.findall(r'\bSELECT\b', upper_sql))
    num_subqueries = max(0, select_count - 1)

    # Presence flags
    has_select_star = 1 if re.search(r'\bSELECT\s+\*\b', upper_sql) else 0
    has_order_by = 1 if 'ORDER BY' in upper_sql else 0
    has_group_by = 1 if 'GROUP BY' in upper_sql else 0

    return {
        'query_length': query_length,
        'num_tables': num_tables,
        'num_joins': num_joins,
        'num_where_conditions': num_where_conditions,
        'num_aggregations': num_aggregations,
        'num_subqueries': num_subqueries,
        'has_select_star': has_select_star,
        'has_order_by': has_order_by,
        'has_group_by': has_group_by,
        'func_in_where': func_in_where,
    }

def get_explain_plan_stats(conn: sqlite3.Connection, sql_query: str) -> dict:
    """Executes EXPLAIN QUERY PLAN to estimate DBMS cost, scan weight, and index usage."""
    try:
        cursor = conn.cursor()
        cursor.execute(f"EXPLAIN QUERY PLAN {sql_query}")
        plan_rows = cursor.fetchall()
        
        estimated_cost = len(plan_rows) * 10.0
        using_index_count = 0
        scan_count = 0

        for row in plan_rows:
            detail = str(row[-1]).upper()
            if 'SCAN' in detail:
                scan_count += 1
                estimated_cost += 50.0  # Full table scan penalty
            if 'USING INDEX' in detail or 'COVERING INDEX' in detail or 'SEARCH' in detail:
                using_index_count += 1
                estimated_cost -= 15.0  # Index speedup bonus

        index_scan_ratio = (using_index_count / max(1, scan_count + using_index_count))
        estimated_rows = max(1.0, estimated_cost * 100.0)

        return {
            'estimated_cost': max(1.0, estimated_cost),
            'estimated_rows': estimated_rows,
            'index_scan_ratio': float(index_scan_ratio)
        }
    except Exception as e:
        return {
            'estimated_cost': 500.0,
            'estimated_rows': 50000.0,
            'index_scan_ratio': 0.0
        }

def measure_execution_metrics(conn: sqlite3.Connection, sql_query: str, runs: int = 3) -> dict:
    """Measures actual execution runtime (ms), RAM usage (MB), and CPU utilization."""
    runtimes = []
    cursor = conn.cursor()

    # Warm-up run to seed buffer cache
    try:
        cursor.execute(sql_query)
        cursor.fetchall()
    except Exception as e:
        return {'execution_time_ms': 9999.0, 'memory_usage_mb': 50.0, 'cpu_percent': 50.0}

    process = psutil.Process()
    mem_before = process.memory_info().rss / (1024 * 1024)
    cpu_before = psutil.cpu_percent(interval=None)

    for _ in range(runs):
        start_t = time.perf_counter()
        cursor.execute(sql_query)
        _ = cursor.fetchall()
        end_t = time.perf_counter()
        runtimes.append((end_t - start_t) * 1000.0)

    mem_after = process.memory_info().rss / (1024 * 1024)
    cpu_after = psutil.cpu_percent(interval=None)

    avg_runtime_ms = float(np.mean(runtimes))
    mem_delta_mb = max(0.1, mem_after - mem_before)
    cpu_percent = max(1.0, cpu_after)

    return {
        'execution_time_ms': avg_runtime_ms,
        'memory_usage_mb': mem_delta_mb,
        'cpu_percent': cpu_percent
    }

def extract_full_feature_vector(conn: sqlite3.Connection, sql_query: str, execute: bool = True) -> dict:
    """Combines static, EXPLAIN, and execution features into a complete dictionary."""
    static_feats = extract_static_features(sql_query)
    explain_feats = get_explain_plan_stats(conn, sql_query)
    
    if execute:
        exec_feats = measure_execution_metrics(conn, sql_query)
    else:
        exec_feats = {'execution_time_ms': 10.0, 'memory_usage_mb': 1.0, 'cpu_percent': 5.0}

    return {**static_feats, **explain_feats, **exec_feats}
