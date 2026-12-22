from django.core.management.base import BaseCommand
from django.db import transaction

from getting_started.models import File, Level, Link, Note, SubTopic, Topic


def ensure_level(number, title, color):
    lvl, created = Level.objects.get_or_create(
        Number=number,
        defaults={'Level_title': title, 'Color': color},
    )
    if not created:
        lvl.Level_title = title
        lvl.Color = color
        lvl.save()
    return lvl


def ensure_subtopic(level, topic_title, subtopic_title):
    topic, _ = Topic.objects.get_or_create(Topic_title=topic_title, level=level)
    sub, _ = SubTopic.objects.get_or_create(sub_topic=subtopic_title, topic=topic, level=level)
    return sub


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
    file_obj, _ = File.objects.get_or_create(
        subtopic=subtopic,
        heading=heading,
        defaults={'topic': subtopic.topic, 'level': subtopic.level},
    )
    Link.objects.filter(file=file_obj).delete()
    for i in range(0, len(link_pairs), 4):
        chunk = link_pairs[i:i + 4]
        kwargs = {'file': file_obj}
        for idx, (label, url) in enumerate(chunk, start=1):
            kwargs[f'link{idx}'] = label
            kwargs[f'url_link{idx}'] = url
        Link.objects.create(**kwargs)


