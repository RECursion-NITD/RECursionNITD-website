import copy
import fnmatch
import hashlib
import posixpath
import re
import shlex


def init_terminal_state(lab):
    """Create a fresh deep-copied terminal workspace state from lab.initial_state_json."""
    base = copy.deepcopy(lab.initial_state_json or {})
    base.setdefault('cwd', '/home/coder')
    base.setdefault('files', {})
    base.setdefault('dirs', ['/home', '/home/coder'])
    base.setdefault('processes', [])
    base.setdefault('sockets', [])
    base.setdefault('dns', {})
    base.setdefault('http', {})
    base.setdefault('memory', {'total_mb': 1024, 'used_mb': 412, 'free_mb': 612, 'swap_total_mb': 2048, 'swap_used_mb': 128})
    base.setdefault('history', [])
    base.setdefault('last_output', '')
    return base


def _norm_path(cwd, raw):
    if not raw or raw == '~':
        return '/home/coder'
    if raw.startswith('~/'):
        raw = '/home/coder/' + raw[2:]
    joined = raw if raw.startswith('/') else posixpath.join(cwd, raw)
    normed = posixpath.normpath(joined)
    if not normed.startswith('/'):
        normed = '/' + normed
    return normed


def _ensure_parent_dirs(state, path):
    parts = path.strip('/').split('/')
    cur = ''
    for part in parts[:-1]:
        cur += '/' + part
        if cur not in state['dirs']:
            state['dirs'].append(cur)


def _is_dir(state, path):
    return path == '/' or path in state['dirs']


def _is_file(state, path):
    return path in state['files']


def _format_mode(mode_str, is_dir=False):
    prefix = 'd' if is_dir else '-'
    m = str(mode_str or ('755' if is_dir else '644')).zfill(3)[-3:]
    out = []
    for digit in m:
        val = int(digit) if digit.isdigit() else 0
        out.append(('r' if val & 4 else '-') + ('w' if val & 2 else '-') + ('x' if val & 1 else '-'))
    return prefix + ''.join(out)


def _split_pipeline(cmd_str):
    """Split a command string on unquoted `|` pipes."""
    parts = []
    buf = []
    in_s = False
    in_d = False
    for ch in cmd_str:
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif ch == '|' and not in_s and not in_d:
            parts.append(''.join(buf).strip())
            buf = []
            continue
        buf.append(ch)
    if buf:
        parts.append(''.join(buf).strip())
    return [p for p in parts if p]


def _make_commit_hash(msg, seq):
    return hashlib.sha1(f"{seq}:{msg}".encode('utf-8')).hexdigest()[:7]


def _git_current_files(git_state):
    branch = git_state.get('head', 'main')
    commits = git_state.get('commits', {})
    head_hash = git_state.get('branches', {}).get(branch)
    if not head_hash or head_hash not in commits:
        return {}
    return copy.deepcopy(commits[head_hash].get('snapshot', {}))


def _sync_git_workdir(state):
    """Ensure state['files'] reflects the repo workdir files when git is present."""
    git_state = state.get('git')
    if not git_state:
        return
    repo_root = git_state.get('root', '/home/coder/repo')
    workdir = git_state.get('workdir', {})
    # Remove old repo files from virtual FS and write current workdir
    for p in list(state['files'].keys()):
        if p.startswith(repo_root + '/'):
            del state['files'][p]
    for rel, content in workdir.items():
        full = posixpath.join(repo_root, rel)
        _ensure_parent_dirs(state, full)
        state['files'][full] = {'content': content, 'mode': '644'}


