from django.core.management.base import BaseCommand
from django.db import transaction
from getting_started.models import Level, Topic, SubTopic, Note, File, Link


def upsert_note(subtopic, notes_topic, description='', code_snippet=''):
    note, created = Note.objects.get_or_create(
        subtopic=subtopic,
        Notes_topic=notes_topic,
        defaults={
            'topic': subtopic.topic,
            'level': subtopic.level,
            'Description': description,
            'Code_snippet': code_snippet,
        },
    )
    if not created:
        note.topic = subtopic.topic
        note.level = subtopic.level
        note.Description = description
        note.Code_snippet = code_snippet
        note.save()
    return note


def upsert_links(subtopic, heading, link_pairs):
    """Create or update a File + Link group (up to 4 links per Link row)."""
    file_obj, _ = File.objects.get_or_create(
        subtopic=subtopic,
        heading=heading,
        defaults={'topic': subtopic.topic, 'level': subtopic.level},
    )
    if file_obj.topic_id != subtopic.topic_id or file_obj.level_id != subtopic.level_id:
        file_obj.topic = subtopic.topic
        file_obj.level = subtopic.level
        file_obj.save()

    Link.objects.filter(file=file_obj).delete()
    for i in range(0, len(link_pairs), 4):
        chunk = link_pairs[i:i + 4]
        kwargs = {'file': file_obj}
        for idx, (label, url) in enumerate(chunk, start=1):
            kwargs[f'link{idx}'] = label
            kwargs[f'url_link{idx}'] = url
        Link.objects.create(**kwargs)


def ensure_subtopic(level_num, topic_title, subtopic_title):
    level = Level.objects.get(Number=level_num)
    topic, _ = Topic.objects.get_or_create(
        Topic_title=topic_title,
        level=level,
    )
    subtopic, _ = SubTopic.objects.get_or_create(
        sub_topic=subtopic_title,
        topic=topic,
        level=level,
    )
    return subtopic


