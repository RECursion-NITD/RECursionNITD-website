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
        self.assertGreaterEqual(cs_subtopics.count(), 14)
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
        self.assertEqual(res.data["count"], 5)

        sql_res = self.client.get("/api/labs/?type=sql")
        self.assertEqual(sql_res.status_code, 200)
        self.assertEqual(sql_res.data["count"], 2)

        net_res = self.client.get("/api/labs/?category=Computer%20Networks")
        self.assertEqual(net_res.status_code, 200)
        self.assertEqual(net_res.data["count"], 1)
        self.assertEqual(
            net_res.data["results"][0]["slug"], "cn-networking-http-dns-debug"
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