def _handle_git(state, args):
    if not args:
        return "usage: git <command> [<args>]\nCommon commands: init, status, add, commit, branch, checkout, switch, merge, log, diff, restore, reset"

    sub = args[0]
    rest = args[1:]
    repo_root = state.get('git', {}).get('root') or state['cwd']

    if sub == 'init':
        if state.get('git') and state['git'].get('initialized'):
            return f"Reinitialized existing Git repository in {repo_root}/.git/"
        workdir = {}
        prefix = state['cwd'].rstrip('/') + '/'
        for p, meta in state['files'].items():
            if p.startswith(prefix):
                workdir[p[len(prefix):]] = meta.get('content', '')
        state['git'] = {
            'initialized': True,
            'root': state['cwd'],
            'head': 'main',
            'branches': {'main': None},
            'commits': {},
            'commit_order': [],
            'staged': {},
            'workdir': workdir,
            'merged_branches': [],
        }
        return f"Initialized empty Git repository in {state['cwd']}/.git/"

    git_state = state.get('git')
    if not git_state or not git_state.get('initialized'):
        return "fatal: not a git repository (or any of the parent directories): .git"

    # Keep git workdir in sync with any file edits in repo_root
    prefix = git_state['root'].rstrip('/') + '/'
    current_wd = {}
    for p, meta in state['files'].items():
        if p.startswith(prefix):
            current_wd[p[len(prefix):]] = meta.get('content', '')
    git_state['workdir'] = current_wd

    head_branch = git_state.get('head', 'main')
    head_snap = _git_current_files(git_state)
    staged = git_state.setdefault('staged', {})

    if sub == 'status':
        lines = [f"On branch {head_branch}"]
        if not git_state['branches'].get(head_branch):
            lines.append("\nNo commits yet\n")

        staged_changes = []
        for rel, content in staged.items():
            if rel not in head_snap:
                staged_changes.append(f"\tnew file:   {rel}")
            elif head_snap[rel] != content:
                staged_changes.append(f"\tmodified:   {rel}")

        unstaged = []
        untracked = []
        for rel, content in current_wd.items():
            base_ver = staged.get(rel, head_snap.get(rel))
            if rel not in staged and rel not in head_snap:
                untracked.append(f"\t{rel}")
            elif base_ver != content:
                unstaged.append(f"\tmodified:   {rel}")

        if staged_changes:
            lines.append("Changes to be committed:")
            lines.extend(staged_changes)
        if unstaged:
            lines.append("Changes not staged for commit:")
            lines.extend(unstaged)
        if untracked:
            lines.append("Untracked files:")
            lines.extend(untracked)
        if not staged_changes and not unstaged and not untracked:
            lines.append("nothing to commit, working tree clean")
        return '\n'.join(lines)

    if sub == 'add':
        if not rest:
            return "Nothing specified, nothing added."
        targets = list(current_wd.keys()) if ('.' in rest or '-A' in rest or '--all' in rest) else rest
        added = []
        for t in targets:
            rel = t.lstrip('./')
            if rel in current_wd:
                staged[rel] = current_wd[rel]
                added.append(rel)
            else:
                return f"fatal: pathspec '{t}' did not match any files"
        return ''

    if sub == 'commit':
        msg = ''
        if '-m' in rest:
            idx = rest.index('-m')
            if idx + 1 < len(rest):
                msg = rest[idx + 1]
        if '-am' in rest:
            idx = rest.index('-am')
            if idx + 1 < len(rest):
                msg = rest[idx + 1]
            for rel, content in current_wd.items():
                if rel in head_snap and head_snap[rel] != content:
                    staged[rel] = content
        if not msg:
            return "Aborting commit due to empty commit message. Use: git commit -m \"message\""
        if not staged:
            return f"On branch {head_branch}\nnothing to commit"

        new_snap = copy.deepcopy(head_snap)
        new_snap.update(staged)
        seq = len(git_state['commit_order']) + 1
        chash = _make_commit_hash(msg, seq)
        parent = git_state['branches'].get(head_branch)
        git_state['commits'][chash] = {
            'hash': chash,
            'message': msg,
            'parent': parent,
            'branch': head_branch,
            'snapshot': new_snap,
        }
        git_state['commit_order'].append(chash)
        git_state['branches'][head_branch] = chash
        git_state['staged'] = {}
        return f"[{head_branch} {chash}] {msg}\n {len(new_snap)} file(s) tracked"

    if sub == 'branch':
        if not rest:
            lines = []
            for b in sorted(git_state['branches'].keys()):
                prefix_b = '* ' if b == head_branch else '  '
                lines.append(f"{prefix_b}{b}")
            return '\n'.join(lines)
        if rest[0] in ('-d', '-D') and len(rest) > 1:
            bname = rest[1]
            if bname == head_branch:
                return f"error: Cannot delete branch '{bname}' checked out at '{git_state['root']}'."
            if bname not in git_state['branches']:
                return f"error: branch '{bname}' not found."
            del git_state['branches'][bname]
            return f"Deleted branch {bname}."
        bname = rest[0]
        if bname in git_state['branches']:
            return f"fatal: A branch named '{bname}' already exists."
        git_state['branches'][bname] = git_state['branches'].get(head_branch)
        return ''

    if sub in ('checkout', 'switch'):
        create_flag = any(f in rest for f in ('-b', '-c'))
        targets = [r for r in rest if r not in ('-b', '-c')]
        if not targets:
            return f"error: missing branch name for git {sub}"
        target = targets[0]
        if create_flag:
            if target in git_state['branches']:
                return f"fatal: A branch named '{target}' already exists."
            git_state['branches'][target] = git_state['branches'].get(head_branch)
            git_state['head'] = target
            return f"Switched to a new branch '{target}'"
        if target not in git_state['branches']:
            return f"error: pathspec '{target}' did not match any branch known to git"
        git_state['head'] = target
        new_snap = _git_current_files(git_state)
        git_state['workdir'] = copy.deepcopy(new_snap)
        git_state['staged'] = {}
        _sync_git_workdir(state)
        return f"Switched to branch '{target}'"

    if sub == 'merge':
        if not rest:
            return "error: specify a branch to merge"
        src_branch = rest[0]
        if src_branch not in git_state['branches']:
            return f"merge: {src_branch} - not something we can merge"
        src_hash = git_state['branches'][src_branch]
        if not src_hash:
            return "Already up to date."
        src_snap = git_state['commits'][src_hash]['snapshot']
        merged_snap = copy.deepcopy(head_snap)
        merged_snap.update(src_snap)

        seq = len(git_state['commit_order']) + 1
        msg = f"Merge branch '{src_branch}' into {head_branch}"
        chash = _make_commit_hash(msg, seq)
        git_state['commits'][chash] = {
            'hash': chash,
            'message': msg,
            'parent': git_state['branches'].get(head_branch),
            'branch': head_branch,
            'snapshot': merged_snap,
        }
        git_state['commit_order'].append(chash)
        git_state['branches'][head_branch] = chash
        git_state['workdir'] = copy.deepcopy(merged_snap)
        git_state['staged'] = {}
        if src_branch not in git_state.setdefault('merged_branches', []):
            git_state['merged_branches'].append(src_branch)
        _sync_git_workdir(state)
        return f"Merge made by the 'ort' strategy.\nMerged branch '{src_branch}' into {head_branch} ({chash})."

    if sub == 'log':
        oneline = '--oneline' in rest
        cur = git_state['branches'].get(head_branch)
        out = []
        seen = set()
        while cur and cur in git_state['commits'] and cur not in seen:
            seen.add(cur)
            c = git_state['commits'][cur]
            if oneline:
                out.append(f"{c['hash']} {c['message']}")
            else:
                out.append(f"commit {c['hash']} ({c['branch']})\n    {c['message']}\n")
            cur = c.get('parent')
        return '\n'.join(out) if out else f"fatal: your current branch '{head_branch}' does not have any commits yet"

    if sub == 'diff':
        diffs = []
        for rel, content in current_wd.items():
            old = head_snap.get(rel, '')
            if old != content:
                diffs.append(f"diff --git a/{rel} b/{rel}\n--- a/{rel}\n+++ b/{rel}\n- {old!r}\n+ {content!r}")
        return '\n'.join(diffs)

    if sub == 'restore':
        staged_only = '--staged' in rest
        targets = [r for r in rest if not r.startswith('-')]
        for t in targets:
            rel = t.lstrip('./')
            if staged_only:
                staged.pop(rel, None)
            elif rel in head_snap:
                git_state['workdir'][rel] = head_snap[rel]
                _sync_git_workdir(state)
        return ''

    if sub == 'reset':
        hard = '--hard' in rest
        cur = git_state['branches'].get(head_branch)
        if 'HEAD~1' in rest and cur and cur in git_state['commits']:
            parent = git_state['commits'][cur].get('parent')
            git_state['branches'][head_branch] = parent
            if hard:
                new_snap = _git_current_files(git_state)
                git_state['workdir'] = copy.deepcopy(new_snap)
                git_state['staged'] = {}
                _sync_git_workdir(state)
            return f"HEAD is now at {parent or 'root'}"
        git_state['staged'] = {}
        return "Unstaged changes after reset."

    return f"git: '{sub}' is not supported in this sandbox. Supported: init, status, add, commit, branch, checkout, switch, merge, log, diff, restore, reset."


