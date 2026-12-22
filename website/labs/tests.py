from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient

from getting_started.models import Level, SubTopic


class CsCoreAndLabsIntegrationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_cs_core")
        call_command("seed_labs")

    def setUp(self):
        self.client = APIClient()
        self.session_headers = {"HTTP_X_LAB_SESSION": "test-session-1234"}

    def test_cs_core_levels_and_mermaid_diagrams_seeded(self):
        levels = Level.objects.filter(Number__in=[11, 12, 13, 14]).order_by(
            "Number"
        )
        self.assertEqual(levels.count(), 4)
        self.assertEqual(
            list(levels.values_list("Level_title", flat=True)),
            ["OS CORE", "DBMS & SQL", "NETWORKS", "OOD & SYSTEM DESIGN"],
        )
        cs_subtopics = SubTopic.objects.filter(
            level__Number__in=[11, 12, 13, 14]
        )
        self.assertGreaterEqual(cs_subtopics.count(), 15)
        mermaid_count = cs_subtopics.filter(note__Description__contains="```mermaid").distinct().count()
        self.assertEqual(mermaid_count, cs_subtopics.count())

    def test_getting_started_subtopic_serializer_exposes_linked_labs(self):
        dbms_subtopic = SubTopic.objects.filter(
            level__Number=12, labs__isnull=False
        ).first()
        self.assertIsNotNone(dbms_subtopic)
        res = self.client.get(f"/api/getting_started/{dbms_subtopic.id}/")
        self.assertEqual(res.status_code, 200)
        self.assertIn("labs", res.data)
        self.assertGreaterEqual(len(res.data["labs"]), 1)

    def test_labs_list_and_filters(self):
        res = self.client.get("/api/labs/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["count"], 10)

        sql_res = self.client.get("/api/labs/?type=sql")
        self.assertEqual(sql_res.status_code, 200)
        self.assertEqual(sql_res.data["count"], 4)

        net_res = self.client.get("/api/labs/?category=Computer%20Networks")
        self.assertEqual(net_res.status_code, 200)
        self.assertEqual(net_res.data["count"], 2)
        self.assertEqual(
            [item["slug"] for item in net_res.data["results"]],
            [
                "cn-networking-http-dns-debug",
                "cn-network-outage-multi-host-debug",
            ],
        )

    def test_sql_lab_run_safety_check_and_progress(self):
        detail = self.client.get(
            "/api/labs/dbms-sql-joins-aggregations/", **self.session_headers
        )
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.data["lab_type"], "sql")
        self.assertTrue(len(detail.data["schema_overview"]) >= 3)
        task1 = detail.data["tasks"][0]

        bad = self.client.post(
            "/api/labs/dbms-sql-joins-aggregations/run/",
            {"query": "ATTACH DATABASE 'foo.db' AS x;"},
            format="json",
            **self.session_headers,
        )
        self.assertEqual(bad.status_code, 200)
        self.assertFalse(bad.data["ok"])

        good_sql = (
            "SELECT id, name, city FROM customers WHERE tier = 'Pro' ORDER BY name;"
        )
        check = self.client.post(
            "/api/labs/dbms-sql-joins-aggregations/check/",
            {"task_id": task1["id"], "query": good_sql},
            format="json",
            **self.session_headers,
        )
        self.assertEqual(check.status_code, 200)
        self.assertTrue(check.data["passed"])
        self.assertIn(task1["id"], check.data["completed_task_ids"])

    def test_sql_window_and_index_explain_validation(self):
        detail = self.client.get(
            "/api/labs/dbms-sql-window-indexing/", **self.session_headers
        )
        self.assertEqual(detail.status_code, 200)
        tasks = detail.data["tasks"]

        t1_sql = (
            "WITH ranked AS ("
            "  SELECT d.name AS department, e.name AS employee, e.salary, "
            "  DENSE_RANK() OVER (PARTITION BY e.dept_id ORDER BY e.salary DESC) AS rnk "
            "  FROM employees e JOIN departments d ON e.dept_id = d.id"
            ") "
            "SELECT department, employee, salary FROM ranked "
            "WHERE rnk <= 2 ORDER BY department ASC, salary DESC, employee ASC;"
        )
        c1 = self.client.post(
            "/api/labs/dbms-sql-window-indexing/check/",
            {"task_id": tasks[0]["id"], "query": t1_sql},
            format="json",
            **self.session_headers,
        )
        self.assertTrue(c1.data["passed"], c1.data)

        t3_bad = self.client.post(
            "/api/labs/dbms-sql-window-indexing/check/",
            {"task_id": tasks[2]["id"], "query": "SELECT * FROM audit_logs;"},
            format="json",
            **self.session_headers,
        )
        self.assertFalse(t3_bad.data["passed"])

        t3_good = self.client.post(
            "/api/labs/dbms-sql-window-indexing/check/",
            {
                "task_id": tasks[2]["id"],
                "query": "CREATE INDEX idx_audit_user ON audit_logs(user_id);",
            },
            format="json",
            **self.session_headers,
        )
        self.assertTrue(t3_good.data["passed"], t3_good.data)

    def test_git_terminal_lab_workflow_and_reset(self):
        detail = self.client.get(
            "/api/labs/git-branching-merging-undo/", **self.session_headers
        )
        self.assertEqual(detail.status_code, 200)
        tasks = detail.data["tasks"]

        def run_cmd(cmd):
            res = self.client.post(
                "/api/labs/git-branching-merging-undo/run/",
                {"command": cmd},
                format="json",
                **self.session_headers,
            )
            self.assertEqual(res.status_code, 200)
            return res.data

        def check_task(task):
            res = self.client.post(
                "/api/labs/git-branching-merging-undo/check/",
                {"task_id": task["id"]},
                format="json",
                **self.session_headers,
            )
            self.assertEqual(res.status_code, 200)
            return res.data

        run_cmd("git init && git add . && git commit -m 'init'")
        c1 = check_task(tasks[0])
        self.assertTrue(c1["passed"], c1)

        run_cmd("git checkout -b feature/auth")
        c2 = check_task(tasks[1])
        self.assertTrue(c2["passed"], c2)

        run_cmd("touch auth.py && git add auth.py && git commit -m 'add auth'")
        c3 = check_task(tasks[2])
        self.assertTrue(c3["passed"], c3)

        run_cmd("git checkout main && git merge feature/auth")
        c4 = check_task(tasks[3])
        self.assertTrue(c4["passed"], c4)

        run_cmd("git log")
        c5 = check_task(tasks[4])
        self.assertTrue(c5["passed"], c5)

        reset_res = self.client.post(
            "/api/labs/git-branching-merging-undo/reset/",
            {"reset_progress": True},
            format="json",
            **self.session_headers,
        )
        self.assertEqual(reset_res.status_code, 200)
        self.assertTrue(reset_res.data["reset"])
        self.assertEqual(reset_res.data["completed_task_ids"], [])
        self.assertIsNone(reset_res.data["terminal_snapshot"]["git"])

    def test_os_and_networking_terminal_labs(self):
        os_detail = self.client.get(
            "/api/labs/os-linux-processes-pipes/", **self.session_headers
        )
        os_tasks = os_detail.data["tasks"]

        self.client.post(
            "/api/labs/os-linux-processes-pipes/run/",
            {"command": "grep 500 logs/access.log | wc -l"},
            format="json",
            **self.session_headers,
        )
        os_c1 = self.client.post(
            "/api/labs/os-linux-processes-pipes/check/",
            {"task_id": os_tasks[0]["id"]},
            format="json",
            **self.session_headers,
        ).data
        self.assertTrue(os_c1["passed"], os_c1)

        self.client.post(
            "/api/labs/os-linux-processes-pipes/run/",
            {"command": "chmod 755 deploy.sh && kill -9 899"},
            format="json",
            **self.session_headers,
        )
        os_c3 = self.client.post(
            "/api/labs/os-linux-processes-pipes/check/",
            {"task_id": os_tasks[2]["id"]},
            format="json",
            **self.session_headers,
        ).data
        self.assertTrue(os_c3["passed"], os_c3)

        os_c4 = self.client.post(
            "/api/labs/os-linux-processes-pipes/check/",
            {"task_id": os_tasks[3]["id"]},
            format="json",
            **self.session_headers,
        ).data
        self.assertTrue(os_c4["passed"], os_c4)

        net_detail = self.client.get(
            "/api/labs/cn-networking-http-dns-debug/", **self.session_headers
        )
        net_tasks = net_detail.data["tasks"]

        self.client.post(
            "/api/labs/cn-networking-http-dns-debug/run/",
            {"command": "dig NS recursionnitd.in"},
            format="json",
            **self.session_headers,
        )
        net_c1 = self.client.post(
            "/api/labs/cn-networking-http-dns-debug/check/",
            {"task_id": net_tasks[0]["id"]},
            format="json",
            **self.session_headers,
        ).data
        self.assertTrue(net_c1["passed"], net_c1)

        self.client.post(
            "/api/labs/cn-networking-http-dns-debug/run/",
            {"command": "curl -i https://api.recursionnitd.in/api/health"},
            format="json",
            **self.session_headers,
        )
        net_c4 = self.client.post(
            "/api/labs/cn-networking-http-dns-debug/check/",
            {"task_id": net_tasks[3]["id"]},
            format="json",
            **self.session_headers,
        ).data
        self.assertTrue(net_c4["passed"], net_c4)

    def test_cors_preflight_allows_x_lab_session_header(self):
        res = self.client.options(
            "/api/labs/",
            HTTP_ORIGIN="http://localhost:3000",
            HTTP_ACCESS_CONTROL_REQUEST_METHOD="GET",
            HTTP_ACCESS_CONTROL_REQUEST_HEADERS="content-type,x-lab-session",
        )
        self.assertEqual(res.status_code, 200)
        allow_headers = res.get("Access-Control-Allow-Headers", "").lower()
        self.assertIn("x-lab-session", allow_headers)

    def test_new_sql_labs_normalization_transactions_and_analytics(self):
        norm_detail = self.client.get(
            "/api/labs/dbms-sql-normalization-transactions/", **self.session_headers
        )
        self.assertEqual(norm_detail.status_code, 200)
        norm_tasks = norm_detail.data["tasks"]

        t1 = self.client.post(
            "/api/labs/dbms-sql-normalization-transactions/check/",
            {
                "task_id": norm_tasks[0]["id"],
                "query": (
                    "SELECT dept_name, COUNT(DISTINCT dept_building) AS building_variants "
                    "FROM raw_enrollments GROUP BY dept_name "
                    "HAVING COUNT(DISTINCT dept_building) > 1 ORDER BY dept_name;"
                ),
            },
            format="json",
            **self.session_headers,
        ).data
        self.assertTrue(t1["passed"], t1)

        t2 = self.client.post(
            "/api/labs/dbms-sql-normalization-transactions/check/",
            {
                "task_id": norm_tasks[1]["id"],
                "query": norm_tasks[1]["starter_code"],
            },
            format="json",
            **self.session_headers,
        ).data
        self.assertTrue(t2["passed"], t2)

        t3 = self.client.post(
            "/api/labs/dbms-sql-normalization-transactions/check/",
            {
                "task_id": norm_tasks[2]["id"],
                "query": norm_tasks[2]["starter_code"],
            },
            format="json",
            **self.session_headers,
        ).data
        self.assertTrue(t3["passed"], t3)

        t4 = self.client.post(
            "/api/labs/dbms-sql-normalization-transactions/check/",
            {
                "task_id": norm_tasks[3]["id"],
                "query": (
                    "SELECT e1.course_code, s1.name AS student_a, s2.name AS student_b "
                    "FROM enrollments e1 "
                    "JOIN enrollments e2 ON e1.course_code = e2.course_code AND e1.student_id < e2.student_id "
                    "JOIN students s1 ON e1.student_id = s1.id "
                    "JOIN students s2 ON e2.student_id = s2.id "
                    "ORDER BY e1.course_code, student_a, student_b;"
                ),
            },
            format="json",
            **self.session_headers,
        ).data
        self.assertTrue(t4["passed"], t4)

        ana_detail = self.client.get(
            "/api/labs/dbms-sql-analytics-optimization/", **self.session_headers
        )
        self.assertEqual(ana_detail.status_code, 200)
        ana_tasks = ana_detail.data["tasks"]

        a1 = self.client.post(
            "/api/labs/dbms-sql-analytics-optimization/check/",
            {
                "task_id": ana_tasks[0]["id"],
                "query": (
                    "SELECT id, billed_at, amount, "
                    "SUM(amount) OVER (ORDER BY billed_at ASC, id ASC) AS running_revenue "
                    "FROM invoices WHERE status = 'paid' ORDER BY billed_at ASC, id ASC;"
                ),
            },
            format="json",
            **self.session_headers,
        ).data
        self.assertTrue(a1["passed"], a1)

        a2 = self.client.post(
            "/api/labs/dbms-sql-analytics-optimization/check/",
            {
                "task_id": ana_tasks[1]["id"],
                "query": (
                    "SELECT id, billed_at, amount, "
                    "LAG(amount) OVER (ORDER BY billed_at ASC, id ASC) AS prev_amount "
                    "FROM invoices WHERE user_id = 1 AND status = 'paid' "
                    "ORDER BY billed_at ASC, id ASC;"
                ),
            },
            format="json",
            **self.session_headers,
        ).data
        self.assertTrue(a2["passed"], a2)

        a3 = self.client.post(
            "/api/labs/dbms-sql-analytics-optimization/check/",
            {
                "task_id": ana_tasks[2]["id"],
                "query": ana_tasks[2]["starter_code"],
            },
            format="json",
            **self.session_headers,
        ).data
        self.assertTrue(a3["passed"], a3)

        a4 = self.client.post(
            "/api/labs/dbms-sql-analytics-optimization/check/",
            {
                "task_id": ana_tasks[3]["id"],
                "query": ana_tasks[3]["starter_code"],
            },
            format="json",
            **self.session_headers,
        ).data
        self.assertTrue(a4["passed"], a4)

    def test_new_terminal_labs_git_recovery_linux_triage_and_network_outage(self):
        git_detail = self.client.get(
            "/api/labs/git-recovery-diff-reset-hotfix/", **self.session_headers
        )
        self.assertEqual(git_detail.status_code, 200)
        self.assertEqual(
            git_detail.data["subtopic_name"], "Git Workflows, Branching & Recovery"
        )
        git_tasks = git_detail.data["tasks"]

        for idx, cmd in enumerate([
            "git diff",
            "git restore --staged secrets.env && git status",
            "git reset --hard HEAD~1",
            "git branch -d feature/old-ui && git branch",
        ]):
            self.client.post(
                "/api/labs/git-recovery-diff-reset-hotfix/run/",
                {"command": cmd},
                format="json",
                **self.session_headers,
            )
            chk = self.client.post(
                "/api/labs/git-recovery-diff-reset-hotfix/check/",
                {"task_id": git_tasks[idx]["id"]},
                format="json",
                **self.session_headers,
            ).data
            self.assertTrue(chk["passed"], f"Git recovery task {idx + 1} failed: {chk}")

        os_detail = self.client.get(
            "/api/labs/os-linux-storage-logs-triage/", **self.session_headers
        )
        self.assertEqual(os_detail.status_code, 200)
        os_tasks = os_detail.data["tasks"]

        for idx, cmd in enumerate([
            'find . -name "*.conf"',
            "mv tmp/worker.conf config/worker.conf",
            "grep ERR logs/api.log | sort | uniq -c > error_counts.txt",
            "df -h && kill -9 742",
        ]):
            self.client.post(
                "/api/labs/os-linux-storage-logs-triage/run/",
                {"command": cmd},
                format="json",
                **self.session_headers,
            )
            chk = self.client.post(
                "/api/labs/os-linux-storage-logs-triage/check/",
                {"task_id": os_tasks[idx]["id"]},
                format="json",
                **self.session_headers,
            ).data
            self.assertTrue(chk["passed"], f"OS triage task {idx + 1} failed: {chk}")

        net_detail = self.client.get(
            "/api/labs/cn-network-outage-multi-host-debug/", **self.session_headers
        )
        self.assertEqual(net_detail.status_code, 200)
        net_tasks = net_detail.data["tasks"]

        for idx, cmd in enumerate([
            "dig TXT recursionnitd.in",
            "ping edge.ap-south.cdn.net",
            "curl -I https://pay.recursionnitd.in/v1/charge",
            "ss -tulnp && kill -9 615",
        ]):
            self.client.post(
                "/api/labs/cn-network-outage-multi-host-debug/run/",
                {"command": cmd},
                format="json",
                **self.session_headers,
            )
            chk = self.client.post(
                "/api/labs/cn-network-outage-multi-host-debug/check/",
                {"task_id": net_tasks[idx]["id"]},
                format="json",
                **self.session_headers,
            ).data
            self.assertTrue(chk["passed"], f"Network triage task {idx + 1} failed: {chk}")
