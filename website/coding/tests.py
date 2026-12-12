from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient

from coding.models import Problem, Submission
from coding.services.runner import evaluate_code
from getting_started.models import Level, Topic, SubTopic


REFERENCE_PYTHON_SOLUTIONS = {
    'second-largest-element': """
import sys
data = list(map(int, sys.stdin.read().split()))
n = data[0]
a = data[1:1+n]
first = second = None
for x in a:
    if first is None or x > first:
        if first is not None and x != first:
            second = first
        first = x
    elif x != first and (second is None or x > second):
        second = x
print(-1 if second is None else second)
""",
    'fast-modular-exponentiation': """
a, b, m = map(int, input().split())
print(pow(a, b, m))
""",
    'count-primes-up-to-n': """
n = int(input())
if n < 2:
    print(0)
else:
    sieve = bytearray([1]) * (n + 1)
    sieve[0] = sieve[1] = 0
    for p in range(2, int(n ** 0.5) + 1):
        if sieve[p]:
            sieve[p*p:n+1:p] = bytearray(len(range(p*p, n+1, p)))
    print(sum(sieve))
""",
    'single-unique-number': """
import sys
data = list(map(int, sys.stdin.read().split()))
ans = 0
for x in data[1:1+data[0]]:
    ans ^= x
print(ans)
""",
    'first-and-last-position': """
import sys, bisect
data = list(map(int, sys.stdin.read().split()))
n, x = data[0], data[1]
a = data[2:2+n]
l = bisect.bisect_left(a, x)
r = bisect.bisect_right(a, x) - 1
if l <= r and l < n and a[l] == x:
    print(l, r)
else:
    print(-1, -1)
""",
    'split-array-largest-sum': """
import sys
data = list(map(int, sys.stdin.read().split()))
n, k = data[0], data[1]
a = data[2:2+n]
lo, hi = max(a), sum(a)
ans = hi
while lo <= hi:
    mid = (lo + hi) // 2
    parts, cur = 1, 0
    for v in a:
        if cur + v > mid:
            parts += 1
            cur = v
        else:
            cur += v
    if parts <= k:
        ans = mid
        hi = mid - 1
    else:
        lo = mid + 1
print(ans)
""",
    'two-sum-indices': """
import sys
data = list(map(int, sys.stdin.read().split()))
n, target = data[0], data[1]
a = data[2:2+n]
seen = {}
for i, v in enumerate(a):
    if target - v in seen:
        print(seen[target - v], i)
        break
    seen[v] = i
""",
    'valid-parentheses': """
s = input().strip()
pairs = {')': '(', ']': '[', '}': '{'}
st = []
ok = True
for c in s:
    if c in '([{':
        st.append(c)
    else:
        if not st or st[-1] != pairs[c]:
            ok = False
            break
        st.pop()
print('YES' if ok and not st else 'NO')
""",
    'longest-subarray-at-most-k': """
import sys
data = list(map(int, sys.stdin.read().split()))
n, k = data[0], data[1]
a = data[2:2+n]
l = cur = best = 0
for r, v in enumerate(a):
    cur += v
    while cur > k and l <= r:
        cur -= a[l]
        l += 1
    best = max(best, r - l + 1)
print(best)
""",
    'activity-selection': """
import sys
data = list(map(int, sys.stdin.read().split()))
n = data[0]
iv = [(data[1+2*i], data[2+2*i]) for i in range(n)]
iv.sort(key=lambda x: x[1])
cnt = 0
last_end = -10**18
for l, r in iv:
    if l >= last_end:
        cnt += 1
        last_end = r
print(cnt)
""",
    'connected-components-count': """
import sys
from collections import deque
data = list(map(int, sys.stdin.read().split()))
n, m = data[0], data[1]
adj = [[] for _ in range(n + 1)]
for i in range(m):
    u, v = data[2 + 2*i], data[3 + 2*i]
    adj[u].append(v)
    adj[v].append(u)
vis = [False] * (n + 1)
comps = 0
for i in range(1, n + 1):
    if not vis[i]:
        comps += 1
        q = deque([i])
        vis[i] = True
        while q:
            u = q.popleft()
            for w in adj[u]:
                if not vis[w]:
                    vis[w] = True
                    q.append(w)
print(comps)
""",
    'first-cycle-edge-dsu': """
import sys
data = list(map(int, sys.stdin.read().split()))
n, m = data[0], data[1]
parent = list(range(n + 1))
def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x
ans = -1
for i in range(1, m + 1):
    u, v = data[2*i], data[2*i + 1]
    ru, rv = find(u), find(v)
    if ru == rv:
        ans = i
        break
    parent[rv] = ru
print(ans)
""",
    'coin-change-minimum-coins': """
import sys
data = list(map(int, sys.stdin.read().split()))
n, amount = data[0], data[1]
coins = data[2:2+n]
INF = amount + 1
dp = [INF] * (amount + 1)
dp[0] = 0
for c in coins:
    for x in range(c, amount + 1):
        if dp[x - c] + 1 < dp[x]:
            dp[x] = dp[x - c] + 1
print(-1 if dp[amount] > amount else dp[amount])
""",
    'longest-increasing-subsequence': """
import sys, bisect
data = list(map(int, sys.stdin.read().split()))
n = data[0]
a = data[1:1+n]
tails = []
for x in a:
    idx = bisect.bisect_left(tails, x)
    if idx == len(tails):
        tails.append(x)
    else:
        tails[idx] = x
print(len(tails))
""",
}


