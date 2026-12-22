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
        'subtopic_title': 'Git Workflows, Branching & Recovery',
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
    {
        'title': 'SQL Lab 3: Normalization, Constraints & Transactions',
        'slug': 'dbms-sql-normalization-transactions',
        'category': 'DBMS & SQL',
        'lab_type': 'sql',
        'difficulty': 'Intermediate',
        'estimated_minutes': 25,
        'subtopic_title': 'ER Modeling & Normalization (1NF–BCNF)',
        'order': 6,
        'summary': 'Spot update anomalies in denormalized tables, execute an atomic multi-table transaction, build normalized views, and write self-joins.',
        'scenario_markdown': (
            "Your university portal stores `raw_enrollments` alongside normalized `students`, `courses`, and `enrollments` tables.\n"
            "Identify normalization anomalies, wrap seat/fee updates inside a SQL `TRANSACTION`, expose a transcript `VIEW`, and query peer enrollments.\n\n"
            "```mermaid\n"
            "flowchart LR\n"
            "    S[\"students (id, name, email, balance)\"] -->|\"1 : N\"| E[\"enrollments (id, student_id, course_code, grade)\"]\n"
            "    C[\"courses (code, title, credits, seats_left)\"] -->|\"1 : N\"| E\n"
            "```"
        ),
        'initial_state_json': {
            'schema_sql': (
                "CREATE TABLE raw_enrollments (\n"
                "    id INTEGER PRIMARY KEY,\n"
                "    student_name TEXT NOT NULL,\n"
                "    dept_name TEXT NOT NULL,\n"
                "    dept_building TEXT NOT NULL,\n"
                "    course_code TEXT NOT NULL,\n"
                "    credits INTEGER NOT NULL\n"
                ");\n"
                "CREATE TABLE students (\n"
                "    id INTEGER PRIMARY KEY,\n"
                "    name TEXT NOT NULL,\n"
                "    email TEXT UNIQUE NOT NULL,\n"
                "    balance INTEGER NOT NULL CHECK (balance >= 0)\n"
                ");\n"
                "CREATE TABLE courses (\n"
                "    code TEXT PRIMARY KEY,\n"
                "    title TEXT NOT NULL,\n"
                "    credits INTEGER NOT NULL CHECK (credits BETWEEN 1 AND 5),\n"
                "    seats_left INTEGER NOT NULL CHECK (seats_left >= 0)\n"
                ");\n"
                "CREATE TABLE enrollments (\n"
                "    id INTEGER PRIMARY KEY,\n"
                "    student_id INTEGER NOT NULL REFERENCES students(id),\n"
                "    course_code TEXT NOT NULL REFERENCES courses(code),\n"
                "    grade INTEGER\n"
                ");\n"
            ),
            'seed_sql': (
                "INSERT INTO raw_enrollments VALUES\n"
                "(1, 'Aarav', 'CSE', 'AB-1', 'CS301', 4),\n"
                "(2, 'Diya', 'CSE', 'Academic Block 1', 'CS301', 4),\n"
                "(3, 'Kabir', 'ECE', 'AB-2', 'EC201', 3),\n"
                "(4, 'Meera', 'CSE', 'AB-1', 'CS201', 3);\n\n"
                "INSERT INTO students VALUES\n"
                "(1, 'Aarav', 'aarav@nitdgp.ac.in', 2000),\n"
                "(2, 'Diya', 'diya@nitdgp.ac.in', 1500),\n"
                "(3, 'Kabir', 'kabir@nitdgp.ac.in', 900),\n"
                "(4, 'Meera', 'meera@nitdgp.ac.in', 400);\n\n"
                "INSERT INTO courses VALUES\n"
                "('CS301', 'Database Systems', 4, 2),\n"
                "('CS201', 'Operating Systems', 3, 5),\n"
                "('EC201', 'Computer Networks', 3, 4);\n\n"
                "INSERT INTO enrollments VALUES\n"
                "(1, 1, 'CS301', 92),\n"
                "(2, 1, 'CS201', 88),\n"
                "(3, 3, 'EC201', 85),\n"
                "(4, 4, 'CS301', 90);\n"
            ),
            'starter_query': 'SELECT * FROM raw_enrollments;',
        },
        'tasks': [
            {
                'order': 1,
                'title': 'Detect update anomalies in raw_enrollments',
                'instruction': (
                    "Because `raw_enrollments` is not in 2NF/3NF, `(dept_name, dept_building)` is repeated per row.\n"
                    "Find any `dept_name` with **more than 1 distinct** `dept_building` value. Return `(dept_name, building_variants)` ordered by `dept_name`."
                ),
                'hint': 'GROUP BY dept_name HAVING COUNT(DISTINCT dept_building) > 1',
                'starter_code': (
                    "SELECT dept_name, COUNT(DISTINCT dept_building) AS building_variants\n"
                    "FROM raw_enrollments\n"
                    "-- Add GROUP BY and HAVING\n"
                ),
                'validation_rule': {
                    'mode': 'rows_exact',
                    'must_contain': ['GROUP BY', 'HAVING'],
                    'reference_sql': (
                        "SELECT dept_name, COUNT(DISTINCT dept_building) AS building_variants "
                        "FROM raw_enrollments "
                        "GROUP BY dept_name HAVING COUNT(DISTINCT dept_building) > 1 "
                        "ORDER BY dept_name;"
                    ),
                },
            },
            {
                'order': 2,
                'title': 'Enroll Diya in CS301 inside an atomic transaction',
                'instruction': (
                    "Inside `BEGIN TRANSACTION;` ... `COMMIT;`, enroll student `id = 2` (Diya) into `'CS301'` with `id = 10` and `grade = NULL`: "
                    "decrement `courses.seats_left` by `1` for `'CS301'`, deduct `500` from Diya's `students.balance`, and insert the row into `enrollments`. "
                    "Finish with a `SELECT s.name, s.balance, c.code, c.seats_left` query for Diya and `'CS301'`."
                ),
                'hint': 'Run UPDATE courses, UPDATE students, INSERT INTO enrollments inside BEGIN TRANSACTION / COMMIT, then SELECT the updated join row.',
                'starter_code': (
                    "BEGIN TRANSACTION;\n"
                    "UPDATE courses SET seats_left = seats_left - 1 WHERE code = 'CS301' AND seats_left > 0;\n"
                    "UPDATE students SET balance = balance - 500 WHERE id = 2 AND balance >= 500;\n"
                    "INSERT INTO enrollments (id, student_id, course_code, grade) VALUES (10, 2, 'CS301', NULL);\n"
                    "COMMIT;\n"
                    "SELECT s.name, s.balance, c.code, c.seats_left\n"
                    "FROM students s\n"
                    "JOIN enrollments e ON s.id = e.student_id\n"
                    "JOIN courses c ON e.course_code = c.code\n"
                    "WHERE s.id = 2 AND c.code = 'CS301';"
                ),
                'validation_rule': {
                    'mode': 'rows_exact',
                    'must_contain': ['BEGIN', 'COMMIT'],
                    'reference_sql': (
                        "BEGIN TRANSACTION;"
                        "UPDATE courses SET seats_left = seats_left - 1 WHERE code = 'CS301' AND seats_left > 0;"
                        "UPDATE students SET balance = balance - 500 WHERE id = 2 AND balance >= 500;"
                        "INSERT INTO enrollments (id, student_id, course_code, grade) VALUES (10, 2, 'CS301', NULL);"
                        "COMMIT;"
                        "SELECT s.name, s.balance, c.code, c.seats_left "
                        "FROM students s JOIN enrollments e ON s.id = e.student_id JOIN courses c ON e.course_code = c.code "
                        "WHERE s.id = 2 AND c.code = 'CS301';"
                    ),
                },
            },
            {
                'order': 3,
                'title': 'Build a normalized student_credits VIEW',
                'instruction': (
                    "Create a view named `student_credits` returning `(student_id, name, total_credits)` for **all students** "
                    "(use `LEFT JOIN` and `COALESCE(SUM(c.credits), 0)`), then select everything from `student_credits` ordered by `student_id`."
                ),
                'hint': 'CREATE VIEW student_credits AS SELECT s.id AS student_id, s.name, COALESCE(SUM(c.credits), 0) AS total_credits ...',
                'starter_code': (
                    "CREATE VIEW student_credits AS\n"
                    "SELECT s.id AS student_id, s.name, COALESCE(SUM(c.credits), 0) AS total_credits\n"
                    "FROM students s\n"
                    "LEFT JOIN enrollments e ON s.id = e.student_id\n"
                    "LEFT JOIN courses c ON e.course_code = c.code\n"
                    "GROUP BY s.id, s.name;\n\n"
                    "SELECT student_id, name, total_credits FROM student_credits ORDER BY student_id;"
                ),
                'validation_rule': {
                    'mode': 'rows_exact',
                    'must_contain': ['CREATE VIEW', 'LEFT JOIN'],
                    'reference_sql': (
                        "CREATE VIEW student_credits AS "
                        "SELECT s.id AS student_id, s.name, COALESCE(SUM(c.credits), 0) AS total_credits "
                        "FROM students s "
                        "LEFT JOIN enrollments e ON s.id = e.student_id "
                        "LEFT JOIN courses c ON e.course_code = c.code "
                        "GROUP BY s.id, s.name;"
                        "SELECT student_id, name, total_credits FROM student_credits ORDER BY student_id;"
                    ),
                },
            },
            {
                'order': 4,
                'title': 'Find classmate pairs sharing a course (Self-Join)',
                'instruction': (
                    "Use a self-join on `enrollments` (`e1.course_code = e2.course_code AND e1.student_id < e2.student_id`) "
                    "to list distinct pairs of students enrolled in the same course: `(course_code, student_a, student_b)` ordered by `course_code, student_a, student_b`."
                ),
                'hint': 'Join enrollments e1 and enrollments e2, then join students twice (s1 and s2).',
                'starter_code': '',
                'validation_rule': {
                    'mode': 'rows_exact',
                    'must_contain': ['JOIN'],
                    'reference_sql': (
                        "SELECT e1.course_code, s1.name AS student_a, s2.name AS student_b "
                        "FROM enrollments e1 "
                        "JOIN enrollments e2 ON e1.course_code = e2.course_code AND e1.student_id < e2.student_id "
                        "JOIN students s1 ON e1.student_id = s1.id "
                        "JOIN students s2 ON e2.student_id = s2.id "
                        "ORDER BY e1.course_code, student_a, student_b;"
                    ),
                },
            },
        ],
    },
    {
        'title': 'SQL Lab 4: Retention Cohorts, Running Totals & Query Optimization',
        'slug': 'dbms-sql-analytics-optimization',
        'category': 'DBMS & SQL',
        'lab_type': 'sql',
        'difficulty': 'Advanced',
        'estimated_minutes': 30,
        'subtopic_title': 'SQL Joins, Aggregations & Window Functions',
        'order': 7,
        'summary': 'Write production SaaS analytics SQL: running revenue sums, LAG() billing deltas, CASE WHEN cohorts, and composite index tuning.',
        'scenario_markdown': (
            "You are analyzing billing and telemetry tables (`saas_users`, `invoices`, `events`).\n"
            "Combine **Window Functions** (`SUM() OVER`, `LAG()`) with **Conditional Aggregation** and **Composite Indexing**.\n\n"
            "```mermaid\n"
            "flowchart LR\n"
            "    U[\"saas_users (id, name, plan, signup_date)\"] -->|\"1 : N\"| I[\"invoices (id, user_id, amount, billed_at, status)\"]\n"
            "    U -->|\"1 : N\"| E[\"events (id, user_id, event_name, created_at)\"]\n"
            "```"
        ),
        'initial_state_json': {
            'schema_sql': (
                "CREATE TABLE saas_users (\n"
                "    id INTEGER PRIMARY KEY,\n"
                "    name TEXT NOT NULL,\n"
                "    plan TEXT NOT NULL,\n"
                "    signup_date TEXT NOT NULL\n"
                ");\n"
                "CREATE TABLE invoices (\n"
                "    id INTEGER PRIMARY KEY,\n"
                "    user_id INTEGER NOT NULL REFERENCES saas_users(id),\n"
                "    amount INTEGER NOT NULL,\n"
                "    billed_at TEXT NOT NULL,\n"
                "    status TEXT NOT NULL\n"
                ");\n"
                "CREATE TABLE events (\n"
                "    id INTEGER PRIMARY KEY,\n"
                "    user_id INTEGER NOT NULL,\n"
                "    event_name TEXT NOT NULL,\n"
                "    created_at TEXT NOT NULL\n"
                ");\n"
            ),
            'seed_sql': (
                "INSERT INTO saas_users VALUES\n"
                "(1, 'Ananya', 'Team', '2026-08-01'),\n"
                "(2, 'Vikram', 'Pro', '2026-08-15'),\n"
                "(3, 'Neha', 'Pro', '2026-09-03');\n\n"
                "INSERT INTO invoices VALUES\n"
                "(11, 1, 1200, '2026-09-01', 'paid'),\n"
                "(12, 2, 500, '2026-09-05', 'paid'),\n"
                "(13, 3, 500, '2026-09-10', 'failed'),\n"
                "(14, 1, 1800, '2026-10-01', 'paid'),\n"
                "(15, 2, 500, '2026-10-05', 'failed'),\n"
                "(16, 1, 2400, '2026-11-01', 'paid');\n\n"
                "INSERT INTO events VALUES\n"
                "(1, 101, 'login', '2026-11-01T09:00:00Z'),\n"
                "(2, 101, 'run_sql', '2026-11-01T09:05:00Z'),\n"
                "(3, 102, 'login', '2026-11-01T09:10:00Z'),\n"
                "(4, 101, 'submit_task', '2026-11-01T09:15:00Z');\n"
            ),
            'starter_query': 'SELECT * FROM invoices ORDER BY billed_at, id;',
        },
        'tasks': [
            {
                'order': 1,
                'title': 'Cumulative paid revenue running total',
                'instruction': (
                    "For `status = 'paid'` invoices only, return `(id, billed_at, amount, running_revenue)` using "
                    "`SUM(amount) OVER (ORDER BY billed_at ASC, id ASC)`, sorted by `billed_at ASC, id ASC`."
                ),
                'hint': "SELECT id, billed_at, amount, SUM(amount) OVER (ORDER BY billed_at ASC, id ASC) AS running_revenue FROM invoices WHERE status = 'paid' ...",
                'starter_code': (
                    "SELECT id, billed_at, amount,\n"
                    "       SUM(amount) OVER (ORDER BY billed_at ASC, id ASC) AS running_revenue\n"
                    "FROM invoices\n"
                    "-- Filter paid status and order rows\n"
                ),
                'validation_rule': {
                    'mode': 'rows_exact',
                    'must_contain': ['SUM', 'OVER'],
                    'reference_sql': (
                        "SELECT id, billed_at, amount, "
                        "SUM(amount) OVER (ORDER BY billed_at ASC, id ASC) AS running_revenue "
                        "FROM invoices WHERE status = 'paid' "
                        "ORDER BY billed_at ASC, id ASC;"
                    ),
                },
            },
            {
                'order': 2,
                'title': 'Previous invoice comparison with LAG()',
                'instruction': (
                    "For `user_id = 1` and `status = 'paid'`, return `(id, billed_at, amount, prev_amount)` "
                    "using `LAG(amount) OVER (ORDER BY billed_at ASC, id ASC)`."
                ),
                'hint': 'LAG(amount) OVER (ORDER BY billed_at ASC, id ASC) AS prev_amount',
                'starter_code': '',
                'validation_rule': {
                    'mode': 'rows_exact',
                    'must_contain': ['LAG', 'OVER'],
                    'reference_sql': (
                        "SELECT id, billed_at, amount, "
                        "LAG(amount) OVER (ORDER BY billed_at ASC, id ASC) AS prev_amount "
                        "FROM invoices WHERE user_id = 1 AND status = 'paid' "
                        "ORDER BY billed_at ASC, id ASC;"
                    ),
                },
            },
            {
                'order': 3,
                'title': 'Monthly paid vs failed funnel (CASE WHEN)',
                'instruction': (
                    "Group `invoices` by `substr(billed_at, 1, 7) AS month` and return "
                    "`(month, paid_count, failed_count, paid_revenue)` sorted by `month ASC`."
                ),
                'hint': "Use SUM(CASE WHEN status = 'paid' THEN 1 ELSE 0 END) and similar CASE expressions.",
                'starter_code': (
                    "SELECT substr(billed_at, 1, 7) AS month,\n"
                    "       SUM(CASE WHEN status = 'paid' THEN 1 ELSE 0 END) AS paid_count,\n"
                    "       SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) AS failed_count,\n"
                    "       SUM(CASE WHEN status = 'paid' THEN amount ELSE 0 END) AS paid_revenue\n"
                    "FROM invoices\n"
                    "GROUP BY substr(billed_at, 1, 7)\n"
                    "ORDER BY month ASC;"
                ),
                'validation_rule': {
                    'mode': 'rows_exact',
                    'must_contain': ['CASE', 'GROUP BY'],
                    'reference_sql': (
                        "SELECT substr(billed_at, 1, 7) AS month, "
                        "SUM(CASE WHEN status = 'paid' THEN 1 ELSE 0 END) AS paid_count, "
                        "SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) AS failed_count, "
                        "SUM(CASE WHEN status = 'paid' THEN amount ELSE 0 END) AS paid_revenue "
                        "FROM invoices GROUP BY substr(billed_at, 1, 7) ORDER BY month ASC;"
                    ),
                },
            },
            {
                'order': 4,
                'title': 'Speed up timeline queries with a composite index',
                'instruction': (
                    "Create a composite index on `events(user_id, created_at)` and inspect `EXPLAIN QUERY PLAN` for:\n"
                    "`SELECT event_name, created_at FROM events WHERE user_id = 101 ORDER BY created_at DESC;`"
                ),
                'hint': 'CREATE INDEX idx_events_user_time ON events(user_id, created_at);',
                'starter_code': (
                    "CREATE INDEX idx_events_user_time ON events(user_id, created_at);\n"
                    "EXPLAIN QUERY PLAN SELECT event_name, created_at FROM events WHERE user_id = 101 ORDER BY created_at DESC;"
                ),
                'validation_rule': {
                    'mode': 'explain_uses_index',
                    'must_contain': ['CREATE INDEX'],
                    'target_select': 'SELECT event_name, created_at FROM events WHERE user_id = 101 ORDER BY created_at DESC',
                },
            },
        ],
    },
    {
        'title': 'Git Recovery: Diff, Unstage, Reset & Emergency Hotfix',
        'slug': 'git-recovery-diff-reset-hotfix',
        'category': 'Git & Dev Tools',
        'lab_type': 'terminal',
        'difficulty': 'Intermediate',
        'estimated_minutes': 20,
        'subtopic_title': 'Git Workflows, Branching & Recovery',
        'order': 8,
        'summary': 'Recover cleanly from real Git mistakes inside /home/coder/checkout-api: review diffs, unstage leaked secrets, reset a broken commit, and prune old branches.',
        'scenario_markdown': (
            "Emergency inside `/home/coder/checkout-api`! Someone accidentally staged `secrets.env`, left unreviewed edits in `payment.py`, and committed `DEBUG = True` onto `main`.\n\n"
            "```mermaid\n"
            "gitGraph\n"
            "    commit id: \"c1a0001 init\"\n"
            "    branch feature/old-ui\n"
            "    checkout main\n"
            "    commit id: \"c2b0002 timeout\"\n"
            "    commit id: \"c3c0003 oops-debug\"\n"
            "```"
        ),
        'initial_state_json': {
            'cwd': '/home/coder/checkout-api',
            'dirs': ['/home', '/home/coder', '/home/coder/checkout-api'],
            'files': {
                '/home/coder/checkout-api/app.py': {'content': 'from config import DEBUG\nprint("boot", DEBUG)\n', 'mode': '644'},
                '/home/coder/checkout-api/config.py': {'content': 'DEBUG = True\nTIMEOUT_MS = 3000\n', 'mode': '644'},
                '/home/coder/checkout-api/payment.py': {'content': 'TAX_RATE = 0.18\n', 'mode': '644'},
                '/home/coder/checkout-api/secrets.env': {'content': 'SECRET_KEY=prod_live_999\n', 'mode': '600'},
            },
            'git': {
                'initialized': True,
                'root': '/home/coder/checkout-api',
                'head': 'main',
                'branches': {
                    'main': 'c3c0003',
                    'feature/old-ui': 'c1a0001',
                },
                'commit_order': ['c1a0001', 'c2b0002', 'c3c0003'],
                'commits': {
                    'c1a0001': {
                        'hash': 'c1a0001',
                        'message': 'init checkout api',
                        'parent': None,
                        'branch': 'main',
                        'snapshot': {
                            'app.py': 'from config import DEBUG\nprint("boot", DEBUG)\n',
                            'config.py': 'DEBUG = False\n',
                            'payment.py': 'TAX_RATE = 0.12\n',
                        },
                    },
                    'c2b0002': {
                        'hash': 'c2b0002',
                        'message': 'add payment timeout guard',
                        'parent': 'c1a0001',
                        'branch': 'main',
                        'snapshot': {
                            'app.py': 'from config import DEBUG\nprint("boot", DEBUG)\n',
                            'config.py': 'DEBUG = False\nTIMEOUT_MS = 3000\n',
                            'payment.py': 'TAX_RATE = 0.12\n',
                        },
                    },
                    'c3c0003': {
                        'hash': 'c3c0003',
                        'message': 'oops: enable debug logging in prod',
                        'parent': 'c2b0002',
                        'branch': 'main',
                        'snapshot': {
                            'app.py': 'from config import DEBUG\nprint("boot", DEBUG)\n',
                            'config.py': 'DEBUG = True\nTIMEOUT_MS = 3000\n',
                            'payment.py': 'TAX_RATE = 0.12\n',
                        },
                    },
                },
                'staged': {
                    'secrets.env': 'SECRET_KEY=prod_live_999\n',
                },
                'workdir': {
                    'app.py': 'from config import DEBUG\nprint("boot", DEBUG)\n',
                    'config.py': 'DEBUG = True\nTIMEOUT_MS = 3000\n',
                    'payment.py': 'TAX_RATE = 0.18\n',
                    'secrets.env': 'SECRET_KEY=prod_live_999\n',
                },
                'merged_branches': [],
            },
        },
        'tasks': [
            {
                'order': 1,
                'title': 'Inspect unstaged working-tree edits with git diff',
                'instruction': 'Run `git diff` to see what changed in `payment.py` relative to `HEAD`.',
                'hint': 'git diff',
                'starter_code': 'git diff',
                'validation_rule': {
                    'command_history_regex': r'git\s+diff',
                    'last_output_contains': 'TAX_RATE',
                },
            },
            {
                'order': 2,
                'title': 'Unstage secrets.env safely with git restore --staged',
                'instruction': 'Remove `secrets.env` from the staging index without deleting it (`git restore --staged secrets.env`), then run `git status` to confirm.',
                'hint': 'git restore --staged secrets.env && git status',
                'starter_code': 'git restore --staged secrets.env && git status',
                'validation_rule': {
                    'command_history_regex': r'git\s+restore\s+--staged',
                    'last_output_contains': 'Untracked files',
                },
            },
            {
                'order': 3,
                'title': 'Roll back main to c2b0002 with git reset --hard HEAD~1',
                'instruction': 'Discard commit `c3c0003` (`DEBUG = True`) and dirty edits by running `git reset --hard HEAD~1`.',
                'hint': 'git reset --hard HEAD~1',
                'starter_code': 'git reset --hard HEAD~1',
                'validation_rule': {
                    'command_history_regex': r'git\s+reset\s+--hard\s+HEAD~1',
                    'file_contains': {'path': '/home/coder/checkout-api/config.py', 'substring': 'DEBUG = False'},
                    'git_clean_working_tree': True,
                },
            },
            {
                'order': 4,
                'title': 'Delete obsolete branch feature/old-ui',
                'instruction': 'Remove the stale `feature/old-ui` branch using `git branch -d feature/old-ui` and list remaining branches with `git branch`.',
                'hint': 'git branch -d feature/old-ui && git branch',
                'starter_code': 'git branch -d feature/old-ui && git branch',
                'validation_rule': {
                    'command_history_regex': r'git\s+branch\s+-[dD]\s+feature/old-ui',
                    'last_output_contains': '* main',
                },
            },
        ],
    },
    {
        'title': 'Linux Incident Lab 2: Storage, Service Logs & Recovery',
        'slug': 'os-linux-storage-logs-triage',
        'category': 'Operating Systems',
        'lab_type': 'terminal',
        'difficulty': 'Intermediate',
        'estimated_minutes': 25,
        'subtopic_title': 'Virtual Memory, Paging & TLB',
        'order': 9,
        'summary': 'Triage a degraded production node inside /home/coder/prod: locate misplaced configs with find, aggregate error logs with sort | uniq -c, and stop a memory leak.',
        'scenario_markdown': (
            "Your production host inside `/home/coder/prod` is throwing intermittent errors and memory pressure is climbing.\n"
            "Use `find`, `mv`, `grep ... | sort | uniq -c`, `df -h`, and `kill -9` to recover the service.\n\n"
            "```mermaid\n"
            "flowchart LR\n"
            "    Find[\"find . -name '*.conf'\"] --> Fix[\"mv tmp/worker.conf config/\"]\n"
            "    Logs[\"logs/api.log\"] --> Pipe[\"grep ERR | sort | uniq -c > error_counts.txt\"]\n"
            "    Proc[\"ps aux + df -h\"] --> Kill[\"kill -9 leaky worker\"]\n"
            "```"
        ),
        'initial_state_json': {
            'cwd': '/home/coder/prod',
            'dirs': [
                '/home',
                '/home/coder',
                '/home/coder/prod',
                '/home/coder/prod/logs',
                '/home/coder/prod/config',
                '/home/coder/prod/tmp',
            ],
            'files': {
                '/home/coder/prod/tmp/worker.conf': {
                    'content': 'MAX_WORKERS=8\nQUEUE_LIMIT=256\n',
                    'mode': '644',
                },
                '/home/coder/prod/config/app.conf': {
                    'content': 'PORT=8000\nENV=production\n',
                    'mode': '644',
                },
                '/home/coder/prod/logs/api.log': {
                    'content': (
                        "INFO startup complete\n"
                        "ERR timeout upstream=db-1\n"
                        "ERR auth token expired\n"
                        "ERR timeout upstream=db-1\n"
                        "INFO healthcheck ok\n"
                        "ERR timeout upstream=cache-2\n"
                        "ERR timeout upstream=db-1\n"
                    ),
                    'mode': '644',
                },
            },
            'processes': [
                {'user': 'root', 'pid': 1, 'cpu': '0.1', 'mem': '0.4', 'stat': 'Ss', 'command': '/sbin/init'},
                {'user': 'ubuntu', 'pid': 301, 'cpu': '2.4', 'mem': '8.2', 'stat': 'S', 'command': 'gunicorn: master [api.wsgi]'},
                {'user': 'ubuntu', 'pid': 742, 'cpu': '19.5', 'mem': '78.4', 'stat': 'R', 'command': 'python3 leak_cache.py --no-evict'},
            ],
            'sockets': [
                {'proto': 'tcp', 'state': 'LISTEN', 'addr': '127.0.0.1', 'port': 8000, 'process': 'gunicorn', 'pid': 301},
            ],
        },
        'tasks': [
            {
                'order': 1,
                'title': 'Locate all .conf files in the workspace',
                'instruction': 'Run `find . -name "*.conf"` inside `/home/coder/prod` to find where `worker.conf` was misplaced.',
                'hint': 'find . -name "*.conf"',
                'starter_code': 'find . -name "*.conf"',
                'validation_rule': {
                    'command_history_regex': r'find.*-name.*\.conf',
                    'last_output_contains': 'worker.conf',
                },
            },
            {
                'order': 2,
                'title': 'Move worker.conf into config/',
                'instruction': 'Move `/home/coder/prod/tmp/worker.conf` into `/home/coder/prod/config/worker.conf`.',
                'hint': 'mv tmp/worker.conf config/worker.conf',
                'starter_code': 'mv tmp/worker.conf config/worker.conf',
                'validation_rule': {
                    'file_exists': '/home/coder/prod/config/worker.conf',
                    'file_contains': {'path': '/home/coder/prod/config/worker.conf', 'substring': 'MAX_WORKERS=8'},
                },
            },
            {
                'order': 3,
                'title': 'Count unique ERR lines in logs/api.log',
                'instruction': 'Filter `ERR` lines from `logs/api.log`, sort them, count frequencies with `uniq -c`, and redirect to `error_counts.txt`.',
                'hint': 'grep ERR logs/api.log | sort | uniq -c > error_counts.txt',
                'starter_code': 'grep ERR logs/api.log | sort | uniq -c > error_counts.txt',
                'validation_rule': {
                    'file_exists': '/home/coder/prod/error_counts.txt',
                    'file_contains': {'path': '/home/coder/prod/error_counts.txt', 'substring': '3 ERR timeout upstream=db-1'},
                },
            },
            {
                'order': 4,
                'title': 'Check disk usage & terminate memory-leaking worker',
                'instruction': 'Inspect disk headroom with `df -h`, find the high-memory process with `ps aux`, and terminate `leak_cache.py` (`kill -9 742`).',
                'hint': 'df -h && ps aux, then kill -9 742',
                'starter_code': 'df -h && ps aux',
                'validation_rule': {
                    'command_history_regex': r'\bdf\b',
                    'process_killed': 742,
                },
            },
        ],
    },
    {
        'title': 'Network Incident Lab 2: Multi-Host DNS, Sockets & 502/404 Triage',
        'slug': 'cn-network-outage-multi-host-debug',
        'category': 'Computer Networks',
        'lab_type': 'terminal',
        'difficulty': 'Advanced',
        'estimated_minutes': 25,
        'subtopic_title': 'TCP vs UDP, 3-Way Handshake & Congestion Control',
        'order': 10,
        'summary': 'Diagnose a payments API 502 outage: verify TXT/SPF DNS records, ping edge CDN targets, inspect HTTP failure headers, and clear a port-8080 socket conflict.',
        'scenario_markdown': (
            "Customers see `502 Bad Gateway` on `https://pay.recursionnitd.in/v1/charge`!\n"
            "Trace the path step-by-step using `dig TXT`, `ping`, `curl -I`, and `ss -tulnp` to uncover the rogue process holding port `8080`.\n\n"
            "```mermaid\n"
            "sequenceDiagram\n"
            "    participant Client\n"
            "    participant Edge as pay.recursionnitd.in\n"
            "    participant Old as Stale old-proxy (:8080)\n"
            "    Client->>Edge: POST /v1/charge\n"
            "    Edge->>Old: Proxy upstream :8080\n"
            "    Old--xEdge: Broken pipe / misrouted\n"
            "    Edge-->>Client: HTTP 502 Bad Gateway\n"
            "```"
        ),
        'initial_state_json': {
            'cwd': '/home/coder',
            'dirs': ['/home', '/home/coder'],
            'files': {},
            'dns': {
                'pay.recursionnitd.in': {'CNAME': ['edge.ap-south.cdn.net']},
                'edge.ap-south.cdn.net': {'A': ['13.232.45.10']},
                'recursionnitd.in': {
                    'TXT': ['v=spf1 include:_spf.zoho.com ~all'],
                    'MX': ['10 mx.zoho.com'],
                },
            },
            'processes': [
                {'user': 'root', 'pid': 210, 'cpu': '0.8', 'mem': '1.5', 'stat': 'Ss', 'command': 'nginx: master process'},
                {'user': 'ubuntu', 'pid': 488, 'cpu': '1.4', 'mem': '3.2', 'stat': 'S', 'command': 'node checkout-api.js --port 9001'},
                {'user': 'ubuntu', 'pid': 615, 'cpu': '0.5', 'mem': '1.8', 'stat': 'S', 'command': 'old-proxy --bind 127.0.0.1:8080'},
            ],
            'sockets': [
                {'proto': 'tcp', 'state': 'LISTEN', 'addr': '0.0.0.0', 'port': 443, 'process': 'nginx', 'pid': 210},
                {'proto': 'tcp', 'state': 'LISTEN', 'addr': '127.0.0.1', 'port': 9001, 'process': 'checkout-api', 'pid': 488},
                {'proto': 'tcp', 'state': 'LISTEN', 'addr': '127.0.0.1', 'port': 8080, 'process': 'old-proxy', 'pid': 615},
            ],
            'http': {
                'https://pay.recursionnitd.in/v1/charge': {
                    'status': '502 Bad Gateway',
                    'headers': {
                        'Server': 'nginx',
                        'X-Upstream-Port': '8080',
                        'Retry-After': '30',
                    },
                    'body': '{"error":"upstream connection reset on 8080"}',
                },
                'https://pay.recursionnitd.in/v1/status': {
                    'status': '200 OK',
                    'headers': {
                        'Server': 'nginx',
                        'Cache-Control': 'max-age=60, public',
                        'X-Region': 'ap-south-1',
                    },
                    'body': '{"gateway":"up","upstream_port":9001}',
                },
            },
        },
        'tasks': [
            {
                'order': 1,
                'title': 'Inspect TXT / SPF DNS record for recursionnitd.in',
                'instruction': 'Query `TXT` records for `recursionnitd.in` using `dig TXT recursionnitd.in`.',
                'hint': 'dig TXT recursionnitd.in',
                'starter_code': 'dig TXT recursionnitd.in',
                'validation_rule': {
                    'command_history_regex': r'(dig|nslookup).*TXT.*recursionnitd\.in',
                    'last_output_contains': 'v=spf1',
                },
            },
            {
                'order': 2,
                'title': 'Verify reachability to CDN edge host with ping',
                'instruction': 'Ping `edge.ap-south.cdn.net` (`ping edge.ap-south.cdn.net`) and verify its resolved IP address.',
                'hint': 'ping edge.ap-south.cdn.net',
                'starter_code': 'ping edge.ap-south.cdn.net',
                'validation_rule': {
                    'command_history_regex': r'ping.*edge\.ap-south\.cdn\.net',
                    'last_output_contains': '13.232.45.10',
                },
            },
            {
                'order': 3,
                'title': 'Audit failing HTTP response headers on /v1/charge',
                'instruction': 'Run `curl -I https://pay.recursionnitd.in/v1/charge` to inspect the `502 Bad Gateway` and upstream port headers.',
                'hint': 'curl -I https://pay.recursionnitd.in/v1/charge',
                'starter_code': 'curl -I https://pay.recursionnitd.in/v1/charge',
                'validation_rule': {
                    'command_history_regex': r'curl\s+-[Ii].*pay\.recursionnitd\.in/v1/charge',
                    'last_output_contains': '502 Bad Gateway',
                },
            },
            {
                'order': 4,
                'title': 'Trace port 8080 owner & kill stale old-proxy process',
                'instruction': 'Run `ss -tulnp` to locate which PID holds port `8080`, then terminate it with `kill -9 615`.',
                'hint': 'ss -tulnp, then kill -9 615',
                'starter_code': 'ss -tulnp',
                'validation_rule': {
                    'command_history_regex': r'\b(ss|netstat)\b',
                    'process_killed': 615,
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
