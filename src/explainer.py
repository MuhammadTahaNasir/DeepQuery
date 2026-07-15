from typing import List, Dict

def generate_query_explanations(candidate_queries: List[Dict], best_index: int) -> List[Dict]:
    """Generates detailed, explainable AI reasons for candidate queries, highlighting why the recommended query is optimal."""
    best_q = candidate_queries[best_index]
    results = []

    for idx, q in enumerate(candidate_queries):
        reasons = []
        warnings = []
        is_recommended = (idx == best_index)

        # 1. Column Selection Check (SELECT *)
        if q.get('has_select_star', 0) == 1:
            warnings.append("Uses 'SELECT *' which fetches unnecessary columns, increasing memory overhead and I/O bandwidth.")
        else:
            reasons.append("Retrieves only required columns, reducing data payload and RAM consumption.")

        # 2. WHERE Clause Function Check (Function on Indexed Column)
        if q.get('func_in_where', 0) == 1:
            warnings.append("Applies scalar functions in WHERE clause (e.g., LOWER(), SUBSTR()), preventing B-Tree index utilization.")
        else:
            reasons.append("Maintains raw column references in WHERE filters, enabling direct index lookup optimization.")

        # 3. Index Scan Ratio Check
        idx_ratio = q.get('index_scan_ratio', 0.0)
        if idx_ratio >= 0.5:
            reasons.append(f"High index scan utilization ({idx_ratio*100:.0f}%), avoiding full table scans.")
        elif idx_ratio == 0.0:
            warnings.append("Performs full sequential table scans due to missing or bypassed index conditions.")

        # 4. Joins and Complexity
        num_joins = q.get('num_joins', 0)
        if num_joins > 0 and num_joins <= best_q.get('num_joins', 0):
            reasons.append(f"Uses efficient explicit JOIN syntax ({num_joins} join operations).")

        # 5. Execution & Cost comparisons relative to others
        if is_recommended:
            reasons.append("Lowest overall estimated execution cost and fastest response time.")
            reasons.append("Optimal scalability for high-volume database workloads.")

        results.append({
            'query_index': idx,
            'is_recommended': is_recommended,
            'reasons': reasons if is_recommended else [r for r in reasons if "High index" in r or "Retrieves" in r],
            'warnings': warnings
        })

    return results