class Command(BaseCommand):
    help = 'Seed CS Core SWE writeups (OS, DBMS/SQL, Computer Networks, OOD & System Design) with Mermaid diagrams.'

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write('Seeding CS Core SWE Curriculum (Levels 11-14)...')

        # =====================================================================
        # LEVEL 11: OS CORE (Operating Systems)
        # =====================================================================
        lvl_os = ensure_level(11, 'OS CORE', '00B4D8')

        sub = ensure_subtopic(lvl_os, 'Processes, Threads & Scheduling', 'Processes, Threads & Context Switching')
        upsert_note(
            sub,
            'Why Processes & Threads Exist (First Principles)',
            (
                "At the hardware level, a CPU core executes **one instruction stream at a time**. To run dozens of apps safely and concurrently, the OS introduces two abstractions:\n\n"
                "1. **Process**: An isolated unit of resource ownership—its own **virtual address space** (Text, Data, Heap, Stack), file descriptors, and Process Control Block (**PCB**).\n"
                "2. **Thread**: The smallest unit of CPU execution inside a process. Threads of the same process **share** Code, Data, Heap, and open files, while each thread keeps its own **Registers, Program Counter (PC), and Stack**.\n\n"
                "### Process State Machine & Context Switch\n"
                "Switching between processes requires saving/restoring CPU registers + switching page-table base pointer (**CR3**, flushing TLB), whereas switching threads within the same process keeps the same address space—making thread switches **10x–30x faster**.\n\n"
                "```mermaid\n"
                "stateDiagram-v2\n"
                "    [*] --> New\n"
                "    New --> Ready: Admitted by OS\n"
                "    Ready --> Running: Scheduler Dispatch\n"
                "    Running --> Ready: Time Quantum Expired\n"
                "    Running --> Waiting: I/O or Mutex Wait\n"
                "    Waiting --> Ready: I/O Completed\n"
                "    Running --> Terminated: Exit\n"
                "    Terminated --> [*]\n"
                "```\n\n"
                "### SWE Interview Takeaways\n"
                "- **IPC (Inter-Process Communication)**: Pipes, Sockets, Message Queues, Shared Memory (fastest, needs synchronization).\n"
                "- **Process vs Thread crash isolation**: A segfault in one thread kills the entire process; a process crash does not kill sibling processes (why Chrome & Nginx use multi-process/worker pools)."
            ),
            (
                "// Inspecting fork() creating a child process in C\n"
                "#include <stdio.h>\n"
                "#include <unistd.h>\n\n"
                "int main() {\n"
                "    pid_t pid = fork();\n"
                "    if (pid == 0) {\n"
                "        printf(\"Child PID: %d\\n\", getpid());\n"
                "    } else if (pid > 0) {\n"
                "        printf(\"Parent PID: %d, Child: %d\\n\", getpid(), pid);\n"
                "    }\n"
                "    return 0;\n"
                "}"
            ),
        )

        sub = ensure_subtopic(lvl_os, 'Processes, Threads & Scheduling', 'CPU Scheduling Algorithms')
        upsert_note(
            sub,
            'Throughput vs Latency & Scheduler Tradeoffs',
            (
                "A CPU scheduler decides which **Ready** thread runs next. Every scheduler balances competing goals:\n"
                "- **Turnaround Time** = `Completion - Arrival` (batch throughput metric)\n"
                "- **Waiting Time** = `Turnaround - Burst`\n"
                "- **Response Time** = `First Run - Arrival` (interactive latency metric)\n\n"
                "### Core Algorithms\n"
                "- **FCFS**: Simple queue, but suffers from the **Convoy Effect** (short tasks stuck behind one long CPU-bound task).\n"
                "- **SJF / SRTF (Preemptive)**: Provably minimizes average waiting time, but can **starve** long jobs and requires predicting burst length.\n"
                "- **Round Robin (RR)**: Gives each task a fixed time quantum `q`. Small `q` improves responsiveness; too small `q` wastes CPU in context-switch overhead.\n"
                "- **MLFQ (Multi-Level Feedback Queue)**: Used in real OSes (Windows/macOS/Linux CFS spirit)—prioritizes interactive I/O-bound tasks dynamically while preventing starvation via priority boost.\n\n"
                "```mermaid\n"
                "flowchart LR\n"
                "    A[\"New Task\"] --> Q0[\"Queue 0: High Priority (q=8ms)\"]\n"
                "    Q0 -->|\"Uses full quantum\"| Q1[\"Queue 1: Medium (q=16ms)\"]\n"
                "    Q1 -->|\"Uses full quantum\"| Q2[\"Queue 2: FCFS Batch\"]\n"
                "    Q2 -->|\"Periodic Priority Boost\"| Q0\n"
                "```"
            ),
        )

        sub = ensure_subtopic(lvl_os, 'Concurrency & Memory', 'Synchronization, Mutexes & Deadlocks')
        upsert_note(
            sub,
            'Race Conditions, Locks & Coffman Deadlock Conditions',
            (
                "When two threads execute `counter++` concurrently without synchronization, both can read `0` before either writes `1` (**lost update / race condition**). CPU hardware solves this via atomic read-modify-write instructions (**CAS / Compare-And-Swap**).\n\n"
                "### Synchronization Primitives\n"
                "- **Mutex**: Binary ownership lock—only the thread that acquired it may unlock it.\n"
                "- **Counting Semaphore**: Maintains an integer permit counter `S`; `wait()/P()` decrements, `signal()/V()` increments. Used for bounded resource pools & signaling.\n"
                "- **Condition Variable**: Lets threads sleep until a predicate becomes true without busy-waiting.\n\n"
                "### Deadlocks (4 Necessary Coffman Conditions)\n"
                "A deadlock occurs **if and only if all 4 hold simultaneously**:\n"
                "1. **Mutual Exclusion** (resource cannot be shared)\n"
                "2. **Hold and Wait** (holding one lock while waiting for another)\n"
                "3. **No Preemption** (locks cannot be forcibly taken)\n"
                "4. **Circular Wait** (`T1` waits for `T2`, `T2` waits for `T1`)\n\n"
                "**Practical SWE Fix**: Break Circular Wait via **consistent lock ordering** (always lock lower ID before higher ID)!\n\n"
                "```mermaid\n"
                "sequenceDiagram\n"
                "    participant T1 as Thread 1\n"
                "    participant L1 as Lock A\n"
                "    participant L2 as Lock B\n"
                "    participant T2 as Thread 2\n"
                "    T1->>L1: Acquire Lock A (OK)\n"
                "    T2->>L2: Acquire Lock B (OK)\n"
                "    T1->>L2: Request Lock B (Blocked!)\n"
                "    T2->>L1: Request Lock A (Blocked!)\n"
                "    Note over T1,T2: Circular Wait -> DEADLOCK\n"
                "```"
            ),
            (
                "// Deadlock-free lock acquisition in C++17 using std::scoped_lock\n"
                "#include <mutex>\n\n"
                "std::mutex mtxA, mtxB;\n\n"
                "void safeTransfer() {\n"
                "    // Acquires both mutexes using deadlock-avoidance algorithm\n"
                "    std::scoped_lock lock(mtxA, mtxB);\n"
                "    // Critical section\n"
                "}"
            ),
        )

        sub = ensure_subtopic(lvl_os, 'Concurrency & Memory', 'Virtual Memory, Paging & TLB')
        upsert_note(
            sub,
            'Address Translation, Page Faults & Thrashing',
            (
                "Why shouldn't programs use raw physical RAM addresses? Without isolation, any program could overwrite the OS kernel or another app's secrets, and physical RAM would suffer external fragmentation.\n\n"
                "**Virtual Memory** gives each process a private contiguous address space split into fixed-size **Pages** (typically 4 KB), mapped by the **MMU** (Memory Management Unit) via a **Page Table** to physical **Frames**.\n\n"
                "### Fast Address Translation Path\n"
                "Reading a page table in RAM on every instruction would cut memory speed in half. Hardware caches recent `VPN -> PFN` translations inside the **TLB (Translation Lookaside Buffer)**.\n\n"
                "```mermaid\n"
                "flowchart TD\n"
                "    VA[\"Virtual Address: VPN + Offset\"] --> TLB{\"TLB Lookup\"}\n"
                "    TLB -->|\"TLB Hit (~1ns)\"| PA[\"Physical Address: PFN + Offset\"]\n"
                "    TLB -->|\"TLB Miss\"| PT[\"Walk Page Table in RAM\"]\n"
                "    PT -->|\"Valid bit = 1\"| Update[\"Update TLB\"] --> PA\n"
                "    PT -->|\"Valid bit = 0\"| PF[\"Page Fault Trap -> OS loads page from Disk/Swap\"]\n"
                "    PF --> Update\n"
                "```\n\n"
                "### Page Replacement & Thrashing\n"
                "- **Page Replacement**: **LRU** (evict least recently used) approximates **Belady's Optimal (OPT)**; OS kernels use the **Clock (Second-Chance)** algorithm for O(1) overhead.\n"
                "- **Thrashing**: When the sum of active working sets exceeds physical RAM, the system spends more time swapping pages to disk than executing instructions—CPU utilization collapses!"
            ),
        )

        # =====================================================================
        # LEVEL 12: DBMS & SQL
        # =====================================================================
        lvl_db = ensure_level(12, 'DBMS & SQL', '2EC4B6')

        sub = ensure_subtopic(lvl_db, 'Relational Design & Storage', 'ER Modeling & Normalization (1NF–BCNF)')
        upsert_note(
            sub,
            'Eliminating Redundancy & Update Anomalies',
            (
                "Storing everything in one giant spreadsheet-like table causes **Insertion, Update, and Deletion Anomalies** (e.g., updating a department's office requires changing 500 employee rows, and deleting the last employee erases the department).\n\n"
                "**Normalization** decomposes tables cleanly using Functional Dependencies (`X -> Y`):\n"
                "- **1NF**: Atomic column values (no comma-separated lists or nested arrays), unique rows.\n"
                "- **2NF**: In 1NF + **no partial dependency** (every non-key column depends on the *entire* composite primary key).\n"
                "- **3NF**: In 2NF + **no transitive dependency** (`NonKeyA -> NonKeyB` moved to its own table).\n"
                "- **BCNF**: For every non-trivial functional dependency `X -> Y`, `X` must be a **superkey**.\n\n"
                "```mermaid\n"
                "erDiagram\n"
                "    DEPARTMENT ||--o{ EMPLOYEE : employs\n"
                "    EMPLOYEE ||--o{ ORDER : places\n"
                "    DEPARTMENT {\n"
                "        int dept_id PK\n"
                "        string dept_name\n"
                "    }\n"
                "    EMPLOYEE {\n"
                "        int emp_id PK\n"
                "        string name\n"
                "        int dept_id FK\n"
                "    }\n"
                "    ORDER {\n"
                "        int order_id PK\n"
                "        int emp_id FK\n"
                "        decimal total\n"
                "    }\n"
                "```\n\n"
                "**When to Denormalize**: Read-heavy analytics or high-QPS endpoints sometimes intentionally duplicate a field (e.g. `order_count` or `author_name`) to avoid expensive multi-way `JOIN`s."
            ),
        )

        sub = ensure_subtopic(lvl_db, 'Relational Design & Storage', 'Indexing & B+ Trees')
        upsert_note(
            sub,
            'Why B+ Trees Power Relational Databases',
            (
                "Disk/SSD reads happen in **4 KB–16 KB pages**, not single bytes. A binary search tree with 1 key per node would take ~30 random disk seeks for 1 billion rows. A **B+ Tree** stores hundreds of keys per internal node (high fan-out -> tree height ~3–4!) and keeps all row data/pointers in **linked leaf nodes** for blazing-fast range scans (`BETWEEN`, `>=`, `ORDER BY`).\n\n"
                "```mermaid\n"
                "flowchart TD\n"
                "    Root[\"Internal Node: Keys 50 | 100\"] --> L1[\"Leaf: 10, 20, 35\"]\n"
                "    Root --> L2[\"Leaf: 50, 75, 90\"]\n"
                "    Root --> L3[\"Leaf: 100, 140, 200\"]\n"
                "    L1 -->|\"Next Leaf\"| L2\n"
                "    L2 -->|\"Next Leaf\"| L3\n"
                "```\n\n"
                "### Key SWE Rules for Indexes\n"
                "- **Clustered Index**: Table rows are physically ordered by this key (1 per table, usually Primary Key). **Secondary (Non-Clustered) Index**: Stores `(indexed_col, PK)` pointing back to the clustered row.\n"
                "- **Composite Index Leftmost Prefix Rule**: An index on `(a, b, c)` speeds up `(a)`, `(a, b)`, `(a, b, c)`—but **NOT** `(b)` or `(c)` alone!\n"
                "- **Cost of Indexes**: Every `INSERT`/`UPDATE`/`DELETE` must also update all indexes on the table, slowing writes."
            ),
            (
                "-- Inspect whether a query uses a table scan vs index search\n"
                "CREATE INDEX idx_orders_customer_date ON orders(customer_id, created_at);\n"
                "EXPLAIN QUERY PLAN\n"
                "SELECT * FROM orders WHERE customer_id = 42 AND created_at >= '2026-01-01';"
            ),
        )

        sub = ensure_subtopic(lvl_db, 'Transactions & SQL Mastery', 'ACID, Isolation Levels & MVCC')
        upsert_note(
            sub,
            'Concurrency Anomalies, Isolation Levels & MVCC',
            (
                "A **Transaction** groups SQL statements into one atomic unit (**ACID**: Atomicity, Consistency, Isolation, Durability).\n\n"
                "### 3 Classic Concurrency Anomalies\n"
                "1. **Dirty Read**: Reading uncommitted changes from another transaction that later rolls back.\n"
                "2. **Non-Repeatable Read**: Reading the same row twice inside one transaction yields different values because another committed transaction updated it.\n"
                "3. **Phantom Read**: Re-running a range query returns new rows inserted by another committed transaction.\n\n"
                "### SQL Isolation Levels\n"
                "- **Read Uncommitted**: Allows all 3 anomalies.\n"
                "- **Read Committed** (Postgres default): Prevents Dirty Reads.\n"
                "- **Repeatable Read** (MySQL InnoDB default): Prevents Dirty & Non-Repeatable Reads (and Phantoms in MVCC snapshots).\n"
                "- **Serializable**: Strictest, behaves as if transactions ran one-by-one.\n\n"
                "**MVCC (Multi-Version Concurrency Control)** lets readers read a consistent snapshot of past row versions **without blocking writers**!\n\n"
                "```mermaid\n"
                "stateDiagram-v2\n"
                "    [*] --> Active : BEGIN\n"
                "    Active --> PartiallyCommitted : Execute SQL\n"
                "    PartiallyCommitted --> Committed : Write WAL + COMMIT\n"
                "    Active --> Aborted : Constraint / Timeout / ROLLBACK\n"
                "    PartiallyCommitted --> Aborted : Crash / Deadlock\n"
                "    Committed --> [*]\n"
                "    Aborted --> [*] : Undo via Rollback Segment\n"
                "```"
            ),
        )

        sub = ensure_subtopic(lvl_db, 'Transactions & SQL Mastery', 'SQL Joins, Aggregations & Window Functions')
        upsert_note(
            sub,
            'SQL Execution Order & Analytical Window Functions',
            (
                "SQL is **written** starting with `SELECT`, but **executed** by the engine in this logical order:\n"
                "`FROM / JOIN` → `WHERE` → `GROUP BY` → `HAVING` → `SELECT` → `WINDOW` → `ORDER BY` → `LIMIT`\n\n"
                "That explains why you **cannot** use a `SELECT` alias inside `WHERE`, and why `WHERE` filters *rows before grouping* while `HAVING` filters *groups after aggregation*.\n\n"
                "### Window Functions (`OVER`)\n"
                "Unlike `GROUP BY` (which collapses rows), Window Functions compute rankings/running totals **while preserving every individual row** (`ROW_NUMBER()`, `RANK()`, `DENSE_RANK()`, `SUM() OVER (PARTITION BY ... ORDER BY ...)`).\n\n"
                "```mermaid\n"
                "flowchart LR\n"
                "    FROM[\"1. FROM & JOIN\"] --> WHERE[\"2. WHERE (filter rows)\"]\n"
                "    WHERE --> GROUP[\"3. GROUP BY + Aggregates\"]\n"
                "    GROUP --> HAVING[\"4. HAVING (filter groups)\"]\n"
                "    HAVING --> SELECT[\"5. SELECT & WINDOW OVER()\"]\n"
                "    SELECT --> ORDER[\"6. ORDER BY & LIMIT\"]\n"
                "```"
            ),
            (
                "-- Top 2 highest-paid employees per department using CTE + DENSE_RANK\n"
                "WITH ranked AS (\n"
                "    SELECT\n"
                "        d.name AS department,\n"
                "        e.name AS employee,\n"
                "        e.salary,\n"
                "        DENSE_RANK() OVER (PARTITION BY e.dept_id ORDER BY e.salary DESC) AS rnk\n"
                "    FROM employees e\n"
                "    JOIN departments d ON e.dept_id = d.id\n"
                ")\n"
                "SELECT department, employee, salary\n"
                "FROM ranked\n"
                "WHERE rnk <= 2;"
            ),
        )

        # =====================================================================
        # LEVEL 13: NETWORKS (Computer Networks)
        # =====================================================================
        lvl_cn = ensure_level(13, 'NETWORKS', '3A86FF')

        sub = ensure_subtopic(lvl_cn, 'Core Protocols & Web Architecture', 'OSI / TCP-IP & Packet Encapsulation')
        upsert_note(
            sub,
            'Layered Network Architecture from First Principles',
            (
                "Sending bytes from your React app to a backend in Mumbai crosses Wi-Fi, fiber optics, routers, and switches. **Layering** lets each layer solve one responsibility without worrying about the others:\n"
                "- **L7 Application** (HTTP, DNS, SMTP): App messages\n"
                "- **L4 Transport** (TCP, UDP): Process-to-process delivery via **Ports** (e.g. `:443`, `:8000`)\n"
                "- **L3 Network** (IP, ICMP): Host-to-host routing across networks via **IP addresses**\n"
                "- **L2 Data Link** (Ethernet, Wi-Fi): Hop-to-hop frame delivery via **MAC addresses** (resolved via **ARP**)\n"
                "- **L1 Physical**: Electrical/optical/radio signals\n\n"
                "```mermaid\n"
                "flowchart LR\n"
                "    L7[\"L7 App Data (HTTP)\"] --> L4[\"L4 + TCP Header (Segment)\"]\n"
                "    L4 --> L3[\"L3 + IP Header (Packet)\"]\n"
                "    L3 --> L2[\"L2 + MAC Frame + FCS\"]\n"
                "    L2 -->|\"Physical Wire / Wi-Fi\"| R[\"Receiver Decapsulates L2 -> L3 -> L4 -> L7\"]\n"
                "```"
            ),
        )

        sub = ensure_subtopic(lvl_cn, 'Core Protocols & Web Architecture', 'TCP vs UDP, 3-Way Handshake & Congestion Control')
        upsert_note(
            sub,
            'Reliable Byte Streams, Flow Control & Congestion Control',
            (
                "**TCP** provides an ordered, lossless, congestion-aware byte stream (Web/HTTP, SSH, Databases). **UDP** sends unacknowledged datagrams with minimal header overhead (DNS, Video streaming, Gaming, QUIC).\n\n"
                "```mermaid\n"
                "sequenceDiagram\n"
                "    participant C as Client\n"
                "    participant S as Server\n"
                "    C->>S: SYN (seq = x)\n"
                "    S->>C: SYN-ACK (seq = y, ack = x + 1)\n"
                "    C->>S: ACK (ack = y + 1)\n"
                "    Note over C,S: Connection ESTABLISHED (1 RTT)\n"
                "```\n\n"
                "### Flow Control vs Congestion Control\n"
                "- **Flow Control** (Receiver protection): Receiver advertises `rwnd` (receive window) so a fast sender doesn't overflow the receiver's buffer.\n"
                "- **Congestion Control** (Network protection): Sender maintains `cwnd` using **Slow Start** (exponential growth up to `ssthresh`) → **Congestion Avoidance (AIMD)** (linear growth, multiplicative decrease on packet loss)."
            ),
        )

        sub = ensure_subtopic(lvl_cn, 'Core Protocols & Web Architecture', 'DNS, HTTP/1.1 vs HTTP/2 vs HTTP/3 & TLS 1.3')
        upsert_note(
            sub,
            'What Happens When You Type a URL in the Browser?',
            (
                "1. **DNS Resolution**: Browser cache → OS cache → Recursive Resolver → Root (`.`) → TLD (`.in`) → Authoritative NS (e.g. Cloudflare) → returns IP (`A` / `CNAME`).\n"
                "2. **TCP + TLS 1.3 Handshake**: TLS 1.3 establishes encrypted keys in **1 RTT** (versus 2 RTT in TLS 1.2) using ECDHE + server certificate verification.\n"
                "3. **HTTP Evolution**:\n"
                "   - **HTTP/1.1**: 1 request per TCP connection at a time (Head-of-Line blocking); browsers open ~6 connections per origin.\n"
                "   - **HTTP/2**: Multiplexes many streams over **1 TCP connection** + HPACK header compression (still vulnerable to TCP-level packet-loss HoL blocking).\n"
                "   - **HTTP/3 (QUIC)**: Runs over **UDP** with independent encrypted streams—packet loss on stream A no longer stalls stream B.\n\n"
                "```mermaid\n"
                "sequenceDiagram\n"
                "    participant B as Browser\n"
                "    participant DNS as DNS Resolver\n"
                "    participant S as Server\n"
                "    B->>DNS: Resolve www.recursionnitd.in\n"
                "    DNS-->>B: IP Address\n"
                "    B->>S: TCP SYN -> SYN-ACK -> ACK\n"
                "    B->>S: TLS 1.3 ClientHello + KeyShare\n"
                "    S-->>B: ServerHello + Cert + Finished\n"
                "    B->>S: GET / HTTP/2 (Encrypted)\n"
                "    S-->>B: 200 OK (HTML)\n"
                "```"
            ),
        )

        # =====================================================================
        # LEVEL 14: OOD & SYSTEM DESIGN
        # =====================================================================
        lvl_sd = ensure_level(14, 'OOD & SYSTEM DESIGN', '8338EC')

        sub = ensure_subtopic(lvl_sd, 'Object-Oriented Design & Distributed Foundations', 'OOP Pillars & SOLID Principles')
        upsert_note(
            sub,
            'Writing Maintainable, Extensible Code for LLD Interviews',
            (
                "Low-Level Design (LLD) interviews test whether your classes resist change-induced bugs.\n\n"
                "### The 5 SOLID Principles\n"
                "- **S — Single Responsibility**: A class should have one reason to change (separate persistence, pricing rules, and notifications).\n"
                "- **O — Open/Closed**: Open for extension, closed for modification (use interfaces/strategies instead of giant `if/elif` payment/discount chains).\n"
                "- **L — Liskov Substitution**: Subclasses must honor base-class contracts without breaking callers.\n"
                "- **I — Interface Segregation**: Prefer small focused interfaces over bloated god-interfaces.\n"
                "- **D — Dependency Inversion**: Depend on abstractions (`PaymentGateway` interface), inject concrete implementations (`StripeGateway`).\n\n"
                "```mermaid\n"
                "classDiagram\n"
                "    class OrderService {\n"
                "        -PaymentStrategy payment\n"
                "        +checkout(amount)\n"
                "    }\n"
                "    class PaymentStrategy {\n"
                "        <<interface>>\n"
                "        +pay(amount)\n"
                "    }\n"
                "    class UpiPayment { +pay(amount) }\n"
                "    class CardPayment { +pay(amount) }\n"
                "    OrderService --> PaymentStrategy\n"
                "    PaymentStrategy <|.. UpiPayment\n"
                "    PaymentStrategy <|.. CardPayment\n"
                "```"
            ),
            (
                "// Strategy + Dependency Inversion Example\n"
                "class PaymentStrategy:\n"
                "    def pay(self, amount: float) -> bool:\n"
                "        raise NotImplementedError\n\n"
                "class UpiPayment(PaymentStrategy):\n"
                "    def pay(self, amount: float) -> bool:\n"
                "        return True\n\n"
                "class CheckoutService:\n"
                "    def __init__(self, strategy: PaymentStrategy):\n"
                "        self.strategy = strategy\n\n"
                "    def process(self, amount: float) -> bool:\n"
                "        return self.strategy.pay(amount)"
            ),
        )

        sub = ensure_subtopic(lvl_sd, 'Object-Oriented Design & Distributed Foundations', 'Caching, Load Balancing & Rate Limiting')
        upsert_note(
            sub,
            'Core Building Blocks of Scalable Web Backends',
            (
                "### 1. Caching Patterns\n"
                "- **Cache-Aside (Lazy Loading)**: App checks Redis first; on miss, reads DB and populates Redis with a TTL.\n"
                "- **Write-Through**: App writes to Cache + DB synchronously (consistent, higher write latency).\n"
                "- **Eviction & Hazards**: **LRU** (HashMap + Doubly Linked List for O(1) `get`/`put`), **Cache Stampede** (mitigated via locking/jittered TTL).\n\n"
                "### 2. Load Balancing & Consistent Hashing\n"
                "- **L4 LB** routes on IP/Port (TCP); **L7 LB** (Nginx/ALB) inspects HTTP headers/paths and terminates TLS.\n"
                "- **Consistent Hashing** places servers and keys on a `[0, 2^32 - 1]` hash ring with virtual nodes so adding/removing a cache server only remaps `~1/N` keys.\n\n"
                "### 3. Rate Limiting\n"
                "- **Token Bucket**: Refills at rate `r`, allows bursts up to capacity `B`.\n"
                "- **Sliding Window Log / Counter**: Smooths boundary burst spikes.\n\n"
                "```mermaid\n"
                "flowchart LR\n"
                "    Client[\"Client\"] --> LB[\"L7 Load Balancer + Rate Limiter\"]\n"
                "    LB --> App1[\"API Server 1\"]\n"
                "    LB --> App2[\"API Server 2\"]\n"
                "    App1 --> Redis[\"Redis Cache\"]\n"
                "    App2 --> Redis\n"
                "    App1 --> DB[(\"Primary DB\")]\n"
                "```"
            ),
        )

        sub = ensure_subtopic(lvl_sd, 'Object-Oriented Design & Distributed Foundations', 'Database Scaling, Sharding & CAP Theorem')
        upsert_note(
            sub,
            'Read Replicas, Horizontal Sharding & CAP / PACELC',
            (
                "When a single database node hits CPU, IOPS, or storage limits:\n"
                "1. **Read Replicas (Vertical + Read Scaling)**: Writes go to Primary, asynchronously replicated to Read Replicas. Watch out for **replication lag** (read-your-own-writes consistency).\n"
                "2. **Horizontal Sharding**: Partition rows across independent DB shards by a **Shard Key** (e.g. `user_id % N` or consistent hashing). Pitfalls: cross-shard joins and hot shards (celebrity problem).\n"
                "3. **CAP Theorem**: During a network **Partition (P)**, a distributed store must choose between **Consistency (C)** (linearizable reads or error) and **Availability (A)** (every non-failing node responds, possibly stale).\n\n"
                "```mermaid\n"
                "flowchart TD\n"
                "    Router[\"Shard Router (hash of user_id)\"] --> S1[(\"Shard 1: Users A-H\")]\n"
                "    Router --> S2[(\"Shard 2: Users I-P\")]\n"
                "    Router --> S3[(\"Shard 3: Users Q-Z\")]\n"
                "    S1 -.-> R1[(\"Read Replica 1\")]\n"
                "```"
            ),
        )

        sub = ensure_subtopic(lvl_sd, 'Dev Tools & Engineering Workflows', 'Git Workflows, Branching & Recovery')
        upsert_note(
            sub,
            'The Three Trees, Safe Branching & Undoing Mistakes',
            (
                "Git models your repository around **Three Trees**: the **Working Directory**, the **Staging Index**, and the **HEAD Commit** (branch pointer).\n\n"
                "### Essential Branching & Recovery Commands\n"
                "- **Inspect changes**: `git status` shows tracked/untracked state; `git diff` compares working tree vs index.\n"
                "- **Unstage safely**: `git restore --staged <file>` removes a file from staging without losing working-tree edits.\n"
                "- **Rollback local commits**: `git reset --hard HEAD~1` moves the branch pointer back one commit and resets working files (use only on unpushed commits; use `git revert` on shared branches).\n"
                "- **Branch & merge**: `git checkout -b feature/...` isolates work; `git merge <branch>` integrates it cleanly.\n\n"
                "```mermaid\n"
                "gitGraph\n"
                "    commit id: \"init\"\n"
                "    branch feature/auth\n"
                "    commit id: \"add-auth\"\n"
                "    checkout main\n"
                "    merge feature/auth\n"
                "    commit id: \"hotfix\"\n"
                "```"
            ),
            (
                "# Inspect pending edits before staging\n"
                "git diff\n\n"
                "# Accidentally ran git add .env? Unstage without deleting:\n"
                "git restore --staged .env\n\n"
                "# Undo the last local commit completely:\n"
                "git reset --hard HEAD~1\n\n"
                "# Remove merged stale branch:\n"
                "git branch -d feature/old-branch"
            ),
        )

        self.stdout.write(self.style.SUCCESS('Successfully seeded CS Core SWE writeups with Mermaid diagrams (Levels 11-14)!'))
