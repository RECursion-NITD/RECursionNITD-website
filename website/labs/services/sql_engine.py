import re
import sqlite3
import time

MAX_SQL_LENGTH = 16384
MAX_RETURN_ROWS = 200

FORBIDDEN_SQL_PATTERNS = [
    r'\bATTACH\b',
    r'\bDETACH\b',
    r'\bVACUUM\b',
    r'\bLOAD_EXTENSION\b',
]


def _split_statements(sql_text):
    """Split SQL text into non-empty statements respecting string literals."""
    statements = []
    buf = []
    in_single = False
    in_double = False
    i = 0
    n = len(sql_text)
    while i < n:
        ch = sql_text[i]
        if ch == "'" and not in_double:
            if in_single and i + 1 < n and sql_text[i + 1] == "'":
                buf.append("''")
                i += 2
                continue
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == ';' and not in_single and not in_double:
            stmt = ''.join(buf).strip()
            if stmt:
                statements.append(stmt)
            buf = []
            i += 1
            continue
        buf.append(ch)
        i += 1
    tail = ''.join(buf).strip()
    if tail:
        statements.append(tail)
    return statements


def _open_seeded_db(lab):
    conn = sqlite3.connect(':memory:')
    state = lab.initial_state_json or {}
    schema_sql = state.get('schema_sql', '')
    seed_sql = state.get('seed_sql', '')
    if schema_sql:
        conn.executescript(schema_sql)
    if seed_sql:
        conn.executescript(seed_sql)
    return conn


def get_schema_overview(lab):
    """Return tables, columns, and sample rows for the SQL Schema Explorer UI."""
    conn = _open_seeded_db(lab)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY rowid"
        )
        tables = [r[0] for r in cur.fetchall()]
        overview = []
        for tbl in tables:
            cur.execute(f'PRAGMA table_info("{tbl}")')
            cols = [
                {
                    'name': r[1],
                    'type': r[2] or 'TEXT',
                    'pk': bool(r[5]),
                }
                for r in cur.fetchall()
            ]
            cur.execute(f'SELECT COUNT(*) FROM "{tbl}"')
            total_rows = cur.fetchone()[0]
            cur.execute(f'SELECT * FROM "{tbl}" LIMIT 4')
            sample_rows = [list(row) for row in cur.fetchall()]
            overview.append({
                'table': tbl,
                'columns': cols,
                'row_count': total_rows,
                'sample_rows': sample_rows,
            })
        return overview
    finally:
        conn.close()


def _normalize_cell(val):
    if isinstance(val, float):
        return round(val, 4)
    return val


def _normalize_rows(rows):
    return [tuple(_normalize_cell(c) for c in row) for row in rows]


def execute_sql(lab, query):
    """Execute user SQL safely inside a fresh seeded in-memory SQLite DB."""
    if not query or not query.strip():
        return {
            'ok': False,
            'error': 'SQL query cannot be empty.',
            'columns': [],
            'rows': [],
            'row_count': 0,
            'truncated': False,
            'execution_ms': 0,
        }
    if len(query) > MAX_SQL_LENGTH:
        return {
            'ok': False,
            'error': 'SQL query exceeds 16 KB limit.',
            'columns': [],
            'rows': [],
            'row_count': 0,
            'truncated': False,
            'execution_ms': 0,
        }

    upper = query.upper()
    for pat in FORBIDDEN_SQL_PATTERNS:
        if re.search(pat, upper):
            return {
                'ok': False,
                'error': 'Statement contains a disallowed SQLite administrative command.',
                'columns': [],
                'rows': [],
                'row_count': 0,
                'truncated': False,
                'execution_ms': 0,
            }

    statements = _split_statements(query)
    if not statements:
        return {
            'ok': False,
            'error': 'No valid SQL statements found.',
            'columns': [],
            'rows': [],
            'row_count': 0,
            'truncated': False,
            'execution_ms': 0,
        }

    conn = _open_seeded_db(lab)
    start = time.perf_counter()
    try:
        cur = conn.cursor()
        last_columns = []
        last_rows = []
        for stmt in statements:
            if (time.perf_counter() - start) > 3.0:
                raise TimeoutError('Query execution timed out.')
            cur.execute(stmt)
            if cur.description is not None:
                last_columns = [col[0] for col in cur.description]
                last_rows = [list(r) for r in cur.fetchall()]
            else:
                last_columns = ['status']
                last_rows = [[f'OK ({cur.rowcount if cur.rowcount >= 0 else 0} rows affected)']]
        conn.commit()
        elapsed_ms = int((time.perf_counter() - start) * 1000)
        truncated = len(last_rows) > MAX_RETURN_ROWS
        return {
            'ok': True,
            'error': '',
            'columns': last_columns,
            'rows': last_rows[:MAX_RETURN_ROWS],
            'row_count': len(last_rows),
            'truncated': truncated,
            'execution_ms': elapsed_ms,
        }
    except Exception as exc:
        elapsed_ms = int((time.perf_counter() - start) * 1000)
        return {
            'ok': False,
            'error': str(exc),
            'columns': [],
            'rows': [],
            'row_count': 0,
            'truncated': False,
            'execution_ms': elapsed_ms,
        }
    finally:
        conn.close()


