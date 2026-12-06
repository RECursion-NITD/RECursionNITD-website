from django.core.management.base import BaseCommand
from django.db import transaction

from coding.models import Problem, TestCase
from getting_started.models import SubTopic


PROBLEMS_DATA = [
    {
        'title': 'Second Largest Distinct Element',
        'slug': 'second-largest-element',
        'difficulty': 'Easy',
        'level_num': 0,
        'topic_title': 'Basics of C++',
        'subtopic_title': 'Time & Space Complexity (Big-O)',
        'order': 1,
        'description': (
            "Given an integer array `A` of size `N`, find the **second largest distinct** element in the array.\n\n"
            "If there is no second largest distinct element (for example, all elements are equal or `N < 2`), print `-1`."
        ),
        'input_format': (
            "- First line contains an integer `N` (the number of elements).\n"
            "- Second line contains `N` space-separated integers `A[0], A[1], ..., A[N-1]`."
        ),
        'output_format': 'Print a single integer: the second largest distinct element, or `-1` if it does not exist.',
        'constraints': '- `1 <= N <= 10^5`\n- `-10^9 <= A[i] <= 10^9`',
        'hints': 'Maintain two variables `first` and `second` initialized to `-INF` in a single O(N) pass, skipping duplicates of `first`.',
        'starter_code_cpp': (
            "#include <bits/stdc++.h>\n"
            "using namespace std;\n\n"
            "int main() {\n"
            "    ios::sync_with_stdio(false);\n"
            "    cin.tie(nullptr);\n\n"
            "    int n;\n"
            "    if (!(cin >> n)) return 0;\n"
            "    vector<long long> a(n);\n"
            "    for (int i = 0; i < n; ++i) cin >> a[i];\n\n"
            "    // Write your solution here\n"
            "    \n"
            "    return 0;\n"
            "}\n"
        ),
        'starter_code_python': (
            "import sys\n\n"
            "def solve():\n"
            "    data = sys.stdin.read().split()\n"
            "    if not data:\n"
            "        return\n"
            "    n = int(data[0])\n"
            "    a = list(map(int, data[1:1+n]))\n"
            "    # Write your solution here\n"
            "    pass\n\n"
            "if __name__ == '__main__':\n"
            "    solve()\n"
        ),
        'starter_code_java': (
            "import java.util.*;\n\n"
            "public class Main {\n"
            "    public static void main(String[] args) {\n"
            "        Scanner sc = new Scanner(System.in);\n"
            "        if (!sc.hasNextInt()) return;\n"
            "        int n = sc.nextInt();\n"
            "        long[] a = new long[n];\n"
            "        for (int i = 0; i < n; i++) a[i] = sc.nextLong();\n"
            "        // Write your solution here\n"
            "    }\n"
            "}\n"
        ),
        'starter_code_js': (
            "const fs = require('fs');\n"
            "const data = fs.readFileSync(0, 'utf8').trim().split(/\\s+/);\n"
            "if (data[0]) {\n"
            "    const n = Number(data[0]);\n"
            "    const a = data.slice(1, 1 + n).map(Number);\n"
            "    // Write your solution here\n"
            "}\n"
        ),
        'testcases': [
            ('6\n12 35 1 10 34 1', '34', True, 'The largest element is 35 and the second largest distinct element is 34.'),
            ('3\n10 10 10', '-1', True, 'All elements are equal, so no second largest distinct element exists.'),
            ('1\n42', '-1', False, ''),
            ('2\n5 10', '5', False, ''),
            ('5\n-10 -20 -5 -5 -30', '-10', False, ''),
            ('4\n1000000000 -1000000000 999999999 1000000000', '999999999', False, ''),
            ('5\n0 -1 -2 -3 0', '-1', False, ''),
            ('7\n7 7 6 6 5 4 3', '6', False, ''),
        ],
    },
    {
        'title': 'Fast Modular Exponentiation',
        'slug': 'fast-modular-exponentiation',
        'difficulty': 'Easy',
        'level_num': 0,
        'topic_title': 'Mathematics',
        'subtopic_title': 'Modular Arithmetic',
        'order': 2,
        'description': (
            "Given three non-negative integers `A`, `B`, and `M`, compute `(A^B) mod M`.\n\n"
            "Since `B` can be as large as `10^18`, multiplying `A` linearly `B` times will exceed the time limit. Use binary exponentiation!"
        ),
        'input_format': 'A single line containing three space-separated integers `A`, `B`, and `M`.',
        'output_format': 'Print a single integer: `(A^B) mod M`.',
        'constraints': '- `0 <= A <= 10^9`\n- `0 <= B <= 10^18`\n- `1 <= M <= 10^9 + 7`',
        'hints': 'Square the base and halve the exponent at each step. Remember edge case M = 1 (answer is 0) and B = 0 (answer is 1 % M).',
        'starter_code_cpp': (
            "#include <bits/stdc++.h>\n"
            "using namespace std;\n\n"
            "int main() {\n"
            "    ios::sync_with_stdio(false);\n"
            "    cin.tie(nullptr);\n\n"
            "    long long a, b, m;\n"
            "    cin >> a >> b >> m;\n"
            "    // Compute (a^b) % m\n"
            "    \n"
            "    return 0;\n"
            "}\n"
        ),
        'starter_code_python': (
            "a, b, m = map(int, input().split())\n"
            "# Compute (a^b) % m\n"
        ),
        'starter_code_java': (
            "import java.util.*;\n\n"
            "public class Main {\n"
            "    public static void main(String[] args) {\n"
            "        Scanner sc = new Scanner(System.in);\n"
            "        long a = sc.nextLong(), b = sc.nextLong(), m = sc.nextLong();\n"
            "        // Compute (a^b) % m\n"
            "    }\n"
            "}\n"
        ),
        'starter_code_js': (
            "const fs = require('fs');\n"
            "const [a, b, m] = fs.readFileSync(0, 'utf8').trim().split(/\\s+/).map(BigInt);\n"
            "// Compute (a^b) % m using BigInt\n"
        ),
        'testcases': [
            ('2 10 1000', '24', True, '2^10 = 1024, and 1024 mod 1000 = 24.'),
            ('3 0 7', '1', True, 'Any number to the power 0 is 1; 1 mod 7 = 1.'),
            ('5 3 1', '0', False, ''),
            ('0 0 5', '1', False, ''),
            ('0 15 5', '0', False, ''),
            ('2 1000000000000000000 1000000007', '719476260', False, ''),
            ('987654321 123456789 1000000007', '379110096', False, ''),
            ('1000000000 999999999 998244353', '996990367', False, ''),
        ],
    },
    {
        'title': 'Count Primes Up To N',
        'slug': 'count-primes-up-to-n',
        'difficulty': 'Easy',
        'level_num': 1,
        'topic_title': 'Number Theory',
        'subtopic_title': 'Sieve',
        'order': 3,
        'description': (
            "Given an integer `N`, count the total number of **prime numbers** less than or equal to `N`.\n\n"
            "Use the **Sieve of Eratosthenes** to achieve `O(N log log N)` time complexity."
        ),
        'input_format': 'A single integer `N`.',
        'output_format': 'Print the count of prime numbers `<= N`.',
        'constraints': '- `0 <= N <= 10^6`',
        'hints': 'Initialize a boolean array `isPrime` of size `N + 1` to `true`, mark `0` and `1` false, and for each `p` from `2` to `sqrt(N)`, mark multiples starting from `p * p`.',
        'starter_code_cpp': (
            "#include <bits/stdc++.h>\n"
            "using namespace std;\n\n"
            "int main() {\n"
            "    ios::sync_with_stdio(false);\n"
            "    cin.tie(nullptr);\n\n"
            "    int n;\n"
            "    cin >> n;\n"
            "    // Write Sieve of Eratosthenes here\n"
            "    \n"
            "    return 0;\n"
            "}\n"
        ),
        'starter_code_python': (
            "n = int(input())\n"
            "# Write your solution here\n"
        ),
        'starter_code_java': (
            "import java.util.*;\n\n"
            "public class Main {\n"
            "    public static void main(String[] args) {\n"
            "        Scanner sc = new Scanner(System.in);\n"
            "        int n = sc.nextInt();\n"
            "        // Write your solution here\n"
            "    }\n"
            "}\n"
        ),
        'starter_code_js': (
            "const fs = require('fs');\n"
            "const n = Number(fs.readFileSync(0, 'utf8').trim());\n"
            "// Write your solution here\n"
        ),
        'testcases': [
            ('10', '4', True, 'The primes <= 10 are 2, 3, 5, 7 (4 primes).'),
            ('1', '0', True, '1 is neither prime nor composite, so there are 0 primes <= 1.'),
            ('0', '0', False, ''),
            ('2', '1', False, ''),
            ('100', '25', False, ''),
            ('10000', '1229', False, ''),
            ('100000', '9592', False, ''),
            ('1000000', '78498', False, ''),
        ],
    },
    {
        'title': 'Single Unique Number',
        'slug': 'single-unique-number',
        'difficulty': 'Easy',
        'level_num': 1,
        'topic_title': 'Bitwise',
        'subtopic_title': 'Operations and Properties',
        'order': 4,
        'description': (
            "Given an array of `N` integers where **every element appears exactly twice except for one unique element** that appears once, "
            "find and print that single unique element.\n\n"
            "Can you solve it in `O(N)` time and `O(1)` extra space?"
        ),
        'input_format': (
            "- First line contains an odd integer `N`.\n"
            "- Second line contains `N` space-separated integers."
        ),
        'output_format': 'Print the single unique integer.',
        'constraints': '- `1 <= N <= 2 * 10^5` (`N` is odd)\n- `-10^9 <= A[i] <= 10^9`',
        'hints': 'Remember the XOR properties: `x ^ x = 0` and `x ^ 0 = x`. XOR all elements together!',
        'starter_code_cpp': (
            "#include <bits/stdc++.h>\n"
            "using namespace std;\n\n"
            "int main() {\n"
            "    ios::sync_with_stdio(false);\n"
            "    cin.tie(nullptr);\n\n"
            "    int n;\n"
            "    cin >> n;\n"
            "    // Write your O(1) space solution here\n"
            "    \n"
            "    return 0;\n"
            "}\n"
        ),
        'starter_code_python': (
            "import sys\n"
            "data = list(map(int, sys.stdin.read().split()))\n"
            "n = data[0]\n"
            "nums = data[1:1+n]\n"
            "# Write your solution here\n"
        ),
        'starter_code_java': (
            "import java.util.*;\n\n"
            "public class Main {\n"
            "    public static void main(String[] args) {\n"
            "        Scanner sc = new Scanner(System.in);\n"
            "        int n = sc.nextInt();\n"
            "        // Write your solution here\n"
            "    }\n"
            "}\n"
        ),
        'starter_code_js': (
            "const fs = require('fs');\n"
            "const data = fs.readFileSync(0, 'utf8').trim().split(/\\s+/).map(Number);\n"
            "const n = data[0];\n"
            "const nums = data.slice(1, 1 + n);\n"
            "// Write your solution here\n"
        ),
        'testcases': [
            ('5\n4 1 2 1 2', '4', True, '1 and 2 appear twice; 4 appears once.'),
            ('1\n99', '99', True, 'Only one element exists in the array.'),
            ('3\n-5 7 -5', '7', False, ''),
            ('7\n0 1000000000 -1000000000 0 42 1000000000 -1000000000', '42', False, ''),
            ('5\n-3 -3 -9 -1 -1', '-9', False, ''),
            ('9\n10 20 30 40 50 40 30 20 10', '50', False, ''),
        ],
    },
    {
        'title': 'First and Last Position in Sorted Array',
        'slug': 'first-and-last-position',
        'difficulty': 'Easy',
        'level_num': 2,
        'topic_title': 'Searching',
        'subtopic_title': 'Binary Search',
        'order': 5,
        'description': (
            "Given a **sorted** (non-decreasing) array `A` of `N` integers and a target value `X`, "
            "find the **0-indexed** starting and ending position of `X` in the array.\n\n"
            "If `X` is not found in `A`, print `-1 -1`."
        ),
        'input_format': (
            "- First line contains two integers `N` and `X`.\n"
            "- Second line contains `N` space-separated sorted integers."
        ),
        'output_format': 'Print two space-separated integers: `first_index last_index`.',
        'constraints': '- `1 <= N <= 2 * 10^5`\n- `-10^9 <= A[i], X <= 10^9`',
        'hints': 'Run binary search twice (or `lower_bound` and `upper_bound` - 1). Watch out for the case where `X` is absent!',
        'starter_code_cpp': (
            "#include <bits/stdc++.h>\n"
            "using namespace std;\n\n"
            "int main() {\n"
            "    ios::sync_with_stdio(false);\n"
            "    cin.tie(nullptr);\n\n"
            "    int n;\n"
            "    long long x;\n"
            "    cin >> n >> x;\n"
            "    vector<long long> a(n);\n"
            "    for (int i = 0; i < n; ++i) cin >> a[i];\n"
            "    // Write your O(log N) solution here\n"
            "    \n"
            "    return 0;\n"
            "}\n"
        ),
        'starter_code_python': (
            "import sys\n"
            "data = list(map(int, sys.stdin.read().split()))\n"
            "n, x = data[0], data[1]\n"
            "a = data[2:2+n]\n"
            "# Write your O(log N) solution here\n"
        ),
        'starter_code_java': (
            "import java.util.*;\n\n"
            "public class Main {\n"
            "    public static void main(String[] args) {\n"
            "        Scanner sc = new Scanner(System.in);\n"
            "        int n = sc.nextInt();\n"
            "        long x = sc.nextLong();\n"
            "        long[] a = new long[n];\n"
            "        for (int i = 0; i < n; i++) a[i] = sc.nextLong();\n"
            "        // Write your O(log N) solution here\n"
            "    }\n"
            "}\n"
        ),
        'starter_code_js': (
            "const fs = require('fs');\n"
            "const data = fs.readFileSync(0, 'utf8').trim().split(/\\s+/).map(Number);\n"
            "const n = data[0], x = data[1];\n"
            "const a = data.slice(2, 2 + n);\n"
            "// Write your O(log N) solution here\n"
        ),
        'testcases': [
            ('6 8\n5 7 7 8 8 10', '3 4', True, '8 appears at indices 3 and 4.'),
            ('6 6\n5 7 7 8 8 10', '-1 -1', True, '6 does not exist in the array.'),
            ('1 5\n5', '0 0', False, ''),
            ('1 3\n5', '-1 -1', False, ''),
            ('5 2\n2 2 2 2 2', '0 4', False, ''),
            ('6 10\n1 2 3 4 5 6', '-1 -1', False, ''),
            ('6 -10\n-10 -10 -5 0 3 3', '0 1', False, ''),
        ],
    },
    {
        'title': 'Split Array Largest Sum',
        'slug': 'split-array-largest-sum',
        'difficulty': 'Medium',
        'level_num': 2,
        'topic_title': 'Searching',
        'subtopic_title': 'Binary Search on Answer',
        'order': 6,
        'description': (
            "Given an integer array `A` of `N` non-negative integers and an integer `K`, "
            "split `A` into **`K` (or fewer) non-empty contiguous subarrays** such that the **largest sum** among these subarrays is **minimized**.\n\n"
            "Return that minimized largest sum."
        ),
        'input_format': (
            "- First line contains two integers `N` and `K`.\n"
            "- Second line contains `N` space-separated non-negative integers."
        ),
        'output_format': 'Print the minimum possible value of the maximum subarray sum.',
        'constraints': '- `1 <= K <= N <= 10^5`\n- `0 <= A[i] <= 10^9`',
        'hints': 'Binary search on the answer `mid` in range `[max(A), sum(A)]`. Greedily pack elements into the current subarray until adding the next element exceeds `mid`.',
        'starter_code_cpp': (
            "#include <bits/stdc++.h>\n"
            "using namespace std;\n\n"
            "int main() {\n"
            "    ios::sync_with_stdio(false);\n"
            "    cin.tie(nullptr);\n\n"
            "    int n, k;\n"
            "    cin >> n >> k;\n"
            "    vector<long long> a(n);\n"
            "    for (int i = 0; i < n; ++i) cin >> a[i];\n"
            "    // Write your Binary Search on Answer solution here\n"
            "    \n"
            "    return 0;\n"
            "}\n"
        ),
        'starter_code_python': (
            "import sys\n"
            "data = list(map(int, sys.stdin.read().split()))\n"
            "n, k = data[0], data[1]\n"
            "a = data[2:2+n]\n"
            "# Write your solution here\n"
        ),
        'starter_code_java': (
            "import java.util.*;\n\n"
            "public class Main {\n"
            "    public static void main(String[] args) {\n"
            "        Scanner sc = new Scanner(System.in);\n"
            "        int n = sc.nextInt(), k = sc.nextInt();\n"
            "        long[] a = new long[n];\n"
            "        for (int i = 0; i < n; i++) a[i] = sc.nextLong();\n"
            "        // Write your solution here\n"
            "    }\n"
            "}\n"
        ),
        'starter_code_js': (
            "const fs = require('fs');\n"
            "const data = fs.readFileSync(0, 'utf8').trim().split(/\\s+/).map(Number);\n"
            "const n = data[0], k = data[1];\n"
            "const a = data.slice(2, 2 + n);\n"
            "// Write your solution here\n"
        ),
        'testcases': [
            ('5 2\n7 2 5 10 8', '18', True, 'Split into [7, 2, 5] (sum 14) and [10, 8] (sum 18). Max is 18.'),
            ('5 2\n1 2 3 4 5', '9', True, 'Split into [1, 2, 3] (sum 6) and [4, 5] (sum 9).'),
            ('3 3\n1 4 4', '4', False, ''),
            ('4 1\n10 20 30 40', '100', False, ''),
            ('4 2\n0 0 0 0', '0', False, ''),
            ('4 2\n1000000000 1000000000 1000000000 1000000000', '2000000000', False, ''),
            ('6 3\n12 34 67 90 10 20', '113', False, ''),
        ],
    },
    {
        'title': 'Two Sum Indices',
        'slug': 'two-sum-indices',
        'difficulty': 'Easy',
        'level_num': 2,
        'topic_title': 'Hashing',
        'subtopic_title': 'Hash Table',
        'order': 7,
        'description': (
            "Given an array `A` of `N` integers and an integer `target`, find two distinct 0-based indices `i` and `j` (`i < j`) such that `A[i] + A[j] == target`.\n\n"
            "It is guaranteed that **exactly one valid pair** exists."
        ),
        'input_format': (
            "- First line contains two integers `N` and `target`.\n"
            "- Second line contains `N` space-separated integers."
        ),
        'output_format': 'Print two space-separated integers `i j` (`i < j`).',
        'constraints': '- `2 <= N <= 10^5`\n- `-10^9 <= A[i], target <= 10^9`',
        'hints': 'Store each visited value -> index in a hash map (`unordered_map` / `dict`). Before inserting `A[i]`, check if `target - A[i]` is already in the map.',
        'starter_code_cpp': (
            "#include <bits/stdc++.h>\n"
            "using namespace std;\n\n"
            "int main() {\n"
            "    ios::sync_with_stdio(false);\n"
            "    cin.tie(nullptr);\n\n"
            "    int n;\n"
            "    long long target;\n"
            "    cin >> n >> target;\n"
            "    vector<long long> a(n);\n"
            "    for (int i = 0; i < n; ++i) cin >> a[i];\n"
            "    // Write your O(N) hash table solution here\n"
            "    \n"
            "    return 0;\n"
            "}\n"
        ),
        'starter_code_python': (
            "import sys\n"
            "data = list(map(int, sys.stdin.read().split()))\n"
            "n, target = data[0], data[1]\n"
            "a = data[2:2+n]\n"
            "# Write your solution here\n"
        ),
        'starter_code_java': (
            "import java.util.*;\n\n"
            "public class Main {\n"
            "    public static void main(String[] args) {\n"
            "        Scanner sc = new Scanner(System.in);\n"
            "        int n = sc.nextInt();\n"
            "        long target = sc.nextLong();\n"
            "        long[] a = new long[n];\n"
            "        for (int i = 0; i < n; i++) a[i] = sc.nextLong();\n"
            "        // Write your solution here\n"
            "    }\n"
            "}\n"
        ),
        'starter_code_js': (
            "const fs = require('fs');\n"
            "const data = fs.readFileSync(0, 'utf8').trim().split(/\\s+/).map(Number);\n"
            "const n = data[0], target = data[1];\n"
            "const a = data.slice(2, 2 + n);\n"
            "// Write your solution here\n"
        ),
        'testcases': [
            ('4 9\n2 7 11 15', '0 1', True, 'A[0] + A[1] = 2 + 7 = 9.'),
            ('3 6\n3 2 4', '1 2', True, 'A[1] + A[2] = 2 + 4 = 6.'),
            ('2 6\n3 3', '0 1', False, ''),
            ('5 -8\n-1 -2 -3 -4 -5', '2 4', False, ''),
            ('4 0\n-3 4 3 90', '0 2', False, ''),
            ('5 1000000000\n10 20 500000000 30 500000000', '2 4', False, ''),
        ],
    },
    {
        'title': 'Valid Parentheses',
        'slug': 'valid-parentheses',
        'difficulty': 'Easy',
        'level_num': 3,
        'topic_title': 'STL',
        'subtopic_title': 'Stack',
        'order': 8,
        'description': (
            "Given a string `S` containing only the characters `'('`, `')'`, `'{'`, `'}'`, `'['`, and `']'`, "
            "determine if the input string is **valid**.\n\n"
            "A string is valid if:\n"
            "1. Open brackets are closed by the same type of brackets.\n"
            "2. Open brackets are closed in the correct order.\n"
            "3. Every close bracket has a corresponding open bracket of the same type."
        ),
        'input_format': 'A single line containing string `S`.',
        'output_format': 'Print `YES` if valid, otherwise `NO`.',
        'constraints': '- `1 <= |S| <= 10^5`',
        'hints': 'Push opening brackets onto a stack. When encountering a closing bracket, check that the stack is non-empty and the top matches.',
        'starter_code_cpp': (
            "#include <bits/stdc++.h>\n"
            "using namespace std;\n\n"
            "int main() {\n"
            "    ios::sync_with_stdio(false);\n"
            "    cin.tie(nullptr);\n\n"
            "    string s;\n"
            "    cin >> s;\n"
            "    // Print YES or NO\n"
            "    \n"
            "    return 0;\n"
            "}\n"
        ),
        'starter_code_python': (
            "s = input().strip()\n"
            "# Print YES or NO\n"
        ),
        'starter_code_java': (
            "import java.util.*;\n\n"
            "public class Main {\n"
            "    public static void main(String[] args) {\n"
            "        Scanner sc = new Scanner(System.in);\n"
            "        String s = sc.next();\n"
            "        // Print YES or NO\n"
            "    }\n"
            "}\n"
        ),
        'starter_code_js': (
            "const fs = require('fs');\n"
            "const s = fs.readFileSync(0, 'utf8').trim();\n"
            "// Print YES or NO\n"
        ),
        'testcases': [
            ('()[]{}', 'YES', True, 'Every opening bracket is matched in order.'),
            ('(]', 'NO', True, 'Mismatched bracket types.'),
            ('([{}])', 'YES', False, ''),
            ('([)]', 'NO', False, ''),
            ('(', 'NO', False, ''),
            (']', 'NO', False, ''),
            ('((()))[]{[()]}', 'YES', False, ''),
            ('{{{{}}', 'NO', False, ''),
        ],
    },
    {
        'title': 'Longest Subarray With Sum At Most K',
        'slug': 'longest-subarray-at-most-k',
        'difficulty': 'Medium',
        'level_num': 4,
        'topic_title': 'Two Pointers & Sliding Window',
        'subtopic_title': 'Sliding Window',
        'order': 9,
        'description': (
            "Given an array `A` of `N` **non-negative** integers and an integer `K`, "
            "find the **maximum length** of a contiguous subarray whose sum is less than or equal to `K`."
        ),
        'input_format': (
            "- First line contains `N` and `K`.\n"
            "- Second line contains `N` space-separated non-negative integers."
        ),
        'output_format': 'Print a single integer: the maximum valid subarray length.',
        'constraints': '- `1 <= N <= 2 * 10^5`\n- `0 <= A[i] <= 10^9`\n- `0 <= K <= 10^{14}`',
        'hints': 'Because all elements are non-negative, expanding the right pointer only increases the sum and moving the left pointer only decreases it. Use a sliding window!',
        'starter_code_cpp': (
            "#include <bits/stdc++.h>\n"
            "using namespace std;\n\n"
            "int main() {\n"
            "    ios::sync_with_stdio(false);\n"
            "    cin.tie(nullptr);\n\n"
            "    int n;\n"
            "    long long k;\n"
            "    cin >> n >> k;\n"
            "    vector<long long> a(n);\n"
            "    for (int i = 0; i < n; ++i) cin >> a[i];\n"
            "    // Write your O(N) sliding window solution here\n"
            "    \n"
            "    return 0;\n"
            "}\n"
        ),
        'starter_code_python': (
            "import sys\n"
            "data = list(map(int, sys.stdin.read().split()))\n"
            "n, k = data[0], data[1]\n"
            "a = data[2:2+n]\n"
            "# Write your O(N) sliding window solution here\n"
        ),
        'starter_code_java': (
            "import java.util.*;\n\n"
            "public class Main {\n"
            "    public static void main(String[] args) {\n"
            "        Scanner sc = new Scanner(System.in);\n"
            "        int n = sc.nextInt();\n"
            "        long k = sc.nextLong();\n"
            "        long[] a = new long[n];\n"
            "        for (int i = 0; i < n; i++) a[i] = sc.nextLong();\n"
            "        // Write your solution here\n"
            "    }\n"
            "}\n"
        ),
        'starter_code_js': (
            "const fs = require('fs');\n"
            "const data = fs.readFileSync(0, 'utf8').trim().split(/\\s+/).map(Number);\n"
            "const n = data[0], k = data[1];\n"
            "const a = data.slice(2, 2 + n);\n"
            "// Write your solution here\n"
        ),
        'testcases': [
            ('7 8\n2 1 5 1 3 2 1', '4', True, 'Subarray [1, 3, 2, 1] has sum 7 <= 8 and length 4.'),
            ('4 3\n4 5 6 7', '0', True, 'Every element exceeds 3, so maximum length is 0.'),
            ('5 0\n0 0 1 0 0', '2', False, ''),
            ('5 100\n1 2 3 4 5', '5', False, ''),
            ('6 5\n5 1 1 1 1 1', '5', False, ''),
            ('4 10000000000\n1000000000 1000000000 1000000000 1000000000', '4', False, ''),
        ],
    },
    {
        'title': 'Maximum Non-Overlapping Intervals',
        'slug': 'activity-selection',
        'difficulty': 'Medium',
        'level_num': 4,
        'topic_title': 'Greedy Algorithms',
        'subtopic_title': 'Greedy Essentials & Interval Scheduling',
        'order': 10,
        'description': (
            "You are given `N` intervals `[L_i, R_i]`. Two intervals `[L_a, R_a]` and `[L_b, R_b]` are considered **non-overlapping** if `R_a <= L_b` (or `R_b <= L_a`), meaning touching endpoints are allowed.\n\n"
            "Find the **maximum number of mutually non-overlapping intervals** you can select."
        ),
        'input_format': (
            "- First line contains `N`.\n"
            "- Next `N` lines each contain two integers `L_i` and `R_i`."
        ),
        'output_format': 'Print a single integer: the maximum number of non-overlapping intervals.',
        'constraints': '- `1 <= N <= 2 * 10^5`\n- `-10^9 <= L_i < R_i <= 10^9`',
        'hints': 'Sort the intervals by their ending coordinate `R_i` ascending, then greedily pick every interval whose start `L_i >= last_end`.',
        'starter_code_cpp': (
            "#include <bits/stdc++.h>\n"
            "using namespace std;\n\n"
            "int main() {\n"
            "    ios::sync_with_stdio(false);\n"
            "    cin.tie(nullptr);\n\n"
            "    int n;\n"
            "    cin >> n;\n"
            "    vector<pair<long long, long long>> iv(n);\n"
            "    for (int i = 0; i < n; ++i) cin >> iv[i].first >> iv[i].second;\n"
            "    // Write your greedy solution here\n"
            "    \n"
            "    return 0;\n"
            "}\n"
        ),
        'starter_code_python': (
            "import sys\n"
            "data = list(map(int, sys.stdin.read().split()))\n"
            "n = data[0]\n"
            "intervals = [(data[1 + 2*i], data[2 + 2*i]) for i in range(n)]\n"
            "# Write your greedy solution here\n"
        ),
        'starter_code_java': (
            "import java.util.*;\n\n"
            "public class Main {\n"
            "    public static void main(String[] args) {\n"
            "        Scanner sc = new Scanner(System.in);\n"
            "        int n = sc.nextInt();\n"
            "        long[][] iv = new long[n][2];\n"
            "        for (int i = 0; i < n; i++) {\n"
            "            iv[i][0] = sc.nextLong();\n"
            "            iv[i][1] = sc.nextLong();\n"
            "        }\n"
            "        // Write your greedy solution here\n"
            "    }\n"
            "}\n"
        ),
        'starter_code_js': (
            "const fs = require('fs');\n"
            "const data = fs.readFileSync(0, 'utf8').trim().split(/\\s+/).map(Number);\n"
            "const n = data[0];\n"
            "const iv = [];\n"
            "for (let i = 0; i < n; i++) iv.push([data[1 + 2*i], data[2 + 2*i]]);\n"
            "// Write your greedy solution here\n"
        ),
        'testcases': [
            ('4\n1 3\n2 4\n3 5\n0 6', '2', True, 'Pick [1, 3] and [3, 5] (touching endpoints allowed).'),
            ('3\n1 10\n2 3\n4 5', '2', True, 'Pick [2, 3] and [4, 5].'),
            ('1\n-1000000000 1000000000', '1', False, ''),
            ('4\n1 2\n1 2\n1 2\n1 2', '1', False, ''),
            ('5\n-5 -1\n-2 3\n0 2\n2 4\n4 8', '4', False, ''),
            ('5\n5 9\n1 2\n3 4\n0 6\n8 9', '3', False, ''),
        ],
    },
    {
        'title': 'Count Connected Components',
        'slug': 'connected-components-count',
        'difficulty': 'Medium',
        'level_num': 5,
        'topic_title': 'Graphs and Graph Algorithms (Basic)',
        'subtopic_title': 'Connected Components & SCCs',
        'order': 11,
        'description': (
            "Given an undirected graph with `N` vertices (numbered `1` to `N`) and `M` edges, "
            "find the total number of **connected components** in the graph."
        ),
        'input_format': (
            "- First line contains two integers `N` and `M`.\n"
            "- Next `M` lines each contain two integers `u` and `v` representing an undirected edge between `u` and `v`."
        ),
        'output_format': 'Print a single integer: the number of connected components.',
        'constraints': '- `1 <= N <= 10^5`\n- `0 <= M <= 2 * 10^5`',
        'hints': 'Run BFS or DFS from every unvisited node `1..N`; each new traversal discovers one connected component.',
        'starter_code_cpp': (
            "#include <bits/stdc++.h>\n"
            "using namespace std;\n\n"
            "int main() {\n"
            "    ios::sync_with_stdio(false);\n"
            "    cin.tie(nullptr);\n\n"
            "    int n, m;\n"
            "    cin >> n >> m;\n"
            "    vector<vector<int>> adj(n + 1);\n"
            "    for (int i = 0; i < m; ++i) {\n"
            "        int u, v;\n"
            "        cin >> u >> v;\n"
            "        adj[u].push_back(v);\n"
            "        adj[v].push_back(u);\n"
            "    }\n"
            "    // Write BFS/DFS or DSU here\n"
            "    \n"
            "    return 0;\n"
            "}\n"
        ),
        'starter_code_python': (
            "import sys\n"
            "sys.setrecursionlimit(300000)\n"
            "data = list(map(int, sys.stdin.read().split()))\n"
            "n, m = data[0], data[1]\n"
            "# Build graph and count components\n"
        ),
        'starter_code_java': (
            "import java.util.*;\n\n"
            "public class Main {\n"
            "    public static void main(String[] args) {\n"
            "        Scanner sc = new Scanner(System.in);\n"
            "        int n = sc.nextInt(), m = sc.nextInt();\n"
            "        // Write your solution here\n"
            "    }\n"
            "}\n"
        ),
        'starter_code_js': (
            "const fs = require('fs');\n"
            "const data = fs.readFileSync(0, 'utf8').trim().split(/\\s+/).map(Number);\n"
            "const n = data[0], m = data[1];\n"
            "// Write your solution here\n"
        ),
        'testcases': [
            ('5 3\n1 2\n2 3\n4 5', '2', True, 'Components are {1, 2, 3} and {4, 5}.'),
            ('4 0', '4', True, '4 isolated vertices form 4 components.'),
            ('1 0', '1', False, ''),
            ('5 4\n1 2\n2 3\n3 4\n4 5', '1', False, ''),
            ('6 4\n1 2\n2 3\n1 3\n4 5', '3', False, ''),
            ('7 2\n1 1\n2 3', '6', False, ''),
        ],
    },
    {
        'title': 'First Redundant Edge (DSU Cycle Detection)',
        'slug': 'first-cycle-edge-dsu',
        'difficulty': 'Medium',
        'level_num': 7,
        'topic_title': 'Disjoint Set Union',
        'subtopic_title': 'Complete Implementation',
        'order': 12,
        'description': (
            "You are given `N` nodes (numbered `1` to `N`) initially with no edges, and `M` undirected edges processed in order.\n\n"
            "Find the **1-based index** of the **first edge** that connects two nodes already in the same connected component (creating a cycle). "
            "If no edge creates a cycle, print `-1`."
        ),
        'input_format': (
            "- First line contains `N` and `M`.\n"
            "- Next `M` lines each contain `u` and `v`."
        ),
        'output_format': 'Print the 1-based index of the first cycle-forming edge, or `-1`.',
        'constraints': '- `2 <= N <= 10^5`\n- `1 <= M <= 2 * 10^5`',
        'hints': 'Maintain a Disjoint Set Union (DSU). For edge `i` from `1..M`, if `find(u) == find(v)`, return `i` immediately; otherwise `unite(u, v)`.',
        'starter_code_cpp': (
            "#include <bits/stdc++.h>\n"
            "using namespace std;\n\n"
            "int main() {\n"
            "    ios::sync_with_stdio(false);\n"
            "    cin.tie(nullptr);\n\n"
            "    int n, m;\n"
            "    cin >> n >> m;\n"
            "    // Process edges with DSU\n"
            "    \n"
            "    return 0;\n"
            "}\n"
        ),
        'starter_code_python': (
            "import sys\n"
            "data = list(map(int, sys.stdin.read().split()))\n"
            "n, m = data[0], data[1]\n"
            "# Process edges with DSU\n"
        ),
        'starter_code_java': (
            "import java.util.*;\n\n"
            "public class Main {\n"
            "    public static void main(String[] args) {\n"
            "        Scanner sc = new Scanner(System.in);\n"
            "        int n = sc.nextInt(), m = sc.nextInt();\n"
            "        // Process edges with DSU\n"
            "    }\n"
            "}\n"
        ),
        'starter_code_js': (
            "const fs = require('fs');\n"
            "const data = fs.readFileSync(0, 'utf8').trim().split(/\\s+/).map(Number);\n"
            "const n = data[0], m = data[1];\n"
            "// Process edges with DSU\n"
        ),
        'testcases': [
            ('4 4\n1 2\n2 3\n1 3\n3 4', '3', True, 'Edge 3 (1-3) connects nodes already connected via 1-2-3.'),
            ('4 3\n1 2\n2 3\n3 4', '-1', True, 'Forms a tree with no cycles.'),
            ('3 2\n1 2\n1 2', '2', False, ''),
            ('3 1\n2 2', '1', False, ''),
            ('5 5\n1 2\n3 4\n4 5\n2 3\n1 5', '5', False, ''),
        ],
    },
    {
        'title': 'Coin Change (Minimum Coins)',
        'slug': 'coin-change-minimum-coins',
        'difficulty': 'Medium',
        'level_num': 9,
        'topic_title': 'Dynamic Programming',
        'subtopic_title': '0/1 & Unbounded Knapsack',
        'order': 13,
        'description': (
            "You are given `N` coin denominations `c[0..N-1]` and a target integer `amount`.\n\n"
            "You have an **infinite supply** of each coin denomination. Find the **minimum number of coins** needed to make up `amount`. "
            "If it is impossible, print `-1`."
        ),
        'input_format': (
            "- First line contains `N` and `amount`.\n"
            "- Second line contains `N` space-separated coin values."
        ),
        'output_format': 'Print the minimum number of coins, or `-1`.',
        'constraints': '- `1 <= N <= 50`\n- `0 <= amount <= 10^4`\n- `1 <= c[i] <= 10^4`',
        'hints': 'Define `dp[x]` = minimum coins to form sum `x`, initialized to `INF` except `dp[0] = 0`. Transition: `dp[x] = min(dp[x], dp[x - coin] + 1)`.',
        'starter_code_cpp': (
            "#include <bits/stdc++.h>\n"
            "using namespace std;\n\n"
            "int main() {\n"
            "    ios::sync_with_stdio(false);\n"
            "    cin.tie(nullptr);\n\n"
            "    int n, amount;\n"
            "    cin >> n >> amount;\n"
            "    vector<int> coins(n);\n"
            "    for (int i = 0; i < n; ++i) cin >> coins[i];\n"
            "    // Write your DP solution here\n"
            "    \n"
            "    return 0;\n"
            "}\n"
        ),
        'starter_code_python': (
            "import sys\n"
            "data = list(map(int, sys.stdin.read().split()))\n"
            "n, amount = data[0], data[1]\n"
            "coins = data[2:2+n]\n"
            "# Write your DP solution here\n"
        ),
        'starter_code_java': (
            "import java.util.*;\n\n"
            "public class Main {\n"
            "    public static void main(String[] args) {\n"
            "        Scanner sc = new Scanner(System.in);\n"
            "        int n = sc.nextInt(), amount = sc.nextInt();\n"
            "        int[] coins = new int[n];\n"
            "        for (int i = 0; i < n; i++) coins[i] = sc.nextInt();\n"
            "        // Write your DP solution here\n"
            "    }\n"
            "}\n"
        ),
        'starter_code_js': (
            "const fs = require('fs');\n"
            "const data = fs.readFileSync(0, 'utf8').trim().split(/\\s+/).map(Number);\n"
            "const n = data[0], amount = data[1];\n"
            "const coins = data.slice(2, 2 + n);\n"
            "// Write your DP solution here\n"
        ),
        'testcases': [
            ('3 11\n1 2 5', '3', True, '11 = 5 + 5 + 1 (3 coins).'),
            ('1 3\n2', '-1', True, 'Cannot form sum 3 using only coin 2.'),
            ('1 0\n5', '0', False, ''),
            ('4 6\n1 3 4 5', '2', False, ''),
            ('3 101\n2 4 6', '-1', False, ''),
            ('3 9999\n2 5 10', '1002', False, ''),
        ],
    },
    {
        'title': 'Longest Increasing Subsequence (O(N log N))',
        'slug': 'longest-increasing-subsequence',
        'difficulty': 'Hard',
        'level_num': 9,
        'topic_title': 'Dynamic Programming',
        'subtopic_title': 'LIS',
        'order': 14,
        'description': (
            "Given an integer array `A` of size `N`, find the length of the **longest strictly increasing subsequence**.\n\n"
            "Notice that `N` can be up to `10^5`, so an `O(N^2)` solution will exceed the time limit. Implement the `O(N log N)` Patience Sorting / Binary Search approach."
        ),
        'input_format': (
            "- First line contains `N`.\n"
            "- Second line contains `N` space-separated integers."
        ),
        'output_format': 'Print a single integer: the length of the longest strictly increasing subsequence.',
        'constraints': '- `1 <= N <= 10^5`\n- `-10^9 <= A[i] <= 10^9`',
        'hints': 'Maintain `tails`, where `tails[k]` is the minimum possible tail of an increasing subsequence of length `k + 1`. Use `lower_bound` (strictly increasing!) to replace or append.',
        'starter_code_cpp': (
            "#include <bits/stdc++.h>\n"
            "using namespace std;\n\n"
            "int main() {\n"
            "    ios::sync_with_stdio(false);\n"
            "    cin.tie(nullptr);\n\n"
            "    int n;\n"
            "    cin >> n;\n"
            "    vector<int> a(n);\n"
            "    for (int i = 0; i < n; ++i) cin >> a[i];\n"
            "    // Write your O(N log N) LIS solution here\n"
            "    \n"
            "    return 0;\n"
            "}\n"
        ),
        'starter_code_python': (
            "import sys, bisect\n"
            "data = list(map(int, sys.stdin.read().split()))\n"
            "n = data[0]\n"
            "a = data[1:1+n]\n"
            "# Write your O(N log N) LIS solution here\n"
        ),
        'starter_code_java': (
            "import java.util.*;\n\n"
            "public class Main {\n"
            "    public static void main(String[] args) {\n"
            "        Scanner sc = new Scanner(System.in);\n"
            "        int n = sc.nextInt();\n"
            "        int[] a = new int[n];\n"
            "        for (int i = 0; i < n; i++) a[i] = sc.nextInt();\n"
            "        // Write your O(N log N) LIS solution here\n"
            "    }\n"
            "}\n"
        ),
        'starter_code_js': (
            "const fs = require('fs');\n"
            "const data = fs.readFileSync(0, 'utf8').trim().split(/\\s+/).map(Number);\n"
            "const n = data[0];\n"
            "const a = data.slice(1, 1 + n);\n"
            "// Write your O(N log N) LIS solution here\n"
        ),
        'testcases': [
            ('8\n10 9 2 5 3 7 101 18', '4', True, 'The LIS is [2, 3, 7, 101] (or [2, 3, 7, 18]), length 4.'),
            ('6\n0 1 0 3 2 3', '4', True, 'The LIS is [0, 1, 2, 3], length 4.'),
            ('5\n7 7 7 7 7', '1', False, ''),
            ('1\n-100', '1', False, ''),
            ('6\n6 5 4 3 2 1', '1', False, ''),
            ('7\n-10 -5 -5 -3 0 2 1', '5', False, ''),
        ],
    },
]