class Command(BaseCommand):
    help = 'Fix existing learning content bugs/stubs and seed missing modern CP/DSA topics.'

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write('Updating & enriching Getting Started learning content...')

        # ------------------------------------------------------------------
        # 1. FIXES & ENRICHMENT FOR EXISTING SUBTOPICS
        # ------------------------------------------------------------------

        # Level 0: Input/Output (Fast I/O & getline)
        io_sub = SubTopic.objects.filter(sub_topic='Input/Output', level_id=0).first()
        if io_sub:
            upsert_note(
                io_sub,
                'Fast I/O in Competitive Programming',
                (
                    "In competitive programming, standard `cin` and `cout` are synchronized with C stdio (`scanf`/`printf`) by default, "
                    "which can cause Time Limit Exceeded (TLE) when reading 10^5+ integers.\n\n"
                    "Adding two lines at the top of `main()` unties `cin` from `cout` and disables synchronization. "
                    "Always prefer `'\\n'` instead of `endl` because `endl` flushes the output buffer on every line.\n\n"
                    "Tips:\n"
                    "- Use `getline(cin >> ws, line)` when reading a full line with spaces after reading numbers.\n"
                    "- Use `while (cin >> x)` to read until End-Of-File (EOF).\n"
                    "- Use `cout << fixed << setprecision(6) << ans` for floating-point precision."
                ),
                (
                    "#include <bits/stdc++.h>\n"
                    "using namespace std;\n\n"
                    "int main() {\n"
                    "    ios::sync_with_stdio(false);\n"
                    "    cin.tie(nullptr);\n\n"
                    "    int n;\n"
                    "    cin >> n;\n"
                    "    string line;\n"
                    "    getline(cin >> ws, line); // consumes leading whitespace\n\n"
                    "    double pi = 3.1415926535;\n"
                    "    cout << n << \" -> \" << line << '\\n';\n"
                    "    cout << fixed << setprecision(4) << pi << '\\n';\n"
                    "    return 0;\n"
                    "}"
                ),
            )

        # Level 2: Linear Search (fix curly quotes and pseudocode)
        lin_sub = SubTopic.objects.filter(sub_topic='Linear Search', level_id=2).first()
        if lin_sub:
            Note.objects.filter(subtopic=lin_sub, Notes_topic='Linear search 2').delete()
            upsert_note(
                lin_sub,
                'Linear Search Implementation & Complexity',
                (
                    "Linear Search scans elements sequentially from index `0` to `n - 1` and stops as soon as the target `k` is found.\n\n"
                    "Complexity:\n"
                    "- Best Case: O(1) when target is at index 0\n"
                    "- Worst / Average Case: O(n) when target is at the end or absent\n"
                    "- Space Complexity: O(1) auxiliary space\n\n"
                    "Works on both sorted and unsorted arrays."
                ),
                (
                    "#include <bits/stdc++.h>\n"
                    "using namespace std;\n\n"
                    "int linearSearch(const vector<int>& arr, int target) {\n"
                    "    for (int i = 0; i < (int)arr.size(); ++i) {\n"
                    "        if (arr[i] == target) {\n"
                    "            return i;\n"
                    "        }\n"
                    "    }\n"
                    "    return -1;\n"
                    "}"
                ),
            )

        # Level 2: Lower Bound and Upper Bound
        lbub_sub = SubTopic.objects.filter(sub_topic='Lower Bound and Upper Bound', level_id=2).first()
        if lbub_sub:
            upsert_note(
                lbub_sub,
                'Frequency Counting & Pitfalls with STL',
                (
                    "In a sorted range `[first, last)`:\n"
                    "- `lower_bound(first, last, x)`: first iterator `it` such that `*it >= x`.\n"
                    "- `upper_bound(first, last, x)`: first iterator `it` such that `*it > x`.\n"
                    "- `binary_search(first, last, x)`: returns `true` if `x` exists, `false` otherwise.\n\n"
                    "Common Idioms:\n"
                    "- Count occurrences of `x`: `upper_bound(...) - lower_bound(...)`\n"
                    "- Count elements `<= x`: `upper_bound(...) - begin()`\n"
                    "- Pitfall: NEVER use `std::lower_bound(s.begin(), s.end(), x)` on `std::set` or `std::map` (that takes O(N)!); "
                    "always use the member method `s.lower_bound(x)` which runs in O(log N)."
                ),
                (
                    "vector<int> a = {1, 1, 2, 4, 4, 4, 5, 7};\n"
                    "int lb = lower_bound(a.begin(), a.end(), 4) - a.begin(); // index 3\n"
                    "int ub = upper_bound(a.begin(), a.end(), 4) - a.begin(); // index 6\n"
                    "int countOf4 = ub - lb; // 3\n"
                    "cout << \"First >= 4 at \" << lb << \", count = \" << countOf4 << '\\n';"
                ),
            )

        # Level 3: STL Queues, Stack, Priority Queue (replace stubs)
        queue_sub = SubTopic.objects.filter(sub_topic='Queues', level_id=3).first()
        if queue_sub:
            upsert_note(
                queue_sub,
                'STL std::queue Complete Guide',
                (
                    "`std::queue` is a FIFO (First-In, First-Out) container adaptor from `<queue>`.\n\n"
                    "Core Operations (all O(1)):\n"
                    "- `q.push(x)` / `q.emplace(x)`: insert element at the back\n"
                    "- `q.pop()`: remove the front element (does NOT return it!)\n"
                    "- `q.front()`: access the front element\n"
                    "- `q.back()`: access the last element\n"
                    "- `q.empty()`, `q.size()`: check emptiness or count\n\n"
                    "Essential for Breadth-First Search (BFS), level-order tree traversal, and sliding queues."
                ),
                (
                    "#include <bits/stdc++.h>\n"
                    "using namespace std;\n\n"
                    "int main() {\n"
                    "    queue<int> q;\n"
                    "    q.push(10); q.push(20); q.push(30);\n"
                    "    while (!q.empty()) {\n"
                    "        cout << q.front() << ' '; // 10 20 30\n"
                    "        q.pop();\n"
                    "    }\n"
                    "    return 0;\n"
                    "}"
                ),
            )
            upsert_links(queue_sub, 'Practice Problems (Queue)', [
                ('Implement Queue using Stacks (LeetCode)', 'https://leetcode.com/problems/implement-queue-using-stacks/'),
                ('Rotting Oranges BFS (LeetCode)', 'https://leetcode.com/problems/rotting-oranges/'),
            ])

        stack_sub = SubTopic.objects.filter(sub_topic='Stack', level_id=3).first()
        if stack_sub:
            upsert_note(
                stack_sub,
                'STL std::stack & Monotonic Stack Pattern',
                (
                    "`std::stack` is a LIFO (Last-In, First-Out) container adaptor from `<stack>`.\n\n"
                    "Core Operations (all O(1)):\n"
                    "- `st.push(x)`: push element onto the top\n"
                    "- `st.pop()`: remove top element (void return)\n"
                    "- `st.top()`: peek at top element (always check `!st.empty()` first)\n"
                    "- `st.empty()`, `st.size()`\n\n"
                    "Essential for balanced parentheses, expression evaluation, DFS, and Monotonic Stack (Next Greater Element in O(N))."
                ),
                (
                    "// Next Greater Element to the right in O(N)\n"
                    "vector<int> nextGreater(const vector<int>& a) {\n"
                    "    int n = a.size();\n"
                    "    vector<int> ans(n, -1);\n"
                    "    stack<int> st; // stores indices\n"
                    "    for (int i = 0; i < n; ++i) {\n"
                    "        while (!st.empty() && a[st.top()] < a[i]) {\n"
                    "            ans[st.top()] = a[i];\n"
                    "            st.pop();\n"
                    "        }\n"
                    "        st.push(i);\n"
                    "    }\n"
                    "    return ans;\n"
                    "}"
                ),
            )
            upsert_links(stack_sub, 'Practice Problems (Stack)', [
                ('Valid Parentheses (LeetCode)', 'https://leetcode.com/problems/valid-parentheses/'),
                ('Next Greater Element I (LeetCode)', 'https://leetcode.com/problems/next-greater-element-i/'),
            ])

        pq_sub = SubTopic.objects.filter(sub_topic='Priority Queue', level_id=3).first()
        if pq_sub:
            upsert_note(
                pq_sub,
                'Max-Heap, Min-Heap & Custom Comparators',
                (
                    "`std::priority_queue` is backed by a binary heap.\n\n"
                    "Time Complexities:\n"
                    "- `push(x)`: O(log N)\n"
                    "- `pop()`: O(log N)\n"
                    "- `top()`: O(1)\n\n"
                    "By default it is a **Max-Heap** (largest element on top). To create a **Min-Heap**, pass `vector<T>` and `greater<T>`.\n"
                    "Used heavily in Dijkstra's Shortest Path, Prim's MST, Kth Largest Element, and Huffman Coding."
                ),
                (
                    "// Max-Heap (default)\n"
                    "priority_queue<int> maxHeap;\n\n"
                    "// Min-Heap\n"
                    "priority_queue<int, vector<int>, greater<int>> minHeap;\n\n"
                    "// Min-Heap of pairs (distance, node) for Dijkstra\n"
                    "using P = pair<long long, int>;\n"
                    "priority_queue<P, vector<P>, greater<P>> pq;\n"
                    "pq.push({0, 1});\n\n"
                    "// Custom comparator (note: comparator returns true if a has LOWER priority than b)\n"
                    "struct Cmp {\n"
                    "    bool operator()(const P& a, const P& b) const {\n"
                    "        return a.second > b.second; // smaller second on top\n"
                    "    }\n"
                    "};"
                ),
            )

        # Level 7: DSU Complete Implementation (fix dsu[v] bug!)
        dsu_complete = SubTopic.objects.filter(sub_topic='Complete Implementation', level_id=7).first()
        if dsu_complete:
            upsert_note(
                dsu_complete,
                'dsu10',
                (
                    "Complete Disjoint Set Union (DSU) combining **Path Compression** in `find_root` and **Union by Size** in `unite`.\n\n"
                    "Time Complexity: O(alpha(N)) amortized per operation, where alpha is the inverse Ackermann function (<= 4 for all practical N).\n"
                    "Space Complexity: O(N)."
                ),
                (
                    "#include <bits/stdc++.h>\n"
                    "using namespace std;\n\n"
                    "struct DSU {\n"
                    "    vector<int> parent, sz;\n"
                    "    int components;\n\n"
                    "    DSU(int n) : parent(n + 1), sz(n + 1, 1), components(n) {\n"
                    "        iota(parent.begin(), parent.end(), 0);\n"
                    "    }\n\n"
                    "    int find(int x) {\n"
                    "        if (parent[x] == x) return x;\n"
                    "        return parent[x] = find(parent[x]); // Path compression\n"
                    "    }\n\n"
                    "    bool unite(int a, int b) {\n"
                    "        a = find(a);\n"
                    "        b = find(b);\n"
                    "        if (a == b) return false;\n"
                    "        if (sz[a] < sz[b]) swap(a, b); // Union by size\n"
                    "        parent[b] = a;\n"
                    "        sz[a] += sz[b];\n"
                    "        components--;\n"
                    "        return true;\n"
                    "    }\n"
                    "};"
                ),
            )

        # Level 8: String Hashing (enrich with polynomial rolling hash code)
        sh_sub = SubTopic.objects.filter(sub_topic='String Hashing', level_id=8).first()
        if sh_sub:
            upsert_note(
                sh_sub,
                'Polynomial Rolling Hash & Double Hashing',
                (
                    "Polynomial rolling hash maps a string `s` of length `n` into an integer modulo `M`:\n"
                    "`H(s) = sum_{i=0}^{n-1} (s[i] * p^i) mod M`\n\n"
                    "With precomputed prefix hashes `h[i]` and powers `pw[i]`, any substring `s[l..r]` hash can be queried in **O(1)**!\n"
                    "To eliminate birthday-paradox hash collisions on large test sets (10^5+ strings), always use **Double Hashing** with two distinct primes (`M1 = 1e9+7`, `M2 = 1e9+9`)."
                ),
                (
                    "struct RollingHash {\n"
                    "    static constexpr long long P = 31, M = 1000000007LL;\n"
                    "    vector<long long> h, pw;\n\n"
                    "    RollingHash(const string& s) {\n"
                    "        int n = s.size();\n"
                    "        h.assign(n + 1, 0);\n"
                    "        pw.assign(n + 1, 1);\n"
                    "        for (int i = 0; i < n; ++i) {\n"
                    "            pw[i + 1] = (pw[i] * P) % M;\n"
                    "            h[i + 1] = (h[i] * P + (s[i] - 'a' + 1)) % M;\n"
                    "        }\n"
                    "    }\n\n"
                    "    // Hash of s[l..r] (0-indexed, inclusive) in O(1)\n"
                    "    long long query(int l, int r) const {\n"
                    "        long long res = (h[r + 1] - h[l] * pw[r - l + 1]) % M;\n"
                    "        return res < 0 ? res + M : res;\n"
                    "    }\n"
                    "};"
                ),
            )

        # ------------------------------------------------------------------
        # 2. NEW SUBTOPICS & TOPICS FOR A COMPLETE CURRICULUM
        # ------------------------------------------------------------------

        # Level 0: Time & Space Complexity
        sub = ensure_subtopic(0, 'Basics of C++', 'Time & Space Complexity (Big-O)')
        upsert_note(
            sub,
            'Asymptotic Analysis & CP Constraints Guide',
            (
                "Before writing code, analyze whether your algorithm passes within the typical **1-second Time Limit** (~10^8 simple operations in C++).\n\n"
                "Constraint -> Target Complexity Guide:\n"
                "- N <= 10-12: O(N!) or O(2^N) (Backtracking / Bitmask)\n"
                "- N <= 20: O(2^N * N) (Bitmask DP)\n"
                "- N <= 500: O(N^3) (Floyd-Warshall, Interval DP)\n"
                "- N <= 5,000: O(N^2) (Nested loops, quadratic DP)\n"
                "- N <= 200,000: O(N log N) or O(N) (Sorting, Binary Search, Two Pointers, Segment Tree)\n"
                "- N <= 10^9+: O(log N) or O(1) (Math, Matrix Exponentiation, Binary Search on Answer)\n\n"
                "Memory Limit (typically 256 MB): ~6 * 10^7 `int`s max, or ~3 * 10^7 `long long`s."
            ),
            (
                "// O(1): Constant\n"
                "long long sum1ToN(long long n) { return n * (n + 1) / 2; }\n\n"
                "// O(log N): Binary halving\n"
                "int countBits(long long n) {\n"
                "    int cnt = 0;\n"
                "    while (n > 0) { cnt += (n & 1); n >>= 1; }\n"
                "    return cnt;\n"
                "}\n\n"
                "// O(N log N): Harmonic series sum (N/1 + N/2 + ... + N/N)\n"
                "void sieveStyleLoop(int n) {\n"
                "    for (int i = 1; i <= n; ++i)\n"
                "        for (int j = i; j <= n; j += i) { /* ... */ }\n"
                "}"
            ),
        )

        # Level 2: Binary Search on Answer
        sub = ensure_subtopic(2, 'Searching', 'Binary Search on Answer')
        upsert_note(
            sub,
            'Monotonic Predicate Pattern',
            (
                "When a problem asks for the **minimum possible maximum** or **maximum possible minimum** (and checking whether an answer `mid` is feasible is easy), "
                "you can binary search directly over the answer space!\n\n"
                "Steps:\n"
                "1. Define `bool can(long long mid)` that returns true if `mid` is feasible.\n"
                "2. Verify monotonicity: `[false, false, ..., true, true]` (find first true) or `[true, ..., true, false, ...]` (find last true).\n"
                "3. Keep `ans` updated whenever `can(mid)` succeeds to avoid off-by-one bugs!"
            ),
            (
                "// Example: Minimum max-subarray sum when splitting array into <= k parts\n"
                "bool canSplit(const vector<int>& a, int k, long long maxSum) {\n"
                "    int parts = 1;\n"
                "    long long curr = 0;\n"
                "    for (int x : a) {\n"
                "        if (x > maxSum) return false;\n"
                "        if (curr + x > maxSum) {\n"
                "            parts++;\n"
                "            curr = x;\n"
                "        } else {\n"
                "            curr += x;\n"
                "        }\n"
                "    }\n"
                "    return parts <= k;\n"
                "}\n\n"
                "long long splitArray(const vector<int>& a, int k) {\n"
                "    long long lo = *max_element(a.begin(), a.end());\n"
                "    long long hi = accumulate(a.begin(), a.end(), 0LL);\n"
                "    long long ans = hi;\n"
                "    while (lo <= hi) {\n"
                "        long long mid = lo + (hi - lo) / 2;\n"
                "        if (canSplit(a, k, mid)) { ans = mid; hi = mid - 1; }\n"
                "        else { lo = mid + 1; }\n"
                "    }\n"
                "    return ans;\n"
                "}"
            ),
        )
        upsert_links(sub, 'Practice Problems (Binary Search on Answer)', [
            ('Aggressive Cows (SPOJ)', 'https://www.spoj.com/problems/AGGRCOW/'),
            ('Split Array Largest Sum (LeetCode)', 'https://leetcode.com/problems/split-array-largest-sum/'),
            ('Koko Eating Bananas (LeetCode)', 'https://leetcode.com/problems/koko-eating-bananas/'),
        ])

        # Level 2: Quick Sort & Counting Sort
        sub = ensure_subtopic(2, 'Sorting', 'Quick Sort & Counting Sort')
        upsert_note(
            sub,
            'Divide & Conquer Partitioning vs Non-Comparison Sorting',
            (
                "**Quick Sort** picks a pivot, partitions elements smaller than pivot to the left and larger to the right, and recursively sorts both sides.\n"
                "- Average Time: O(N log N), Worst Case (already sorted with naive pivot): O(N^2) -> use randomized pivot!\n"
                "- Space: O(log N) recursion stack.\n\n"
                "**Counting Sort** counts frequencies of integer keys in range `[0, K]`.\n"
                "- Time: O(N + K), Space: O(K). Optimal when `K` is small (e.g., `K <= 10^6`)."
            ),
            (
                "// Counting Sort for non-negative integers up to maxVal\n"
                "void countingSort(vector<int>& a) {\n"
                "    if (a.empty()) return;\n"
                "    int mx = *max_element(a.begin(), a.end());\n"
                "    vector<int> cnt(mx + 1, 0);\n"
                "    for (int x : a) cnt[x]++;\n"
                "    int idx = 0;\n"
                "    for (int v = 0; v <= mx; ++v) {\n"
                "        while (cnt[v]--) a[idx++] = v;\n"
                "    }\n"
                "}"
            ),
        )

        # Level 4: Recursion Fundamentals
        sub = ensure_subtopic(4, 'Recursion & Back-Tracking', 'Recursion Fundamentals')
        upsert_note(
            sub,
            'Base Case, Recurrence Relation & Call Stack',
            (
                "Every recursive function needs:\n"
                "1. **Base Case(s)**: smallest subproblems solved directly without further recursion.\n"
                "2. **Recursive Step**: breaks the problem into strictly smaller subproblems.\n\n"
                "Always trace the **recursion tree** to estimate time complexity (`total nodes * work per node`) and **stack depth** (space complexity)."
            ),
            (
                "// Fast recursive power in O(log b)\n"
                "long long fastPow(long long a, long long b) {\n"
                "    if (b == 0) return 1;\n"
                "    long long half = fastPow(a, b / 2);\n"
                "    long long res = half * half;\n"
                "    if (b & 1) res *= a;\n"
                "    return res;\n"
                "}"
            ),
        )

        # Level 4: Backtracking
        sub = ensure_subtopic(4, 'Recursion & Back-Tracking', 'Backtracking (Subsets, Permutations & N-Queens)')
        upsert_note(
            sub,
            'Choose - Explore - Unchoose Template',
            (
                "Backtracking explores all valid candidates systematically and **undoes** choices (restoring state) when a branch cannot lead to a valid solution.\n\n"
                "Standard Pattern:\n"
                "1. If base condition met, record `current` into `ans`.\n"
                "2. Loop over candidates: check validity (prune invalid branches early!), push choice, recurse, and **pop/undo** choice."
            ),
            (
                "void genSubsets(int idx, const vector<int>& nums, vector<int>& cur, vector<vector<int>>& ans) {\n"
                "    if (idx == (int)nums.size()) {\n"
                "        ans.push_back(cur);\n"
                "        return;\n"
                "    }\n"
                "    // Exclude nums[idx]\n"
                "    genSubsets(idx + 1, nums, cur, ans);\n"
                "    // Include nums[idx]\n"
                "    cur.push_back(nums[idx]);\n"
                "    genSubsets(idx + 1, nums, cur, ans);\n"
                "    cur.pop_back(); // backtrack!\n"
                "}"
            ),
        )
        upsert_links(sub, 'Practice Problems (Backtracking)', [
            ('Subsets (LeetCode)', 'https://leetcode.com/problems/subsets/'),
            ('N-Queens (LeetCode)', 'https://leetcode.com/problems/n-queens/'),
        ])

        # Level 4: Two Pointers & Sliding Window (New Topic)
        sub = ensure_subtopic(4, 'Two Pointers & Sliding Window', 'Two Pointers Technique')
        upsert_note(
            sub,
            'Converging & Same-Direction Pointers in O(N)',
            (
                "Two pointers reduce brute-force O(N^2) pair/subarray checks to **O(N)** by exploiting monotonicity (usually after sorting).\n\n"
                "Two common variants:\n"
                "1. **Opposite ends (`l = 0, r = n - 1`)**: Two Sum in sorted array, Container With Most Water, 3Sum.\n"
                "2. **Slow/Fast pointers (`slow`, `fast`)**: Remove duplicates in-place, partition arrays, cycle detection."
            ),
            (
                "// Check if sorted array has pair summing to target in O(N)\n"
                "bool hasPairSum(const vector<int>& a, int target) {\n"
                "    int l = 0, r = (int)a.size() - 1;\n"
                "    while (l < r) {\n"
                "        long long sum = 1LL * a[l] + a[r];\n"
                "        if (sum == target) return true;\n"
                "        if (sum < target) l++;\n"
                "        else r--;\n"
                "    }\n"
                "    return false;\n"
                "}"
            ),
        )

        sub = ensure_subtopic(4, 'Two Pointers & Sliding Window', 'Sliding Window')
        upsert_note(
            sub,
            'Fixed-Size & Variable-Size Windows',
            (
                "Sliding Window maintains a contiguous subarray `[l..r]` and updates window state incrementally in O(1) amortized per step.\n\n"
                "- **Fixed Window (size K)**: add `a[r]`, remove `a[r - K]`.\n"
                "- **Variable Window**: expand `r` each iteration; while the window condition is violated (or satisfied), shrink `l`."
            ),
            (
                "// Longest subarray with sum <= K (non-negative elements) in O(N)\n"
                "int longestSubarrayAtMostK(const vector<int>& a, long long k) {\n"
                "    int l = 0, best = 0;\n"
                "    long long sum = 0;\n"
                "    for (int r = 0; r < (int)a.size(); ++r) {\n"
                "        sum += a[r];\n"
                "        while (sum > k && l <= r) {\n"
                "            sum -= a[l++];\n"
                "        }\n"
                "        best = max(best, r - l + 1);\n"
                "    }\n"
                "    return best;\n"
                "}"
            ),
        )
        upsert_links(sub, 'Practice Problems (Sliding Window)', [
            ('Longest Substring Without Repeating Characters', 'https://leetcode.com/problems/longest-substring-without-repeating-characters/'),
            ('Minimum Size Subarray Sum', 'https://leetcode.com/problems/minimum-size-subarray-sum/'),
        ])

        # Level 4: Greedy Algorithms (New Topic)
        sub = ensure_subtopic(4, 'Greedy Algorithms', 'Greedy Essentials & Interval Scheduling')
        upsert_note(
            sub,
            'When Greedy Works & Activity Selection',
            (
                "A greedy algorithm makes the locally optimal choice at each step hoping to reach a global optimum.\n"
                "Always verify greedy correctness with an **exchange argument** (proving swapping any non-greedy choice doesn't worsen the answer).\n\n"
                "**Classic Activity Selection**: To pick the maximum number of non-overlapping intervals, sort by **earliest ending time**!"
            ),
            (
                "int maxNonOverlapping(vector<pair<int, int>>& intervals) {\n"
                "    // Each interval is {start, end}; sort by end time\n"
                "    sort(intervals.begin(), intervals.end(), [](const auto& a, const auto& b) {\n"
                "        return a.second < b.second;\n"
                "    });\n"
                "    int count = 0, lastEnd = INT_MIN;\n"
                "    for (auto [start, end] : intervals) {\n"
                "        if (start >= lastEnd) {\n"
                "            count++;\n"
                "            lastEnd = end;\n"
                "        }\n"
                "    }\n"
                "    return count;\n"
                "}"
            ),
        )

        # Level 6: Trees -> Tree Traversals, Diameter & Subtree DP
        sub = ensure_subtopic(6, 'Trees', 'Tree Traversals, Diameter & Subtree DP')
        upsert_note(
            sub,
            'Rooted DFS, Subtree Sizes & Tree Diameter',
            (
                "A tree with `N` vertices has `N - 1` edges and no cycles, so a simple `parent` parameter replaces the `visited` array in DFS!\n\n"
                "Key Properties:\n"
                "- **Subtree Size**: `sz[u] = 1 + sum(sz[v])` for all children `v`.\n"
                "- **Tree Diameter** (longest path between any two nodes): run BFS/DFS from any node to find the farthest node `A`, then run BFS/DFS from `A` to find `B`. Distance(A, B) is the diameter in O(N)!"
            ),
            (
                "void dfs(int u, int p, const vector<vector<int>>& adj, vector<int>& sz, vector<int>& depth) {\n"
                "    sz[u] = 1;\n"
                "    for (int v : adj[u]) {\n"
                "        if (v == p) continue;\n"
                "        depth[v] = depth[u] + 1;\n"
                "        dfs(v, u, adj, sz, depth);\n"
                "        sz[u] += sz[v];\n"
                "    }\n"
                "}"
            ),
        )
        upsert_links(sub, 'Practice Problems (Trees)', [
            ('Tree Diameter (CSES)', 'https://cses.fi/problemset/task/1131'),
            ('Subordinates (CSES)', 'https://cses.fi/problemset/task/1674'),
        ])

        # Level 7: Segment Tree -> Lazy Propagation
        sub = ensure_subtopic(7, 'Segment Tree', 'Lazy Propagation (Range Updates)')
        upsert_note(
            sub,
            'Deferred Range Updates in O(log N)',
            (
                "Standard Segment Tree supports point updates in O(log N), but naive range updates take O(N).\n"
                "**Lazy Propagation** stores pending updates in a `lazy[]` array on covered segments and only pushes them down to children when a query/update needs to go deeper."
            ),
            (
                "struct LazySegTree {\n"
                "    int n;\n"
                "    vector<long long> tree, lazy;\n"
                "    LazySegTree(int n) : n(n), tree(4 * n, 0), lazy(4 * n, 0) {}\n\n"
                "    void push(int node, int l, int r) {\n"
                "        if (lazy[node] != 0) {\n"
                "            tree[node] += (r - l + 1) * lazy[node];\n"
                "            if (l != r) {\n"
                "                lazy[2 * node] += lazy[node];\n"
                "                lazy[2 * node + 1] += lazy[node];\n"
                "            }\n"
                "            lazy[node] = 0;\n"
                "        }\n"
                "    }\n\n"
                "    void update(int node, int l, int r, int ql, int qr, long long val) {\n"
                "        push(node, l, r);\n"
                "        if (qr < l || r < ql) return;\n"
                "        if (ql <= l && r <= qr) {\n"
                "            lazy[node] += val;\n"
                "            push(node, l, r);\n"
                "            return;\n"
                "        }\n"
                "        int mid = (l + r) / 2;\n"
                "        update(2 * node, l, mid, ql, qr, val);\n"
                "        update(2 * node + 1, mid + 1, r, ql, qr, val);\n"
                "        tree[node] = tree[2 * node] + tree[2 * node + 1];\n"
                "    }\n\n"
                "    long long query(int node, int l, int r, int ql, int qr) {\n"
                "        push(node, l, r);\n"
                "        if (qr < l || r < ql) return 0;\n"
                "        if (ql <= l && r <= qr) return tree[node];\n"
                "        int mid = (l + r) / 2;\n"
                "        return query(2 * node, l, mid, ql, qr) + query(2 * node + 1, mid + 1, r, ql, qr);\n"
                "    }\n"
                "};"
            ),
        )

        # Level 7: Fenwick Tree (New Topic)
        sub = ensure_subtopic(7, 'Fenwick Tree (BIT)', 'Binary Indexed Tree (Fenwick Tree)')
        upsert_note(
            sub,
            'Point Update & Prefix Sum in 10 Lines',
            (
                "A **Fenwick Tree (BIT)** computes prefix sums and handles point updates in **O(log N)** with half the memory and 4x smaller constant factor than a Segment Tree.\n\n"
                "It uses `i & -i` (the lowest set bit of 1-indexed `i`) to jump between parent/child ranges."
            ),
            (
                "struct Fenwick {\n"
                "    int n;\n"
                "    vector<long long> bit;\n"
                "    Fenwick(int n) : n(n), bit(n + 1, 0) {}\n\n"
                "    void add(int idx, long long val) { // 1-indexed\n"
                "        for (; idx <= n; idx += idx & -idx)\n"
                "            bit[idx] += val;\n"
                "    }\n\n"
                "    long long sum(int idx) const { // prefix [1..idx]\n"
                "        long long res = 0;\n"
                "        for (; idx > 0; idx -= idx & -idx)\n"
                "            res += bit[idx];\n"
                "        return res;\n"
                "    }\n\n"
                "    long long rangeSum(int l, int r) const {\n"
                "        return sum(r) - sum(l - 1);\n"
                "    }\n"
                "};"
            ),
        )

        # Level 8: Trie (Prefix Tree)
        sub = ensure_subtopic(8, 'String Algorithm', 'Trie (Prefix Tree)')
        upsert_note(
            sub,
            'Dictionary Prefix Search & Bitwise XOR Trie',
            (
                "A **Trie** stores a set of strings character-by-character so insert, exact lookup, and prefix matching all run in **O(|S|)**.\n\n"
                "In Competitive Programming, a **Binary Trie** (branching on bits 30 down to 0) also solves Maximum XOR Pair / Subarray queries in O(31 * N)!"
            ),
            (
                "struct TrieNode {\n"
                "    int next[26];\n"
                "    int endCount = 0, prefixCount = 0;\n"
                "    TrieNode() { fill(begin(next), end(next), -1); }\n"
                "};\n\n"
                "struct Trie {\n"
                "    vector<TrieNode> t = {TrieNode()};\n\n"
                "    void insert(const string& s) {\n"
                "        int cur = 0;\n"
                "        for (char c : s) {\n"
                "            int ch = c - 'a';\n"
                "            if (t[cur].next[ch] == -1) {\n"
                "                t[cur].next[ch] = t.size();\n"
                "                t.emplace_back();\n"
                "            }\n"
                "            cur = t[cur].next[ch];\n"
                "            t[cur].prefixCount++;\n"
                "        }\n"
                "        t[cur].endCount++;\n"
                "    }\n\n"
                "    bool search(const string& s) const {\n"
                "        int cur = 0;\n"
                "        for (char c : s) {\n"
                "            int ch = c - 'a';\n"
                "            if (t[cur].next[ch] == -1) return false;\n"
                "            cur = t[cur].next[ch];\n"
                "        }\n"
                "        return t[cur].endCount > 0;\n"
                "    }\n"
                "};"
            ),
        )

        # Level 9: Dynamic Programming additions
        sub = ensure_subtopic(9, 'Dynamic Programming', '0/1 & Unbounded Knapsack')
        upsert_note(
            sub,
            'Space-Optimized Knapsack & Coin Change',
            (
                "Key difference in 1D DP loop direction:\n"
                "- **0/1 Knapsack** (each item used at most once): iterate capacity `w` **backwards** (`W` down to `wt[i]`) so an item isn't reused in the same row.\n"
                "- **Unbounded Knapsack / Coin Change** (unlimited copies): iterate capacity `w` **forwards** (`wt[i]` up to `W`)."
            ),
            (
                "// 0/1 Knapsack in O(N * W) time, O(W) space\n"
                "long long knapsack01(int W, const vector<int>& wt, const vector<long long>& val) {\n"
                "    vector<long long> dp(W + 1, 0);\n"
                "    for (int i = 0; i < (int)wt.size(); ++i) {\n"
                "        for (int w = W; w >= wt[i]; --w) {\n"
                "            dp[w] = max(dp[w], dp[w - wt[i]] + val[i]);\n"
                "        }\n"
                "    }\n"
                "    return dp[W];\n"
                "}"
            ),
        )

        sub = ensure_subtopic(9, 'Dynamic Programming', 'Grid & Interval DP')
        upsert_note(
            sub,
            '2D Grid Paths & Interval Subproblem Transitions',
            (
                "**Grid DP**: state `dp[r][c]` depends on `dp[r-1][c]` and `dp[r][c-1]` (e.g., Unique Paths, Minimum Path Sum).\n"
                "**Interval DP**: state `dp[l][r]` solves for subarray `[l..r]` by iterating length `len = 2..n` and trying split point `k` (`l <= k < r`)."
            ),
            (
                "// Minimum Path Sum in an R x C grid\n"
                "int minPathSum(const vector<vector<int>>& grid) {\n"
                "    int R = grid.size(), C = grid[0].size();\n"
                "    vector<int> dp(C, INT_MAX);\n"
                "    dp[0] = 0;\n"
                "    for (int r = 0; r < R; ++r) {\n"
                "        dp[0] += grid[r][0];\n"
                "        for (int c = 1; c < C; ++c) {\n"
                "            dp[c] = min(dp[c], dp[c - 1]) + grid[r][c];\n"
                "        }\n"
                "    }\n"
                "    return dp[C - 1];\n"
                "}"
            ),
        )

        sub = ensure_subtopic(9, 'Dynamic Programming', 'Bitmask & Tree DP')
        upsert_note(
            sub,
            'Subset Bitmask DP & Independent Set on Trees',
            (
                "**Bitmask DP** encodes a visited subset of `N <= 20` items as an integer `mask` in `[0, 2^N - 1]`.\n"
                "**Tree DP** computes `dp[u][state]` bottom-up via DFS from leaves to root (e.g., `dp[u][0]` = best when `u` is excluded, `dp[u][1]` = best when `u` is included)."
            ),
            (
                "// Max Weight Independent Set on Tree\n"
                "void dfsTreeDP(int u, int p, const vector<vector<int>>& adj, const vector<long long>& w, vector<array<long long, 2>>& dp) {\n"
                "    dp[u][0] = 0;\n"
                "    dp[u][1] = w[u];\n"
                "    for (int v : adj[u]) {\n"
                "        if (v == p) continue;\n"
                "        dfsTreeDP(v, u, adj, w, dp);\n"
                "        dp[u][0] += max(dp[v][0], dp[v][1]);\n"
                "        dp[u][1] += dp[v][0];\n"
                "    }\n"
                "}"
            ),
        )

        self.stdout.write(self.style.SUCCESS('Successfully updated and seeded Getting Started learning content!'))
