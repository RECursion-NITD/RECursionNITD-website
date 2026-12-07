from django.core.management.base import BaseCommand
from django.db import transaction

from getting_started.models import SubTopic
from labs.models import Lab, LabTask


ECOMMERCE_SCHEMA = """
CREATE TABLE customers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    city TEXT NOT NULL,
    tier TEXT NOT NULL
);
CREATE TABLE products (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    price INTEGER NOT NULL
);
CREATE TABLE orders (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    quantity INTEGER NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""

ECOMMERCE_SEED = """
INSERT INTO customers VALUES
(1, 'Aarav', 'Durgapur', 'Pro'),
(2, 'Diya', 'Kolkata', 'Free'),
(3, 'Kabir', 'Bengaluru', 'Pro'),
(4, 'Meera', 'Pune', 'Free'),
(5, 'Rohan', 'Delhi', 'Pro');

INSERT INTO products VALUES
(10, 'Mechanical Keyboard', 'Hardware', 3500),
(11, 'USB-C Hub', 'Hardware', 1500),
(12, 'System Design Book', 'Books', 900),
(13, 'DSA Handbook', 'Books', 700);

INSERT INTO orders VALUES
(101, 1, 10, 1, 'completed', '2026-10-01'),
(102, 1, 12, 2, 'completed', '2026-10-03'),
(103, 2, 13, 1, 'completed', '2026-10-04'),
(104, 3, 10, 2, 'completed', '2026-10-05'),
(105, 3, 11, 1, 'cancelled', '2026-10-06'),
(106, 5, 11, 3, 'completed', '2026-10-07'),
(107, 5, 12, 1, 'completed', '2026-10-08');
"""

HR_SCHEMA = """
CREATE TABLE departments (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL
);
CREATE TABLE employees (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    dept_id INTEGER NOT NULL REFERENCES departments(id),
    salary INTEGER NOT NULL,
    joined_year INTEGER NOT NULL
);
CREATE TABLE audit_logs (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    action TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""

HR_SEED = """
INSERT INTO departments VALUES (1, 'Backend'), (2, 'Frontend'), (3, 'Infra');
INSERT INTO employees VALUES
(1, 'Ananya', 1, 180000, 2022),
(2, 'Vikram', 1, 165000, 2023),
(3, 'Sonia', 1, 165000, 2024),
(4, 'Ishaan', 1, 130000, 2025),
(5, 'Neha', 2, 155000, 2022),
(6, 'Arjun', 2, 140000, 2023),
(7, 'Priya', 2, 120000, 2024),
(8, 'Dev', 3, 175000, 2021),
(9, 'Karan', 3, 150000, 2023);
INSERT INTO audit_logs VALUES
(1, 42, 'LOGIN', '2026-11-01'),
(2, 17, 'UPLOAD', '2026-11-02'),
(3, 42, 'SUBMIT', '2026-11-03'),
(4, 99, 'LOGIN', '2026-11-04'),
(5, 42, 'LOGOUT', '2026-11-05');
"""


LABS_DATA = [
    {
        'title': 'SQL Lab 1: Joins, Filtering & Aggregations',
        'slug': 'dbms-sql-joins-aggregations',
        'category': 'DBMS & SQL',
        'lab_type': 'sql',
        'difficulty': 'Beginner',
        'estimated_minutes': 20,
        'subtopic_title': 'SQL Joins, Aggregations & Window Functions',
        'order': 1,
        'summary': 'Write real SQL queries against an e-commerce relational schema: master INNER/LEFT joins, revenue aggregation, and HAVING filters.',
        'scenario_markdown': (
            "You just joined an e-commerce engineering team. Explore the `customers`, `products`, and `orders` tables in the Schema Explorer and answer 4 real analytics questions.\n\n"
            "```mermaid\n"
            "flowchart LR\n"
            "    C[\"customers (id, name, city, tier)\"] -->|\"1 : N places\"| O[\"orders (id, customer_id, product_id, qty)\"]\n"
            "    P[\"products (id, name, category, price)\"] -->|\"1 : N contains\"| O\n"
            "```"
        ),
        'initial_state_json': {
            'schema_sql': ECOMMERCE_SCHEMA,
            'seed_sql': ECOMMERCE_SEED,
            'starter_query': 'SELECT * FROM customers;',
        },
        'tasks': [
            {
                'order': 1,
                'title': 'List Pro-tier customers alphabetically',
                'instruction': 'Return `id`, `name`, and `city` of all customers whose `tier` is `\'Pro\'`, ordered alphabetically by `name`.',
                'hint': "SELECT id, name, city FROM customers WHERE tier = 'Pro' ORDER BY name ASC;",
                'starter_code': "SELECT id, name, city\nFROM customers\nWHERE tier = 'Pro'\nORDER BY name;",
                'validation_rule': {
                    'mode': 'rows_exact',
                    'reference_sql': "SELECT id, name, city FROM customers WHERE tier = 'Pro' ORDER BY name;",
                },
            },
            {
                'order': 2,
                'title': 'Total revenue per product category (completed only)',
                'instruction': (
                    "Calculate total revenue (`SUM(o.quantity * p.price)`) for each `p.category`, considering **only** orders with `status = 'completed'`. "
                    "Return columns `(category, revenue)` sorted by `revenue` descending."
                ),
                'hint': "Join `orders o` with `products p`, filter `WHERE o.status = 'completed'`, then `GROUP BY p.category`.",
                'starter_code': (
                    "SELECT p.category, SUM(o.quantity * p.price) AS revenue\n"
                    "FROM orders o\n"
                    "JOIN products p ON o.product_id = p.id\n"
                    "-- Add WHERE, GROUP BY, ORDER BY\n"
                ),
                'validation_rule': {
                    'mode': 'rows_exact',
                    'must_contain': ['JOIN', 'GROUP BY'],
                    'reference_sql': (
                        "SELECT p.category, SUM(o.quantity * p.price) AS revenue "
                        "FROM orders o JOIN products p ON o.product_id = p.id "
                        "WHERE o.status = 'completed' "
                        "GROUP BY p.category ORDER BY revenue DESC;"
                    ),
                },
            },
            {
                'order': 3,
                'title': 'Find customers who never placed any order',
                'instruction': 'Use a `LEFT JOIN` to find customers who have **zero** rows in `orders`. Return `(id, name)` ordered by `id`.',
                'hint': 'LEFT JOIN orders o ON c.id = o.customer_id WHERE o.id IS NULL',
                'starter_code': "SELECT c.id, c.name\nFROM customers c\nLEFT JOIN orders o ON c.id = o.customer_id\n",
                'validation_rule': {
                    'mode': 'rows_exact',
                    'must_contain': ['LEFT JOIN'],
                    'reference_sql': (
                        "SELECT c.id, c.name FROM customers c "
                        "LEFT JOIN orders o ON c.id = o.customer_id "
                        "WHERE o.id IS NULL ORDER BY c.id;"
                    ),
                },
            },
            {
                'order': 4,
                'title': 'High-spend customers (HAVING > 5000)',
                'instruction': (
                    "Find customers whose total completed spend (`SUM(o.quantity * p.price)`) is strictly greater than `5000`. "
                    "Return `(name, total_spend)` ordered by `total_spend` descending."
                ),
                'hint': "Filter `o.status = 'completed'` in WHERE, group by `c.id, c.name`, and filter `HAVING total_spend > 5000`.",
                'starter_code': '',
                'validation_rule': {
                    'mode': 'rows_exact',
                    'must_contain': ['HAVING'],
                    'reference_sql': (
                        "SELECT c.name, SUM(o.quantity * p.price) AS total_spend "
                        "FROM customers c "
                        "JOIN orders o ON c.id = o.customer_id "
                        "JOIN products p ON o.product_id = p.id "
                        "WHERE o.status = 'completed' "
                        "GROUP BY c.id, c.name "
                        "HAVING total_spend > 5000 "
                        "ORDER BY total_spend DESC;"
                    ),
                },
            },
        ],
    },
    {
        'title': 'SQL Lab 2: Window Functions, CTEs & Index Tuning',
        'slug': 'dbms-sql-window-indexing',
        'category': 'DBMS & SQL',
        'lab_type': 'sql',
        'difficulty': 'Intermediate',
        'estimated_minutes': 25,
        'subtopic_title': 'Indexing & B+ Trees',
        'order': 2,
        'summary': 'Practice SWE-interview SQL: DENSE_RANK() per department, running totals with OVER(), and eliminating full table scans using EXPLAIN QUERY PLAN.',
        'scenario_markdown': (
            "Explore `departments`, `employees`, and `audit_logs` in the Schema Explorer.\n"
            "You'll use **Window Functions** for analytical queries and **B+ Tree Indexes** to speed up `audit_logs` lookups."
        ),
        'initial_state_json': {
            'schema_sql': HR_SCHEMA,
            'seed_sql': HR_SEED,
            'starter_query': 'SELECT * FROM employees;',
        },
        'tasks': [
            {
                'order': 1,
                'title': 'Rank employees within each department (DENSE_RANK)',
                'instruction': (
                    "Using a CTE and `DENSE_RANK() OVER (PARTITION BY dept_id ORDER BY salary DESC)`, return the **top 2 salary tiers** per department. "
                    "Output columns: `(department, employee, salary)` ordered by `department ASC, salary DESC, employee ASC`."
                ),
                'hint': "Notice Vikram and Sonia tie at 165000 in Backend (both rank 2!). Use DENSE_RANK() inside a WITH CTE.",
                'starter_code': (
                    "WITH ranked AS (\n"
                    "    SELECT d.name AS department, e.name AS employee, e.salary,\n"
                    "           DENSE_RANK() OVER (PARTITION BY e.dept_id ORDER BY e.salary DESC) AS rnk\n"
                    "    FROM employees e\n"
                    "    JOIN departments d ON e.dept_id = d.id\n"
                    ")\n"
                    "SELECT department, employee, salary\n"
                    "FROM ranked\n"
                    "WHERE rnk <= 2\n"
                    "ORDER BY department ASC, salary DESC, employee ASC;"
                ),
                'validation_rule': {
                    'mode': 'rows_exact',
                    'must_contain': ['DENSE_RANK', 'OVER'],
                    'reference_sql': (
                        "WITH ranked AS ("
                        "  SELECT d.name AS department, e.name AS employee, e.salary, "
                        "  DENSE_RANK() OVER (PARTITION BY e.dept_id ORDER BY e.salary DESC) AS rnk "
                        "  FROM employees e JOIN departments d ON e.dept_id = d.id"
                        ") "
                        "SELECT department, employee, salary FROM ranked "
                        "WHERE rnk <= 2 ORDER BY department ASC, salary DESC, employee ASC;"
                    ),
                },
            },
            {
                'order': 2,
                'title': 'Department payroll vs company-wide average',
                'instruction': (
                    "Return `(name, salary)` for all employees who earn **strictly more than the overall average salary** across the company, ordered by `salary DESC`."
                ),
                'hint': 'Use a scalar subquery: WHERE salary > (SELECT AVG(salary) FROM employees)',
                'starter_code': '',
                'validation_rule': {
                    'mode': 'rows_exact',
                    'reference_sql': 'SELECT name, salary FROM employees WHERE salary > (SELECT AVG(salary) FROM employees) ORDER BY salary DESC;',
                },
            },
            {
                'order': 3,
                'title': 'Eliminate SCAN on audit_logs with a B+ Tree Index',
                'instruction': (
                    "Running `EXPLAIN QUERY PLAN SELECT * FROM audit_logs WHERE user_id = 42;` performs a `SCAN audit_logs`.\n\n"
                    "Create an index on `audit_logs(user_id)` and inspect the plan in one script:\n"
                    "```sql\nCREATE INDEX idx_audit_user ON audit_logs(user_id);\nEXPLAIN QUERY PLAN SELECT * FROM audit_logs WHERE user_id = 42;\n```"
                ),
                'hint': 'Create the index on `audit_logs(user_id)` before running `EXPLAIN QUERY PLAN`.',
                'starter_code': (
                    "CREATE INDEX idx_audit_user ON audit_logs(user_id);\n"
                    "EXPLAIN QUERY PLAN SELECT * FROM audit_logs WHERE user_id = 42;"
                ),
                'validation_rule': {
                    'mode': 'explain_uses_index',
                    'must_contain': ['CREATE INDEX'],
                    'target_select': 'SELECT * FROM audit_logs WHERE user_id = 42',
                },
            },
        ],
    },
    {
        'title': 'Git Without Fear: Branching, Merging & Undoing',
        'slug': 'git-branching-merging-undo',
        'category': 'Git & Dev Tools',
        'lab_type': 'terminal',
        'difficulty': 'Beginner',
        'estimated_minutes': 20,
        'subtopic_title': 'OOP Pillars & SOLID Principles',
        'order': 3,
        'summary': 'Hands-on Git workflow inside an interactive sandbox terminal: init, staging, branching, merging features, and undoing mistakes.',
        'scenario_markdown': (
            "You are shipping a hotfix inside `/home/coder/webapp`. Complete a full Git feature-branch workflow directly in the terminal!\n\n"
            "```mermaid\n"
            "gitGraph\n"
            "    commit id: \"init\"\n"
            "    branch feature/auth\n"
            "    commit id: \"add-login\"\n"
            "    checkout main\n"
            "    merge feature/auth\n"
            "```"
        ),
        'initial_state_json': {
            'cwd': '/home/coder/webapp',
            'dirs': ['/home', '/home/coder', '/home/coder/webapp'],
            'files': {
                '/home/coder/webapp/README.md': {'content': '# RECursion WebApp\n', 'mode': '644'},
                '/home/coder/webapp/app.py': {'content': 'print("hello")\n', 'mode': '644'},
            },
        },
        'tasks': [
            {
                'order': 1,
                'title': 'Initialize repo & create initial commit on main',
                'instruction': 'Inside `/home/coder/webapp`, initialize Git (`git init`), stage all files (`git add .`), and commit with `git commit -m "initial commit"`.',
                'hint': 'Run: git init && git add . && git commit -m "initial commit"',
                'starter_code': 'git init && git add . && git commit -m "initial commit"',
                'validation_rule': {
                    'git_initialized': True,
                    'git_min_commits': 1,
                    'git_clean_working_tree': True,
                },
            },
            {
                'order': 2,
                'title': 'Create and switch to branch feature/auth',
                'instruction': 'Create a new branch named `feature/auth` and switch to it (`git checkout -b feature/auth`).',
                'hint': 'git checkout -b feature/auth',
                'starter_code': 'git checkout -b feature/auth',
                'validation_rule': {
                    'git_branch_exists': 'feature/auth',
                    'git_current_branch': 'feature/auth',
                },
            },
            {
                'order': 3,
                'title': 'Add auth.py and commit on feature/auth',
                'instruction': 'Create `auth.py` (e.g. `echo "def login(): return True" > auth.py`), stage it, and commit it on `feature/auth`.',
                'hint': 'echo "def login(): return True" > auth.py && git add auth.py && git commit -m "add auth"',
                'starter_code': 'echo "def login(): return True" > auth.py && git add auth.py && git commit -m "add auth"',
                'validation_rule': {
                    'file_exists': '/home/coder/webapp/auth.py',
                    'git_current_branch': 'feature/auth',
                    'git_min_commits': 2,
                    'git_clean_working_tree': True,
                },
            },
            {
                'order': 4,
                'title': 'Switch back to main and merge feature/auth',
                'instruction': 'Switch back to `main` (`git checkout main`) and merge `feature/auth` (`git merge feature/auth`).',
                'hint': 'git checkout main && git merge feature/auth',
                'starter_code': 'git checkout main && git merge feature/auth',
                'validation_rule': {
                    'git_current_branch': 'main',
                    'git_merged_branch': 'feature/auth',
                    'file_exists': '/home/coder/webapp/auth.py',
                },
            },
            {
                'order': 5,
                'title': 'Inspect commit history with git log --oneline',
                'instruction': 'Verify your merged history by running `git log --oneline`.',
                'hint': 'git log --oneline',
                'starter_code': 'git log --oneline',
                'validation_rule': {
                    'command_history_regex': r'git\s+log',
                },
            },
        ],
    },
    {
        'title': 'Linux On Call: Logs, Permissions, Pipes & Processes',
        'slug': 'os-linux-processes-pipes',
        'category': 'Operating Systems',
        'lab_type': 'terminal',
        'difficulty': 'Beginner',
        'estimated_minutes': 25,
        'subtopic_title': 'Processes, Threads & Context Switching',
        'order': 4,
        'summary': 'Production incident drill! Triage server logs with grep/pipes, fix script execute permissions, and kill a runaway CPU process.',
        'scenario_markdown': (
            "Alert! Your EC2 server CPU is pegged at **99%**. You have SSHed into `/home/coder/server`.\n"
            "Use standard Linux commands (`ls -la`, `cat`, `grep`, `|`, `wc -l`, `chmod`, `ps aux`, `kill -9`) to triage and resolve the outage."
        ),
        'initial_state_json': {
            'cwd': '/home/coder/server',
            'dirs': ['/home', '/home/coder', '/home/coder/server', '/home/coder/server/logs'],
            'files': {
                '/home/coder/server/deploy.sh': {
                    'content': '#!/bin/bash\necho "Restarting gunicorn..."\n',
                    'mode': '644',
                },
                '/home/coder/server/logs/access.log': {
                    'content': (
                        "200 GET /api/problems/\n"
                        "500 POST /api/token/google/ IntegrityError\n"
                        "200 GET /api/getting_started/contents/\n"
                        "500 POST /api/token/google/ IntegrityError\n"
                        "404 GET /favicon.ico\n"
                        "500 GET /api/leaderboard/ TimeoutError\n"
                    ),
                    'mode': '644',
                },
            },
            'processes': [
                {'user': 'root', 'pid': 1, 'cpu': '0.1', 'mem': '0.4', 'stat': 'Ss', 'command': '/sbin/init'},
                {'user': 'ubuntu', 'pid': 412, 'cpu': '1.2', 'mem': '4.5', 'stat': 'S', 'command': 'gunicorn: master [website.wsgi]'},
                {'user': 'ubuntu', 'pid': 899, 'cpu': '98.7', 'mem': '62.0', 'stat': 'R', 'command': 'python3 runaway_worker.py --loop'},
                {'user': 'www-data', 'pid': 520, 'cpu': '0.3', 'mem': '1.1', 'stat': 'S', 'command': 'nginx: worker process'},
            ],
            'sockets': [
                {'proto': 'tcp', 'state': 'LISTEN', 'addr': '0.0.0.0', 'port': 80, 'process': 'nginx', 'pid': 520},
                {'proto': 'tcp', 'state': 'LISTEN', 'addr': '127.0.0.1', 'port': 8000, 'process': 'gunicorn', 'pid': 412},
            ],
        },
        'tasks': [
            {
                'order': 1,
                'title': 'Count 500 errors in logs/access.log using pipes',
                'instruction': 'Filter `logs/access.log` for `500` and count the matching lines (`grep 500 logs/access.log | wc -l`), saving the count or printing it to terminal.',
                'hint': 'Run: grep 500 logs/access.log | wc -l',
                'starter_code': 'grep 500 logs/access.log | wc -l',
                'validation_rule': {
                    'command_history_regex': r'grep.*500.*wc',
                    'last_output_contains': '3',
                },
            },
            {
                'order': 2,
                'title': 'Save all 500 error lines into errors.txt',
                'instruction': 'Redirect only the `500` error lines from `logs/access.log` into `/home/coder/server/errors.txt`.',
                'hint': 'grep 500 logs/access.log > errors.txt',
                'starter_code': 'grep 500 logs/access.log > errors.txt',
                'validation_rule': {
                    'file_exists': '/home/coder/server/errors.txt',
                    'file_contains': {'path': '/home/coder/server/errors.txt', 'substring': 'IntegrityError'},
                },
            },
            {
                'order': 3,
                'title': 'Make deploy.sh executable (chmod 755)',
                'instruction': '`deploy.sh` currently has mode `644`. Grant execute permissions (`chmod 755 deploy.sh` or `chmod +x deploy.sh`).',
                'hint': 'chmod 755 deploy.sh',
                'starter_code': 'chmod 755 deploy.sh',
                'validation_rule': {
                    'file_mode': {'path': '/home/coder/server/deploy.sh', 'mode': '755'},
                },
            },
            {
                'order': 4,
                'title': 'Inspect running processes & kill the runaway worker',
                'instruction': 'Run `ps aux` to find the PID consuming `98.7%` CPU, then terminate it with `kill -9 <pid>`.',
                'hint': 'ps aux, then kill -9 899',
                'starter_code': 'ps aux',
                'validation_rule': {
                    'process_killed': 899,
                },
            },
            {
                'order': 5,
                'title': 'Check remaining memory & swap headroom',
                'instruction': 'Inspect system RAM and swap usage using `free -h`.',
                'hint': 'free -h',
                'starter_code': 'free -h',
                'validation_rule': {
                    'command_history_regex': r'^free',
                    'last_output_contains': 'Swap:',
                },
            },
        ],
    },
    {
        'title': 'Networking Debug: DNS, Sockets & HTTP Headers',
        'slug': 'cn-networking-http-dns-debug',
        'category': 'Computer Networks',
        'lab_type': 'terminal',
        'difficulty': 'Intermediate',
        'estimated_minutes': 20,
        'subtopic_title': 'DNS, HTTP/1.1 vs HTTP/2 vs HTTP/3 & TLS 1.3',
        'order': 5,
        'summary': 'Diagnose real production networking issues: trace DNS CNAME chains with dig, inspect listening ports with ss, and debug HTTP headers with curl.',
        'scenario_markdown': (
            "Users report intermittent slowness and a failing API healthcheck.\n"
            "Use `dig`, `ss`, `ping`, and `curl -I` / `curl -i` inside the terminal to trace every layer from DNS (L7) down to TCP sockets (L4)."
        ),
        'initial_state_json': {
            'cwd': '/home/coder',
            'dirs': ['/home', '/home/coder'],
            'files': {},
            'dns': {
                'www.recursionnitd.in': {'CNAME': ['cname.vercel-dns.com']},
                'cname.vercel-dns.com': {'A': ['104.21.78.9']},
                'api.recursionnitd.in': {'A': ['65.0.108.30']},
                'recursionnitd.in': {
                    'NS': ['otto.ns.cloudflare.com', 'sureena.ns.cloudflare.com'],
                    'MX': ['10 mx.zoho.com', '20 mx2.zoho.com'],
                },
            },
            'sockets': [
                {'proto': 'tcp', 'state': 'LISTEN', 'addr': '0.0.0.0', 'port': 443, 'process': 'nginx', 'pid': 101},
                {'proto': 'tcp', 'state': 'LISTEN', 'addr': '127.0.0.1', 'port': 8000, 'process': 'gunicorn', 'pid': 204},
                {'proto': 'tcp', 'state': 'LISTEN', 'addr': '127.0.0.1', 'port': 6379, 'process': 'redis-server', 'pid': 309},
            ],
            'http': {
                'https://www.recursionnitd.in/': {
                    'status': '200 OK',
                    'headers': {
                        'Server': 'cloudflare',
                        'Content-Type': 'text/html; charset=utf-8',
                        'CF-Cache-Status': 'DYNAMIC',
                    },
                    'body': '<!doctype html><title>RECursion</title>',
                },
                'https://api.recursionnitd.in/api/health': {
                    'status': '200 OK',
                    'headers': {
                        'Server': 'nginx',
                        'Content-Type': 'application/json',
                        'Access-Control-Allow-Origin': 'https://www.recursionnitd.in',
                    },
                    'body': '{"status":"healthy","redis":"connected"}',
                },
            },
        },
        'tasks': [
            {
                'order': 1,
                'title': 'Trace authoritative NS records for recursionnitd.in',
                'instruction': 'Query the `NS` records of `recursionnitd.in` using `dig NS recursionnitd.in`.',
                'hint': 'dig NS recursionnitd.in',
                'starter_code': 'dig NS recursionnitd.in',
                'validation_rule': {
                    'command_history_regex': r'(dig|nslookup).*NS.*recursionnitd\.in',
                    'last_output_contains': 'otto.ns.cloudflare.com',
                },
            },
            {
                'order': 2,
                'title': 'Verify CNAME target of www.recursionnitd.in',
                'instruction': 'Run `dig www.recursionnitd.in` to confirm it resolves through `cname.vercel-dns.com`.',
                'hint': 'dig www.recursionnitd.in',
                'starter_code': 'dig www.recursionnitd.in',
                'validation_rule': {
                    'command_history_regex': r'(dig|nslookup).*www\.recursionnitd\.in',
                    'last_output_contains': 'cname.vercel-dns.com',
                },
            },
            {
                'order': 3,
                'title': 'Find which service listens on port 6379 (Redis)',
                'instruction': 'Inspect listening TCP sockets using `ss -tulnp` (or `netstat -tulnp`).',
                'hint': 'ss -tulnp',
                'starter_code': 'ss -tulnp',
                'validation_rule': {
                    'command_history_regex': r'^(ss|netstat)',
                    'last_output_contains': 'redis-server',
                },
            },
            {
                'order': 4,
                'title': 'Verify CORS & health payload on API endpoint',
                'instruction': 'Fetch headers and JSON body from `https://api.recursionnitd.in/api/health` using `curl -i`.',
                'hint': 'curl -i https://api.recursionnitd.in/api/health',
                'starter_code': 'curl -i https://api.recursionnitd.in/api/health',
                'validation_rule': {
                    'command_history_regex': r'curl.*api\.recursionnitd\.in/api/health',
                    'last_output_contains': 'Access-Control-Allow-Origin',
                },
            },
        ],
    },
]


class Command(BaseCommand):
    help = 'Seed interactive CS Core hands-on labs (SQL, Git, Linux/OS, Computer Networks).'

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write('Seeding CS Core Interactive Labs...')

        for ldata in LABS_DATA:
            subtopic = SubTopic.objects.filter(
                sub_topic=ldata['subtopic_title']
            ).select_related('topic', 'level').first()

            lab, _ = Lab.objects.update_or_create(
                slug=ldata['slug'],
                defaults={
                    'title': ldata['title'],
                    'category': ldata['category'],
                    'lab_type': ldata['lab_type'],
                    'difficulty': ldata['difficulty'],
                    'estimated_minutes': ldata['estimated_minutes'],
                    'level': subtopic.level if subtopic else None,
                    'topic': subtopic.topic if subtopic else None,
                    'subtopic': subtopic,
                    'summary': ldata['summary'],
                    'scenario_markdown': ldata['scenario_markdown'],
                    'initial_state_json': ldata['initial_state_json'],
                    'order': ldata['order'],
                    'is_published': True,
                },
            )

            lab.tasks.all().delete()
            for tdata in ldata['tasks']:
                LabTask.objects.create(
                    lab=lab,
                    order=tdata['order'],
                    title=tdata['title'],
                    instruction=tdata['instruction'],
                    hint=tdata.get('hint', ''),
                    starter_code=tdata.get('starter_code', ''),
                    validation_rule=tdata.get('validation_rule', {}),
                )

        self.stdout.write(self.style.SUCCESS(f'Successfully seeded {len(LABS_DATA)} CS Core Interactive Labs!'))