class CodingJudgeAndLearningAPITests(TestCase):
    @classmethod
    def setUpTestData(cls):
        # Create minimal Levels 0..10 and run both seeders
        colors = ['58fd4d', '4cec00', '82dd01', 'aacc00', 'bebb00', 'd4a800',
                  'e09400', 'e98200', 'f46e01', 'fa3c01', 'fe0400']
        titles = ['APPRENTICE', 'INITIATED', 'TRAINED', 'ABLE', 'COMPETENT',
                  'EXPERIENCED', 'PROFICIENT', 'SPECIALIST', 'EXPERT', 'MASTER', 'PROFESSIONAL']
        for num, (title, color) in enumerate(zip(titles, colors)):
            Level.objects.create(Number=num, Level_title=title, Color=color)

        # Create the existing subtopics that seed_coding_problems links to
        existing_subs = [
            (0, 'Mathematics', 'Modular Arithmetic'),
            (1, 'Number Theory', 'Sieve'),
            (1, 'Bitwise', 'Operations and Properties'),
            (2, 'Searching', 'Binary Search'),
            (2, 'Hashing', 'Hash Table'),
            (3, 'STL', 'Stack'),
            (5, 'Graphs and Graph Algorithms (Basic)', 'Connected Components & SCCs'),
            (7, 'Disjoint Set Union', 'Complete Implementation'),
            (9, 'Dynamic Programming', 'LIS'),
        ]
        for lvl_num, t_title, s_title in existing_subs:
            lvl = Level.objects.get(Number=lvl_num)
            topic, _ = Topic.objects.get_or_create(Topic_title=t_title, level=lvl)
            SubTopic.objects.get_or_create(sub_topic=s_title, topic=topic, level=lvl)

        call_command('seed_learning_content')
        call_command('seed_coding_problems')

    def setUp(self):
        self.client = APIClient()
        User.objects.bulk_create([User(username='coder1')])
        self.user = User.objects.get(username='coder1')

    def test_all_14_problems_pass_reference_solutions(self):
        self.assertEqual(Problem.objects.count(), 14)
        for slug, code in REFERENCE_PYTHON_SOLUTIONS.items():
            problem = Problem.objects.get(slug=slug)
            res = evaluate_code(problem, 'python', code, mode='submit')
            self.assertEqual(
                res['status'], 'Accepted',
                f"{slug} failed: {res}",
            )
            self.assertEqual(res['passed_testcases'], res['total_testcases'])

    def test_multilanguage_cpp_java_js_execution(self):
        problem = Problem.objects.get(slug='single-unique-number')
        problem.time_limit_ms = 5000  # Allow headroom for cold VM/runtime startup on CI runners

        cpp_code = """
#include <bits/stdc++.h>
using namespace std;
int main() {
    int n; cin >> n;
    long long ans = 0, x;
    while (n--) { cin >> x; ans ^= x; }
    cout << ans << "\\n";
    return 0;
}
"""
        js_code = """
const fs = require('fs');
const d = fs.readFileSync(0, 'utf8').trim().split(/\\s+/).map(Number);
let ans = 0;
for (let i = 1; i <= d[0]; i++) ans ^= d[i];
console.log(ans);
"""
        java_code = """
import java.util.*;
public class Main {
    public static void main(String[] args) {
        Scanner sc = new Scanner(System.in);
        int n = sc.nextInt();
        int ans = 0;
        for (int i = 0; i < n; i++) ans ^= sc.nextInt();
        System.out.println(ans);
    }
}
"""
        for lang, code in [('cpp', cpp_code), ('javascript', js_code), ('java', java_code)]:
            res = evaluate_code(problem, lang, code, mode='submit')
            self.assertEqual(res['status'], 'Accepted', f'{lang} failed: {res}')

    def test_hidden_testcases_are_never_leaked(self):
        resp = self.client.get('/api/coding/problems/two-sum-indices/')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(len(data['sample_testcases']), 2)
        self.assertEqual(data['hidden_testcase_count'], 4)
        self.assertNotIn('testcases', data)

        # Submit wrong answer and verify hidden inputs/outputs stay hidden
        sub_resp = self.client.post(
            '/api/coding/problems/two-sum-indices/submit/',
            {'language': 'python', 'code': 'print("0 0")'},
            format='json',
        )
        self.assertEqual(sub_resp.status_code, 200)
        sub_data = sub_resp.json()
        self.assertEqual(sub_data['status'], 'Wrong Answer')
        hidden_entries = [r for r in sub_data['results'] if not r['is_sample']]
        self.assertEqual(len(hidden_entries), 4)
        for h in hidden_entries:
            self.assertNotIn('input', h)
            self.assertNotIn('expected_output', h)
            self.assertNotIn('actual_output', h)

    def test_compile_error_tle_and_authenticated_submission(self):
        # Compile Error
        ce = self.client.post(
            '/api/coding/problems/two-sum-indices/run/',
            {'language': 'cpp', 'code': 'int main() { broken syntax }'},
            format='json',
        )
        self.assertEqual(ce.status_code, 200)
        self.assertEqual(ce.json()['status'], 'Compilation Error')
        self.assertTrue(len(ce.json()['compile_error']) > 0)

        # Authenticated Submit saves Submission and updates is_solved
        self.client.force_authenticate(user=self.user)
        ok = self.client.post(
            '/api/coding/problems/fast-modular-exponentiation/submit/',
            {'language': 'python', 'code': REFERENCE_PYTHON_SOLUTIONS['fast-modular-exponentiation']},
            format='json',
        )
        self.assertEqual(ok.status_code, 200)
        self.assertTrue(ok.json()['saved'])
        self.assertEqual(Submission.objects.filter(user=self.user, status='Accepted').count(), 1)

        list_resp = self.client.get('/api/coding/problems/')
        self.assertEqual(list_resp.status_code, 200)
        self.assertEqual(list_resp.json()['stats']['solved'], 1)

    def test_getting_started_contents_and_linked_problems(self):
        resp = self.client.get('/api/getting_started/contents/')
        self.assertEqual(resp.status_code, 200)
        levels = resp.json()['results']
        self.assertEqual(len(levels), 11)
        self.assertEqual([l['Number'] for l in levels], list(range(11)))

        sieve_sub = SubTopic.objects.get(sub_topic='Sieve')
        detail_resp = self.client.get(f'/api/getting_started/{sieve_sub.id}/')
        self.assertEqual(detail_resp.status_code, 200)
        self.assertEqual(len(detail_resp.json()['problems']), 1)
        self.assertEqual(detail_resp.json()['problems'][0]['slug'], 'count-primes-up-to-n')


class AdminCodingUploadTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.level = Level.objects.create(Number=1, Color='#58CDFF', Level_title='Number Theory')
        self.topic = Topic.objects.create(Topic_title='Primes', level=self.level)
        self.subtopic = SubTopic.objects.create(sub_topic='Primality Check', topic=self.topic, level=self.level)

        self.regular_user = User.objects.create_user(username='student1', email='s1@test.com', password='pw')
        self.moderator_user = User.objects.create_user(username='mod1', email='m1@test.com', password='pw')
        self.moderator_user.profile.role = '2'
        self.moderator_user.profile.save()

        self.admin_user = User.objects.create_user(username='admin1', email='a1@test.com', password='pw')
        self.admin_user.profile.role = '1'
        self.admin_user.profile.save()

    def test_admin_problem_endpoints_require_admin_role(self):
        payload = {
            'title': 'Sum Two Numbers',
            'difficulty': 'Easy',
            'level_id': self.level.Number,
            'topic_id': self.topic.id,
            'subtopic_id': self.subtopic.id,
            'description': 'Print `A + B`.',
            'sample_testcases': [{'input_data': '2 3', 'expected_output': '5', 'explanation': '2+3=5'}],
            'hidden_testcases': [{'input_data': '-10 15', 'expected_output': '5'}],
        }

        # Anonymous -> 401
        self.assertEqual(self.client.get('/api/coding/admin/problems/').status_code, 401)
        self.assertEqual(self.client.post('/api/coding/admin/problems/', payload, format='json').status_code, 401)

        # Regular user (role='3') -> 403
        self.client.force_authenticate(user=self.regular_user)
        self.assertEqual(self.client.get('/api/coding/admin/problems/').status_code, 403)
        self.assertEqual(self.client.post('/api/coding/admin/problems/', payload, format='json').status_code, 403)

        # Moderator (role='2') -> 403
        self.client.force_authenticate(user=self.moderator_user)
        self.assertEqual(self.client.post('/api/coding/admin/problems/', payload, format='json').status_code, 403)

        # Admin (role='1') -> 201 Created
        self.client.force_authenticate(user=self.admin_user)
        create_resp = self.client.post('/api/coding/admin/problems/', payload, format='json')
        self.assertEqual(create_resp.status_code, 201, create_resp.json())
        created = create_resp.json()
        self.assertEqual(created['slug'], 'sum-two-numbers')
        self.assertEqual(created['topic_title'], 'Primes')
        self.assertEqual(len(created['sample_testcases']), 1)
        self.assertEqual(len(created['hidden_testcases']), 1)

        # Public API immediately shows it under that category without leaking hidden testcases
        self.client.force_authenticate(user=None)
        pub_list = self.client.get(f'/api/coding/problems/?topic={self.topic.id}')
        self.assertEqual(pub_list.status_code, 200)
        self.assertEqual(pub_list.json()['count'], 1)
        self.assertEqual(pub_list.json()['results'][0]['slug'], 'sum-two-numbers')

        pub_detail = self.client.get('/api/coding/problems/sum-two-numbers/')
        self.assertEqual(pub_detail.status_code, 200)
        self.assertNotIn('hidden_testcases', pub_detail.json())
        self.assertEqual(pub_detail.json()['hidden_testcase_count'], 1)

        # Also linked inside Getting Started subtopic
        gs_detail = self.client.get(f'/api/getting_started/{self.subtopic.id}/')
        self.assertEqual(gs_detail.status_code, 200)
        self.assertEqual(gs_detail.json()['problems'][0]['slug'], 'sum-two-numbers')

        # Judge evaluates hidden testcase on submit
        sub = self.client.post(
            '/api/coding/problems/sum-two-numbers/submit/',
            {'language': 'python', 'code': 'a, b = map(int, input().split())\nprint(a + b)'},
            format='json',
        )
        self.assertEqual(sub.status_code, 200)
        self.assertEqual(sub.json()['status'], 'Accepted')
        self.assertEqual(sub.json()['passed_testcases'], 2)

    def test_admin_can_create_new_category_and_edit_or_delete_problem(self):
        self.client.force_authenticate(user=self.admin_user)
        resp = self.client.post(
            '/api/coding/admin/problems/',
            {
                'title': 'Grid Paths',
                'difficulty': 'Medium',
                'level_id': self.level.Number,
                'new_topic_title': 'Dynamic Programming',
                'new_subtopic_title': '2D DP',
                'description': 'Count grid paths.',
                'sample_testcases': [{'input_data': '2 2', 'expected_output': '2'}],
                'hidden_testcases': [{'input_data': '3 3', 'expected_output': '6'}],
            },
            format='json',
        )
        self.assertEqual(resp.status_code, 201, resp.json())
        data = resp.json()
        self.assertEqual(data['topic_title'], 'Dynamic Programming')
        self.assertEqual(data['subtopic_name'], '2D DP')

        # Partial edit
        patch_resp = self.client.patch(
            '/api/coding/admin/problems/grid-paths/',
            {'difficulty': 'Hard', 'time_limit_ms': 3000},
            format='json',
        )
        self.assertEqual(patch_resp.status_code, 200)
        self.assertEqual(patch_resp.json()['difficulty'], 'Hard')
        self.assertEqual(patch_resp.json()['time_limit_ms'], 3000)
        self.assertEqual(patch_resp.json()['topic_title'], 'Dynamic Programming')

        # Delete
        del_resp = self.client.delete('/api/coding/admin/problems/grid-paths/')
        self.assertEqual(del_resp.status_code, 204)
        self.assertFalse(Problem.objects.filter(slug='grid-paths').exists())

    def test_admin_generate_testcases_with_script_and_batch_inputs(self):
        gen_payload = {
            'generator_code': (
                "def generate(idx):\n"
                "    print(f'{idx} {idx + 1}')\n"
                "    print(' '.join(str(k) for k in range(1, idx + 1)))\n"
            ),
            'count': 3,
            'solution_language': 'python',
            'solution_code': (
                "import sys\n"
                "nums = list(map(int, sys.stdin.read().split()))\n"
                "print(nums[0] + nums[1], sum(nums[2:]))\n"
            ),
        }

        # Anonymous -> 401, student -> 403
        self.assertEqual(
            self.client.post('/api/coding/admin/generate-testcases/', gen_payload, format='json').status_code,
            401,
        )
        self.client.force_authenticate(user=self.regular_user)
        self.assertEqual(
            self.client.post('/api/coding/admin/generate-testcases/', gen_payload, format='json').status_code,
            403,
        )

        # Admin -> 200 Generated (def generate(idx) mode)
        self.client.force_authenticate(user=self.admin_user)
        resp = self.client.post('/api/coding/admin/generate-testcases/', gen_payload, format='json')
        self.assertEqual(resp.status_code, 200, resp.json())
        data = resp.json()
        self.assertEqual(data['status'], 'Generated')
        self.assertTrue(data['all_ok'])
        self.assertEqual(data['generated_count'], 3)
        self.assertEqual(data['results'][0]['input_data'].strip(), '1 2\n1')
        self.assertEqual(data['results'][0]['expected_output'].strip(), '3 1')
        self.assertEqual(data['results'][2]['input_data'].strip(), '3 4\n1 2 3')
        self.assertEqual(data['results'][2]['expected_output'].strip(), '7 6')

        # Top-level script style using sys.argv[1]
        script_resp = self.client.post(
            '/api/coding/admin/generate-testcases/',
            {
                'generator_code': "import sys\nprint(int(sys.argv[1]) * 10)",
                'count': 2,
                'solution_language': 'python',
                'solution_code': "print(int(input()) * 2)",
            },
            format='json',
        )
        self.assertEqual(script_resp.status_code, 200)
        self.assertEqual(script_resp.json()['results'][1]['expected_output'].strip(), '40')

        # Batch inputs mode + C++ or Python solution
        batch_resp = self.client.post(
            '/api/coding/admin/generate-testcases/',
            {
                'inputs': ['5 3\n1 2 8 4 9\n', '2 2\n1 100\n'],
                'solution_language': 'python',
                'solution_code': (
                    "import sys\n"
                    "d = list(map(int, sys.stdin.read().split()))\n"
                    "print(sum(d[2:2+d[0]]))\n"
                ),
            },
            format='json',
        )
        self.assertEqual(batch_resp.status_code, 200)
        self.assertTrue(batch_resp.json()['all_ok'])
        self.assertEqual(batch_resp.json()['results'][0]['expected_output'].strip(), '24')
        self.assertEqual(batch_resp.json()['results'][1]['expected_output'].strip(), '101')

        # Syntax error in generator reports Generator Error cleanly
        err_resp = self.client.post(
            '/api/coding/admin/generate-testcases/',
            {
                'generator_code': 'def broken(:\n  pass',
                'count': 1,
                'solution_language': 'python',
                'solution_code': 'print(1)',
            },
            format='json',
        )
        self.assertEqual(err_resp.status_code, 200)
        self.assertEqual(err_resp.json()['status'], 'Generator Error')
        self.assertTrue(len(err_resp.json()['generator_error']) > 0)

    def test_multiline_sample_testcase_preserved(self):
        self.client.force_authenticate(user=self.admin_user)
        resp = self.client.post(
            '/api/coding/admin/problems/',
            {
                'title': 'Multiline Sample Check',
                'difficulty': 'Medium',
                'level_id': self.level.Number,
                'topic_id': self.topic.id,
                'description': 'Test multiline sample testcases.',
                'sample_testcases': [
                    {
                        'input_data': '5 3\n1 2 8 4 9',
                        'expected_output': '3\nOK',
                        'explanation': 'Line 1 note\nLine 2 note',
                    }
                ],
                'hidden_testcases': [],
            },
            format='json',
        )
        self.assertEqual(resp.status_code, 201, resp.json())
        sample = resp.json()['sample_testcases'][0]
        self.assertEqual(sample['input_data'], '5 3\n1 2 8 4 9')
        self.assertEqual(sample['expected_output'], '3\nOK')
        self.assertEqual(sample['explanation'], 'Line 1 note\nLine 2 note')