class Command(BaseCommand):
    help = 'Seed coding problems with module associations, sample testcases, and hidden testcases.'

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write('Seeding coding problems and testcases...')

        for pdata in PROBLEMS_DATA:
            subtopic = SubTopic.objects.filter(
                sub_topic=pdata['subtopic_title'],
                level_id=pdata['level_num'],
            ).select_related('topic', 'level').first()

            if not subtopic:
                self.stderr.write(
                    self.style.WARNING(
                        f"SubTopic '{pdata['subtopic_title']}' (level {pdata['level_num']}) not found; linking without subtopic."
                    )
                )

            problem, _ = Problem.objects.update_or_create(
                slug=pdata['slug'],
                defaults={
                    'title': pdata['title'],
                    'difficulty': pdata['difficulty'],
                    'level': subtopic.level if subtopic else None,
                    'topic': subtopic.topic if subtopic else None,
                    'subtopic': subtopic,
                    'order': pdata['order'],
                    'description': pdata['description'],
                    'input_format': pdata['input_format'],
                    'output_format': pdata['output_format'],
                    'constraints': pdata['constraints'],
                    'hints': pdata['hints'],
                    'starter_code_cpp': pdata['starter_code_cpp'],
                    'starter_code_python': pdata['starter_code_python'],
                    'starter_code_java': pdata['starter_code_java'],
                    'starter_code_js': pdata['starter_code_js'],
                    'is_published': True,
                },
            )

            # Replace testcases cleanly to stay idempotent
            problem.testcases.all().delete()
            for idx, (inp, out, is_sample, expl) in enumerate(pdata['testcases'], start=1):
                TestCase.objects.create(
                    problem=problem,
                    input_data=inp,
                    expected_output=out,
                    is_sample=is_sample,
                    explanation=expl,
                    order=idx,
                )

        self.stdout.write(self.style.SUCCESS(f'Successfully seeded {len(PROBLEMS_DATA)} coding problems with sample & hidden testcases!'))