def _exec_single(state, cmd_str, stdin_text=''):
    # Handle > and >> output redirection
    redirect_mode = None
    redirect_file = None
    redir_match = re.search(r'(>>?)\s*([^\s|]+)\s*$', cmd_str)
    if redir_match:
        redirect_mode = redir_match.group(1)
        redirect_file = redir_match.group(2)
        cmd_str = cmd_str[:redir_match.start()].strip()

    try:
        tokens = shlex.split(cmd_str)
    except ValueError as exc:
        return f"syntax error: {exc}"
    if not tokens:
        return ''

    cmd, args = tokens[0], tokens[1:]
    cwd = state['cwd']
    out = ''

    if cmd == 'help':
        out = (
            "Available commands:\n"
            "  Files: ls, cd, pwd, mkdir, touch, cat, head, tail, echo, cp, mv, rm, chmod, find, grep, wc, sort, uniq\n"
            "  OS:    ps, kill, free, df, whoami, uname, clear\n"
            "  Net:   dig, nslookup, ss, netstat, curl, ping\n"
            "  Git:   git (init, status, add, commit, branch, checkout, switch, merge, log, diff, restore, reset)"
        )
    elif cmd == 'clear':
        out = '__CLEAR__'
    elif cmd == 'pwd':
        out = cwd
    elif cmd == 'whoami':
        out = 'coder'
    elif cmd == 'id':
        out = 'uid=1000(coder) gid=1000(coder) groups=1000(coder)'
    elif cmd == 'uname':
        out = 'Linux recursion-lab 6.5.0-ubuntu x86_64 GNU/Linux' if '-a' in args else 'Linux'
    elif cmd == 'echo':
        out = ' '.join(args)
    elif cmd == 'cd':
        target = _norm_path(cwd, args[0] if args else '~')
        if _is_dir(state, target):
            state['cwd'] = target
            out = ''
        else:
            out = f"bash: cd: {args[0] if args else '~'}: No such file or directory"
    elif cmd == 'mkdir':
        p_flag = '-p' in args
        for t in [a for a in args if not a.startswith('-')]:
            target = _norm_path(cwd, t)
            if p_flag:
                _ensure_parent_dirs(state, target + '/x')
            if target not in state['dirs']:
                state['dirs'].append(target)
    elif cmd == 'touch':
        for t in args:
            target = _norm_path(cwd, t)
            _ensure_parent_dirs(state, target)
            if target not in state['files']:
                state['files'][target] = {'content': '', 'mode': '644'}
    elif cmd == 'ls':
        long_fmt = any('l' in a for a in args if a.startswith('-'))
        show_all = any('a' in a for a in args if a.startswith('-'))
        paths = [a for a in args if not a.startswith('-')]
        target = _norm_path(cwd, paths[0] if paths else cwd)
        if _is_file(state, target):
            meta = state['files'][target]
            out = f"{_format_mode(meta.get('mode', '644'))} 1 coder coder {len(meta.get('content', '')):>5} {posixpath.basename(target)}" if long_fmt else posixpath.basename(target)
        elif _is_dir(state, target):
            prefix = target.rstrip('/') + '/'
            entries = []
            seen = set()
            for d in state['dirs']:
                if d.startswith(prefix):
                    name = d[len(prefix):].split('/')[0]
                    if name and name not in seen:
                        seen.add(name)
                        entries.append((name, True, {'mode': '755', 'content': ''}))
            for f, meta in state['files'].items():
                if f.startswith(prefix):
                    rest_p = f[len(prefix):]
                    if '/' not in rest_p and rest_p not in seen:
                        seen.add(rest_p)
                        entries.append((rest_p, False, meta))
            if not show_all:
                entries = [e for e in entries if not e[0].startswith('.')]
            entries.sort(key=lambda x: x[0])
            if long_fmt:
                out = '\n'.join(
                    f"{_format_mode(m.get('mode'), is_d)} 1 coder coder {len(m.get('content', '')):>5} {name}"
                    for name, is_d, m in entries
                )
            else:
                out = '  '.join(name for name, _, _ in entries)
        else:
            out = f"ls: cannot access '{paths[0]}': No such file or directory"
    elif cmd == 'cat':
        if not args:
            out = stdin_text
        else:
            chunks = []
            for a in args:
                p = _norm_path(cwd, a)
                if _is_file(state, p):
                    chunks.append(state['files'][p].get('content', ''))
                else:
                    chunks.append(f"cat: {a}: No such file or directory")
            out = '\n'.join(chunks)
    elif cmd in ('head', 'tail'):
        n_lines = 10
        files = []
        i = 0
        while i < len(args):
            if args[i] == '-n' and i + 1 < len(args) and args[i + 1].isdigit():
                n_lines = int(args[i + 1])
                i += 2
            elif args[i].startswith('-') and args[i][1:].isdigit():
                n_lines = int(args[i][1:])
                i += 1
            else:
                files.append(args[i])
                i += 1
        text = stdin_text
        if files:
            p = _norm_path(cwd, files[0])
            text = state['files'][p].get('content', '') if _is_file(state, p) else f"{cmd}: cannot open '{files[0]}'"
        lines = text.splitlines()
        out = '\n'.join(lines[:n_lines] if cmd == 'head' else lines[-n_lines:])
    elif cmd == 'chmod':
        pos = [a for a in args]
        if len(pos) >= 2:
            mode_arg, target_arg = pos[0], pos[1]
            p = _norm_path(cwd, target_arg)
            if _is_file(state, p):
                if mode_arg == '+x':
                    cur_m = state['files'][p].get('mode', '644')
                    state['files'][p]['mode'] = '755' if cur_m == '644' else cur_m
                elif mode_arg.isdigit() and len(mode_arg) == 3:
                    state['files'][p]['mode'] = mode_arg
                else:
                    out = f"chmod: invalid mode: '{mode_arg}'"
            else:
                out = f"chmod: cannot access '{target_arg}': No such file or directory"
    elif cmd == 'rm':
        for t in [a for a in args if not a.startswith('-')]:
            p = _norm_path(cwd, t)
            if _is_file(state, p):
                del state['files'][p]
            elif _is_dir(state, p):
                state['dirs'] = [d for d in state['dirs'] if d != p and not d.startswith(p + '/')]
                for fp in list(state['files'].keys()):
                    if fp.startswith(p + '/'):
                        del state['files'][fp]
    elif cmd == 'cp':
        pos = [a for a in args if not a.startswith('-')]
        if len(pos) >= 2:
            src, dst = _norm_path(cwd, pos[0]), _norm_path(cwd, pos[1])
            if _is_file(state, src):
                if _is_dir(state, dst):
                    dst = posixpath.join(dst, posixpath.basename(src))
                _ensure_parent_dirs(state, dst)
                state['files'][dst] = copy.deepcopy(state['files'][src])
            else:
                out = f"cp: cannot stat '{pos[0]}': No such file or directory"
    elif cmd == 'mv':
        pos = [a for a in args if not a.startswith('-')]
        if len(pos) >= 2:
            src, dst = _norm_path(cwd, pos[0]), _norm_path(cwd, pos[1])
            if _is_file(state, src):
                if _is_dir(state, dst):
                    dst = posixpath.join(dst, posixpath.basename(src))
                _ensure_parent_dirs(state, dst)
                state['files'][dst] = state['files'].pop(src)
            else:
                out = f"mv: cannot stat '{pos[0]}': No such file or directory"
    elif cmd == 'grep':
        flags = [a for a in args if a.startswith('-')]
        pos = [a for a in args if not a.startswith('-')]
        ignore_case = any('i' in f for f in flags)
        show_num = any('n' in f for f in flags)
        count_only = any('c' in f for f in flags)
        if not pos:
            out = "Usage: grep [OPTION]... PATTERN [FILE]"
        else:
            pattern = pos[0]
            text = stdin_text
            if len(pos) >= 2:
                p = _norm_path(cwd, pos[1])
                text = state['files'][p].get('content', '') if _is_file(state, p) else ''
            rx = re.compile(pattern, re.IGNORECASE if ignore_case else 0)
            matched = []
            for idx, line in enumerate(text.splitlines(), start=1):
                if rx.search(line):
                    matched.append(f"{idx}:{line}" if show_num else line)
            out = str(len(matched)) if count_only else '\n'.join(matched)
    elif cmd == 'wc':
        flags = [a for a in args if a.startswith('-')]
        pos = [a for a in args if not a.startswith('-')]
        text = stdin_text
        if pos:
            p = _norm_path(cwd, pos[0])
            text = state['files'][p].get('content', '') if _is_file(state, p) else ''
        lines_cnt = len(text.splitlines())
        words_cnt = len(text.split())
        bytes_cnt = len(text.encode('utf-8'))
        if '-l' in flags:
            out = str(lines_cnt)
        elif '-w' in flags:
            out = str(words_cnt)
        elif '-c' in flags:
            out = str(bytes_cnt)
        else:
            out = f"{lines_cnt} {words_cnt} {bytes_cnt}"
    elif cmd == 'sort':
        lines = stdin_text.splitlines()
        if args and not args[0].startswith('-'):
            p = _norm_path(cwd, args[0])
            lines = state['files'][p].get('content', '').splitlines() if _is_file(state, p) else []
        reverse = any('r' in a for a in args if a.startswith('-'))
        numeric = any('n' in a for a in args if a.startswith('-'))
        if numeric:
            def _num_key(s):
                m = re.search(r'-?\d+', s)
                return int(m.group(0)) if m else 0
            lines.sort(key=_num_key, reverse=reverse)
        else:
            lines.sort(reverse=reverse)
        out = '\n'.join(lines)
    elif cmd == 'uniq':
        count_flag = '-c' in args
        lines = stdin_text.splitlines()
        res = []
        for line in lines:
            if res and res[-1][0] == line:
                res[-1][1] += 1
            else:
                res.append([line, 1])
        out = '\n'.join(f"{cnt:>7} {ln}" if count_flag else ln for ln, cnt in res)
    elif cmd == 'find':
        root = _norm_path(cwd, args[0] if args and not args[0].startswith('-') else cwd)
        pat = '*'
        if '-name' in args:
            idx = args.index('-name')
            if idx + 1 < len(args):
                pat = args[idx + 1]
        matches = []
        for d in sorted(state['dirs']):
            if d == root or d.startswith(root.rstrip('/') + '/'):
                if fnmatch.fnmatch(posixpath.basename(d) or '/', pat):
                    matches.append(d)
        for f in sorted(state['files'].keys()):
            if f.startswith(root.rstrip('/') + '/'):
                if fnmatch.fnmatch(posixpath.basename(f), pat):
                    matches.append(f)
        out = '\n'.join(matches)
    elif cmd == 'ps':
        procs = state.get('processes', [])
        header = "USER       PID %CPU %MEM    STAT COMMAND"
        rows = [
            f"{p.get('user', 'coder'):<10} {p['pid']:>3} {p.get('cpu', '0.0'):>4} {p.get('mem', '0.1'):>4}    {p.get('stat', 'S'):<4} {p['command']}"
            for p in procs
        ]
        out = '\n'.join([header] + rows)
    elif cmd == 'kill':
        pids = [int(a) for a in args if a.isdigit()]
        if not pids:
            out = "kill: usage: kill [-9] <pid>"
        else:
            pid = pids[0]
            procs = state.get('processes', [])
            new_procs = [p for p in procs if p['pid'] != pid]
            if len(new_procs) == len(procs):
                out = f"bash: kill: ({pid}) - No such process"
            else:
                state['processes'] = new_procs
                state.setdefault('killed_pids', []).append(pid)
                # Also remove any socket bound by that pid
                state['sockets'] = [s for s in state.get('sockets', []) if s.get('pid') != pid]
                out = f"Terminated process {pid}"
    elif cmd == 'free':
        m = state.get('memory', {})
        out = (
            "               total        used        free\n"
            f"Mem:          {m.get('total_mb', 1024):>5}M      {m.get('used_mb', 412):>5}M      {m.get('free_mb', 612):>5}M\n"
            f"Swap:         {m.get('swap_total_mb', 2048):>5}M      {m.get('swap_used_mb', 128):>5}M      {m.get('swap_total_mb', 2048) - m.get('swap_used_mb', 128):>5}M"
        )
    elif cmd == 'df':
        out = "Filesystem      Size  Used Avail Use% Mounted on\n/dev/xvda1       20G  6.4G   14G  33% /"
    elif cmd in ('ss', 'netstat'):
        sockets = state.get('sockets', [])
        header = "Netid  State   Local Address:Port   Process"
        rows = [
            f"{s.get('proto', 'tcp'):<6} {s.get('state', 'LISTEN'):<7} {s.get('addr', '0.0.0.0')}:{s['port']:<12} users:((\"{s.get('process', 'unknown')}\",pid={s.get('pid', 0)}))"
            for s in sockets
        ]
        out = '\n'.join([header] + rows)
    elif cmd in ('dig', 'nslookup'):
        dns = state.get('dns', {})
        qtype = 'A'
        domain = ''
        for a in args:
            if a.upper() in ('A', 'AAAA', 'CNAME', 'MX', 'NS', 'TXT'):
                qtype = a.upper()
            elif not a.startswith('+') and not a.startswith('@') and not a.startswith('-'):
                domain = a.rstrip('.')
        if not domain:
            out = f"Usage: {cmd} [TYPE] <domain>"
        else:
            rec_map = dns.get(domain, {})
            vals = rec_map.get(qtype) or []
            if not vals and qtype == 'A' and rec_map.get('CNAME'):
                cname_target = rec_map['CNAME'][0]
                lines = [f"{domain}.\t\t300\tIN\tCNAME\t{cname_target}."]
                target_ips = dns.get(cname_target, {}).get('A', [])
                for ip in target_ips:
                    lines.append(f"{cname_target}.\t300\tIN\tA\t{ip}")
                out = '\n'.join(lines)
            elif vals:
                out = '\n'.join(f"{domain}.\t\t300\tIN\t{qtype}\t{v}" for v in vals)
            else:
                out = f";; ->>HEADER<<- status: NXDOMAIN (no {qtype} record for {domain})"
    elif cmd == 'curl':
        include_headers = '-I' in args or '-i' in args
        head_only = '-I' in args
        urls = [a for a in args if a.startswith('http://') or a.startswith('https://')]
        if not urls:
            out = "curl: try 'curl -i https://...' with a full URL"
        else:
            url = urls[0]
            http_map = state.get('http', {})
            entry = http_map.get(url)
            if not entry:
                out = f"curl: (6) Could not resolve host or connection refused: {url}"
            else:
                status_line = f"HTTP/1.1 {entry.get('status', '200 OK')}"
                hdrs = '\n'.join(f"{k}: {v}" for k, v in entry.get('headers', {}).items())
                body = entry.get('body', '')
                if head_only:
                    out = f"{status_line}\n{hdrs}"
                elif include_headers:
                    out = f"{status_line}\n{hdrs}\n\n{body}"
                else:
                    out = body
    elif cmd == 'ping':
        hosts = [a for a in args if not a.startswith('-') and not a.isdigit()]
        host = hosts[0] if hosts else 'localhost'
        dns = state.get('dns', {})
        ip = (dns.get(host, {}).get('A') or ['127.0.0.1'])[0]
        out = f"PING {host} ({ip}) 56(84) bytes of data.\n64 bytes from {ip}: icmp_seq=1 ttl=64 time=1.42 ms\n--- {host} ping statistics ---\n1 packets transmitted, 1 received, 0% packet loss"
    elif cmd == 'git':
        out = _handle_git(state, args)
    else:
        out = f"bash: {cmd}: command not found (type 'help' for supported sandbox commands)"

    if redirect_mode and redirect_file:
        target = _norm_path(cwd, redirect_file)
        _ensure_parent_dirs(state, target)
        if redirect_mode == '>>' and _is_file(state, target):
            prev = state['files'][target].get('content', '')
            new_content = (prev.rstrip('\n') + '\n' + out) if prev else out
            state['files'][target]['content'] = new_content
        else:
            mode = state['files'].get(target, {}).get('mode', '644')
            state['files'][target] = {'content': out, 'mode': mode}
        return ''

    return out