def validate_sql_task(lab, task, query):
    """Validate user's SQL query against the task's reference_sql & rules."""
    exec_res = execute_sql(lab, query)
    if not exec_res['ok']:
        return {
            'passed': False,
            'message': f"SQL Error: {exec_res['error']}",
            'execution_result': exec_res,
        }

    rule = task.validation_rule or {}
    mode = rule.get('mode', 'rows_exact')

    for kw in rule.get('must_contain', []):
        if kw.upper() not in query.upper():
            return {
                'passed': False,
                'message': f"Query executed, but expected you to use `{kw}` in your SQL.",
                'execution_result': exec_res,
            }

    if mode == 'explain_uses_index':
        target_select = rule.get('target_select', '')
        conn = _open_seeded_db(lab)
        try:
            cur = conn.cursor()
            for stmt in _split_statements(query):
                if not stmt.upper().startswith('EXPLAIN'):
                    cur.execute(stmt)
            explain_sql = f"EXPLAIN QUERY PLAN {target_select}" if target_select else query
            if not explain_sql.upper().strip().startswith('EXPLAIN'):
                explain_sql = f"EXPLAIN QUERY PLAN {explain_sql}"
            cur.execute(explain_sql)
            plan_rows = [' '.join(str(c) for c in r) for r in cur.fetchall()]
            plan_text = ' | '.join(plan_rows).upper()
            if 'USING INDEX' in plan_text or 'USING COVERING INDEX' in plan_text:
                return {
                    'passed': True,
                    'message': f"Index used! Query plan: {' ; '.join(plan_rows)}",
                    'execution_result': exec_res,
                }
            return {
                'passed': False,
                'message': f"Query still performs a full table scan ({' ; '.join(plan_rows)}). Create the required index first.",
                'execution_result': exec_res,
            }
        except Exception as exc:
            return {
                'passed': False,
                'message': f"Plan check error: {exc}",
                'execution_result': exec_res,
            }
        finally:
            conn.close()

    ref_sql = rule.get('reference_sql', '')
    if not ref_sql:
        return {
            'passed': True,
            'message': 'Query executed successfully.',
            'execution_result': exec_res,
        }

    ref_res = execute_sql(lab, ref_sql)
    if not ref_res['ok']:
        return {
            'passed': False,
            'message': f"Internal reference check error: {ref_res['error']}",
            'execution_result': exec_res,
        }

    user_norm = _normalize_rows(exec_res['rows'])
    ref_norm = _normalize_rows(ref_res['rows'])

    if len(exec_res['columns']) != len(ref_res['columns']):
        return {
            'passed': False,
            'message': (
                f"Expected {len(ref_res['columns'])} column(s) "
                f"({', '.join(ref_res['columns'])}), got {len(exec_res['columns'])}."
            ),
            'execution_result': exec_res,
        }

    if mode == 'rows_unordered':
        if sorted(user_norm, key=str) == sorted(ref_norm, key=str):
            return {
                'passed': True,
                'message': f"Passed! Returned {len(user_norm)} matching row(s).",
                'execution_result': exec_res,
            }
    else:
        if user_norm == ref_norm:
            return {
                'passed': True,
                'message': f"Passed! Returned {len(user_norm)} exact row(s) in order.",
                'execution_result': exec_res,
            }

    return {
        'passed': False,
        'message': (
            f"Result mismatch: got {len(user_norm)} row(s), expected {len(ref_norm)} row(s). "
            "Check your filtering, joins, or sorting order."
        ),
        'execution_result': exec_res,
    }