def run_terminal_command(state, raw_command):
    """Execute a command (supporting `|` pipes and `&&` chaining) and update state."""
    cmd_str = (raw_command or '').strip()
    if not cmd_str:
        return {'output': '', 'cwd': state['cwd'], 'cleared': False}

    state.setdefault('history', []).append(cmd_str)
    state['history'] = state['history'][-50:]

    outputs = []
    cleared = False
    for segment in cmd_str.split('&&'):
        segment = segment.strip()
        if not segment:
            continue
        pipe_parts = _split_pipeline(segment)
        pipe_data = ''
        for part in pipe_parts:
            pipe_data = _exec_single(state, part, stdin_text=pipe_data)
            if pipe_data == '__CLEAR__':
                cleared = True
                pipe_data = ''
        if pipe_data:
            outputs.append(pipe_data)

    final_output = '\n'.join(outputs)
    state['last_output'] = final_output
    return {
        'output': final_output,
        'cwd': state['cwd'],
        'cleared': cleared,
    }


def validate_terminal_task(state, task):
    """Validate declarative task rules against the current sandbox state."""
    rule = task.validation_rule or {}
    history = state.get('history', [])
    last_out = state.get('last_output', '')

    if 'file_exists' in rule:
        p = rule['file_exists']
        if not _is_file(state, p):
            return {'passed': False, 'message': f"Expected file `{p}` does not exist yet."}

    if 'file_contains' in rule:
        fc = rule['file_contains']
        p = fc['path']
        sub = fc['substring']
        if not _is_file(state, p):
            return {'passed': False, 'message': f"File `{p}` not found."}
        if sub not in state['files'][p].get('content', ''):
            return {'passed': False, 'message': f"File `{p}` does not contain expected `{sub}`."}

    if 'file_mode' in rule:
        fm = rule['file_mode']
        p = fm['path']
        expected_mode = str(fm['mode'])
        if not _is_file(state, p):
            return {'passed': False, 'message': f"File `{p}` not found."}
        actual = str(state['files'][p].get('mode', '644'))
        if actual != expected_mode:
            return {'passed': False, 'message': f"Expected permissions `{expected_mode}` on `{p}`, got `{actual}`."}

    if 'cwd_equals' in rule:
        if state.get('cwd') != rule['cwd_equals']:
            return {'passed': False, 'message': f"Current directory should be `{rule['cwd_equals']}`."}

    if 'process_killed' in rule:
        target_pid = rule['process_killed']
        alive_pids = [p['pid'] for p in state.get('processes', [])]
        if target_pid in alive_pids:
            return {'passed': False, 'message': f"Process PID {target_pid} is still running! Terminate it."}

    if 'command_history_regex' in rule:
        pat = rule['command_history_regex']
        if not any(re.search(pat, h) for h in history):
            return {'passed': False, 'message': f"Run a command matching `{pat}` to complete this step."}

    if 'last_output_contains' in rule:
        req = rule['last_output_contains']
        items = [req] if isinstance(req, str) else req
        for item in items:
            if item not in last_out:
                return {'passed': False, 'message': f"Run the diagnostic command so terminal output shows `{item}`."}

    # Git-specific validations
    git_state = state.get('git', {})
    if rule.get('git_initialized'):
        if not git_state.get('initialized'):
            return {'passed': False, 'message': "Initialize a git repository first (`git init`)."}

    if 'git_branch_exists' in rule:
        b = rule['git_branch_exists']
        if b not in git_state.get('branches', {}):
            return {'passed': False, 'message': f"Branch `{b}` does not exist yet."}

    if 'git_current_branch' in rule:
        b = rule['git_current_branch']
        if git_state.get('head') != b:
            return {'passed': False, 'message': f"Switch to branch `{b}` (currently on `{git_state.get('head')}`)."}

    if 'git_min_commits' in rule:
        needed = int(rule['git_min_commits'])
        count = len(git_state.get('commit_order', []))
        if count < needed:
            return {'passed': False, 'message': f"Expected at least {needed} commit(s), currently {count}."}

    if 'git_merged_branch' in rule:
        b = rule['git_merged_branch']
        if b not in git_state.get('merged_branches', []):
            return {'passed': False, 'message': f"Branch `{b}` has not been merged yet."}

    if rule.get('git_clean_working_tree'):
        head_snap = _git_current_files(git_state)
        if git_state.get('staged') or git_state.get('workdir') != head_snap:
            return {'passed': False, 'message': "Working tree still has uncommitted or unstaged changes."}

    return {'passed': True, 'message': 'Task verified! Great job.'}
