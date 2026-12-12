import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

MAX_CODE_BYTES = 65536
MAX_OUTPUT_CHARS = 65536
COMPILE_TIMEOUT_SEC = 12
TOTAL_SUBMIT_BUDGET_SEC = 20.0
MAX_GENERATED_CASES = 30
GENERATOR_TIMEOUT_SEC = 15.0
TOTAL_GENERATE_BUDGET_SEC = 25.0

LANGUAGE_LABELS = {
    'cpp': 'C++ (G++ 17)',
    'python': 'Python 3',
    'java': 'Java',
    'javascript': 'JavaScript (Node.js)',
}


def get_supported_languages():
    """Return list of languages whose compiler/runtime is available on the host."""
    available = []
    if shutil.which('g++'):
        available.append({'id': 'cpp', 'label': LANGUAGE_LABELS['cpp']})
    if sys.executable:
        available.append({'id': 'python', 'label': LANGUAGE_LABELS['python']})
    if shutil.which('javac') and shutil.which('java'):
        available.append({'id': 'java', 'label': LANGUAGE_LABELS['java']})
    if shutil.which('node'):
        available.append({'id': 'javascript', 'label': LANGUAGE_LABELS['javascript']})
    return available


def is_language_available(language):
    return any(item['id'] == language for item in get_supported_languages())


def normalize_output(text):
    """Normalize stdout for competitive programming comparison."""
    if text is None:
        return ''
    lines = [line.rstrip() for line in text.replace('\r\n', '\n').split('\n')]
    while lines and lines[-1] == '':
        lines.pop()
    return '\n'.join(lines)


def _truncate(text, limit=MAX_OUTPUT_CHARS):
    if not text:
        return ''
    if len(text) <= limit:
        return text
    return text[:limit] + '\n... [output truncated]'


def _prepare_program(language, code, workdir):
    """
    Write source file and compile if needed.
    Returns (run_cmd_list, compile_error_str_or_None).
    """
    env = {
        'PATH': os.environ.get('PATH', ''),
        'SYSTEMROOT': os.environ.get('SYSTEMROOT', ''),
        'TEMP': workdir,
        'TMP': workdir,
    }

    if language == 'cpp':
        gpp = shutil.which('g++')
        if not gpp:
            return None, 'g++ compiler is not installed on the server.'
        src = os.path.join(workdir, 'main.cpp')
        exe = os.path.join(workdir, 'main.exe' if os.name == 'nt' else 'main')
        with open(src, 'w', encoding='utf-8') as f:
            f.write(code)
        try:
            proc = subprocess.run(
                [gpp, '-std=c++17', '-O2', src, '-o', exe],
                cwd=workdir,
                capture_output=True,
                text=True,
                timeout=COMPILE_TIMEOUT_SEC,
                env=env,
            )
        except subprocess.TimeoutExpired:
            return None, 'Compilation timed out.'
        if proc.returncode != 0:
            return None, _truncate(proc.stderr or proc.stdout or 'Compilation failed.')
        return [exe], None

    if language == 'python':
        src = os.path.join(workdir, 'main.py')
        with open(src, 'w', encoding='utf-8') as f:
            f.write(code)
        return [sys.executable, '-I', src], None

    if language == 'javascript':
        node = shutil.which('node')
        if not node:
            return None, 'Node.js runtime is not installed on the server.'
        src = os.path.join(workdir, 'main.js')
        with open(src, 'w', encoding='utf-8') as f:
            f.write(code)
        return [node, src], None

    if language == 'java':
        javac = shutil.which('javac')
        java = shutil.which('java')
        if not javac or not java:
            return None, 'Java JDK is not installed on the server.'
        match = re.search(r'public\s+class\s+([A-Za-z_][A-Za-z0-9_]*)', code)
        class_name = match.group(1) if match else 'Main'
        src = os.path.join(workdir, f'{class_name}.java')
        with open(src, 'w', encoding='utf-8') as f:
            f.write(code)
        try:
            proc = subprocess.run(
                [javac, src],
                cwd=workdir,
                capture_output=True,
                text=True,
                timeout=COMPILE_TIMEOUT_SEC,
                env=env,
            )
        except subprocess.TimeoutExpired:
            return None, 'Compilation timed out.'
        if proc.returncode != 0:
            return None, _truncate(proc.stderr or proc.stdout or 'Compilation failed.')
        return [java, '-Xmx256m', '-cp', workdir, class_name], None

    return None, f'Unsupported language: {language}'


def _run_single(cmd, stdin_data, workdir, timeout_sec):
    """Execute compiled/interpreted program once with stdin_data."""
    env = {
        'PATH': os.environ.get('PATH', ''),
        'SYSTEMROOT': os.environ.get('SYSTEMROOT', ''),
        'TEMP': workdir,
        'TMP': workdir,
    }
    start = time.perf_counter()
    try:
        proc = subprocess.run(
            cmd,
            input=stdin_data or '',
            cwd=workdir,
            capture_output=True,
            text=True,
            timeout=timeout_sec,
            env=env,
        )
        elapsed_ms = int((time.perf_counter() - start) * 1000)
        stdout = _truncate(proc.stdout)
        stderr = _truncate(proc.stderr)
        if proc.returncode != 0:
            return {
                'status': 'Runtime Error',
                'stdout': stdout,
                'stderr': stderr or f'Process exited with code {proc.returncode}',
                'runtime_ms': elapsed_ms,
            }
        return {
            'status': 'OK',
            'stdout': stdout,
            'stderr': stderr,
            'runtime_ms': elapsed_ms,
        }
    except subprocess.TimeoutExpired:
        elapsed_ms = int((time.perf_counter() - start) * 1000)
        return {
            'status': 'Time Limit Exceeded',
            'stdout': '',
            'stderr': f'Time limit exceeded ({int(timeout_sec * 1000)} ms)',
            'runtime_ms': elapsed_ms,
        }
    except Exception as exc:
        elapsed_ms = int((time.perf_counter() - start) * 1000)
        return {
            'status': 'Runtime Error',
            'stdout': '',
            'stderr': str(exc),
            'runtime_ms': elapsed_ms,
        }


def evaluate_code(problem, language, code, mode='run', custom_input=None):
    """
    Compile and evaluate `code` against `problem`'s testcases.
    - mode='run': evaluates sample testcases (or custom_input if provided).
    - mode='submit': evaluates all testcases (sample + hidden). Hidden testcase
      inputs and expected outputs are never exposed in the returned dictionary.
    """
    if language not in LANGUAGE_LABELS:
        raise ValueError(f'Unsupported language: {language}')
    if not code or not code.strip():
        raise ValueError('Source code cannot be empty.')
    if len(code.encode('utf-8')) > MAX_CODE_BYTES:
        raise ValueError('Source code exceeds maximum allowed size (64 KB).')
    if custom_input is not None and len(custom_input.encode('utf-8')) > MAX_CODE_BYTES:
        raise ValueError('Custom input exceeds maximum allowed size (64 KB).')
    if not is_language_available(language):
        raise ValueError(f'{LANGUAGE_LABELS[language]} runtime is not available on this server.')

    timeout_sec = max(0.5, min((problem.time_limit_ms or 2000) / 1000.0, 10.0))

    if mode == 'run' and custom_input is not None:
        total_cases = 1
    elif mode == 'run':
        testcases = list(problem.testcases.filter(is_sample=True).order_by('order', 'id'))
        total_cases = len(testcases)
    else:
        testcases = list(problem.testcases.all().order_by('-is_sample', 'order', 'id'))
        total_cases = len(testcases)

    workdir = tempfile.mkdtemp(prefix='rec_judge_')
    try:
        cmd, compile_err = _prepare_program(language, code, workdir)
        if compile_err is not None:
            return {
                'mode': mode,
                'status': 'Compilation Error',
                'passed_testcases': 0,
                'total_testcases': total_cases,
                'runtime_ms': 0,
                'compile_error': compile_err,
                'results': [],
            }

        if mode == 'run' and custom_input is not None:
            exec_res = _run_single(cmd, custom_input, workdir, timeout_sec)
            verdict = 'Executed' if exec_res['status'] == 'OK' else exec_res['status']
            return {
                'mode': 'custom',
                'status': verdict,
                'passed_testcases': 1 if exec_res['status'] == 'OK' else 0,
                'total_testcases': 1,
                'runtime_ms': exec_res['runtime_ms'],
                'compile_error': '',
                'results': [
                    {
                        'testcase_number': 1,
                        'is_sample': True,
                        'is_custom': True,
                        'input': custom_input,
                        'expected_output': None,
                        'actual_output': exec_res['stdout'],
                        'stderr': exec_res['stderr'],
                        'status': verdict,
                        'passed': exec_res['status'] == 'OK',
                        'runtime_ms': exec_res['runtime_ms'],
                    }
                ],
            }

        results = []
        passed_count = 0
        max_runtime = 0
        overall_status = 'Accepted'
        budget_start = time.perf_counter()

        for idx, tc in enumerate(testcases, start=1):
            if (time.perf_counter() - budget_start) > TOTAL_SUBMIT_BUDGET_SEC:
                if overall_status == 'Accepted':
                    overall_status = 'Time Limit Exceeded'
                results.append({
                    'testcase_number': idx,
                    'is_sample': tc.is_sample,
                    'status': 'Time Limit Exceeded',
                    'passed': False,
                    'runtime_ms': int(timeout_sec * 1000),
                })
                continue

            exec_res = _run_single(cmd, tc.input_data, workdir, timeout_sec)
            max_runtime = max(max_runtime, exec_res['runtime_ms'])

            if exec_res['status'] == 'OK':
                actual_norm = normalize_output(exec_res['stdout'])
                expected_norm = normalize_output(tc.expected_output)
                is_pass = (actual_norm == expected_norm)
                tc_status = 'Accepted' if is_pass else 'Wrong Answer'
            else:
                is_pass = False
                tc_status = exec_res['status']

            if is_pass:
                passed_count += 1
            elif overall_status == 'Accepted':
                overall_status = tc_status

            entry = {
                'testcase_number': idx,
                'is_sample': tc.is_sample,
                'status': tc_status,
                'passed': is_pass,
                'runtime_ms': exec_res['runtime_ms'],
            }

            if tc.is_sample:
                entry.update({
                    'id': tc.id,
                    'input': tc.input_data,
                    'expected_output': tc.expected_output,
                    'actual_output': exec_res['stdout'],
                    'stderr': exec_res['stderr'],
                    'explanation': tc.explanation,
                })

            results.append(entry)

        if total_cases == 0:
            overall_status = 'Accepted'

        return {
            'mode': mode,
            'status': overall_status,
            'passed_testcases': passed_count,
            'total_testcases': total_cases,
            'runtime_ms': max_runtime,
            'compile_error': '',
            'results': results,
        }
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


_GENERATOR_DRIVER = """
import ast
import contextlib
import inspect
import io
import json
import sys
import traceback

gen_path = sys.argv[1]
out_path = sys.argv[2]
count = int(sys.argv[3])

with open(gen_path, 'r', encoding='utf-8') as f:
    source = f.read()

try:
    tree = ast.parse(source, filename='generator.py')
except SyntaxError as exc:
    traceback.print_exc()
    sys.exit(1)

has_generate_fn = any(
    isinstance(node, ast.FunctionDef) and node.name == 'generate'
    for node in tree.body
)

compiled = compile(tree, 'generator.py', 'exec')
generated = []

if has_generate_fn:
    ns = {'__name__': 'generator', '__file__': gen_path}
    exec(compiled, ns)
    fn = ns.get('generate')
    if not callable(fn):
        sys.stderr.write('`generate` must be a callable function.\\n')
        sys.exit(1)
    sig = inspect.signature(fn)
    accepts_arg = any(
        p.kind in (
            inspect.Parameter.POSITIONAL_ONLY,
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
            inspect.Parameter.VAR_POSITIONAL,
        )
        for p in sig.parameters.values()
    )
    for idx in range(1, count + 1):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            ret = fn(idx) if accepts_arg else fn()
        text = buf.getvalue()
        if not text and ret is not None:
            text = str(ret)
        generated.append(text)
else:
    for idx in range(1, count + 1):
        sys.argv = ['generator.py', str(idx)]
        buf = io.StringIO()
        ns = {'__name__': '__main__', '__file__': gen_path, 'CASE_INDEX': idx}
        with contextlib.redirect_stdout(buf):
            exec(compiled, ns)
        generated.append(buf.getvalue())

with open(out_path, 'w', encoding='utf-8') as f:
    json.dump(generated, f)
"""


def _run_python_generator(generator_code, count):
    """Execute a Python testcase generator script `count` times to collect inputs."""
    import json

    workdir = tempfile.mkdtemp(prefix='rec_gen_')
    try:
        driver_path = os.path.join(workdir, '_driver.py')
        gen_path = os.path.join(workdir, 'generator.py')
        out_path = os.path.join(workdir, '_inputs.json')
        with open(driver_path, 'w', encoding='utf-8') as f:
            f.write(_GENERATOR_DRIVER)
        with open(gen_path, 'w', encoding='utf-8') as f:
            f.write(generator_code)

        env = {
            'PATH': os.environ.get('PATH', ''),
            'SYSTEMROOT': os.environ.get('SYSTEMROOT', ''),
            'TEMP': workdir,
            'TMP': workdir,
        }
        try:
            proc = subprocess.run(
                [sys.executable, '-I', driver_path, gen_path, out_path, str(count)],
                cwd=workdir,
                capture_output=True,
                text=True,
                timeout=GENERATOR_TIMEOUT_SEC,
                env=env,
            )
        except subprocess.TimeoutExpired:
            return None, f'Generator script timed out after {int(GENERATOR_TIMEOUT_SEC)}s.'

        if proc.returncode != 0:
            return None, _truncate(proc.stderr or proc.stdout or 'Generator script failed.')

        if not os.path.exists(out_path):
            return None, 'Generator script did not produce testcase outputs.'

        with open(out_path, 'r', encoding='utf-8') as f:
            inputs = json.load(f)

        cleaned = []
        for idx, item in enumerate(inputs, start=1):
            text = item if isinstance(item, str) else str(item)
            if len(text.encode('utf-8')) > MAX_CODE_BYTES:
                return None, f'Generated input #{idx} exceeds 64 KB limit.'
            cleaned.append(text)

        if not any(item.strip() for item in cleaned):
            return None, 'Generator script produced empty test inputs. Make sure it prints or returns testcase input.'

        return cleaned, None
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


def generate_testcases_with_solution(
    solution_language,
    solution_code,
    generator_code='',
    count=5,
    inputs=None,
    time_limit_ms=2000,
):
    """
    Generate hidden testcase inputs (via a Python generator script or explicit
    batch input list) and execute the admin's reference solution code against them
    to produce expected outputs automatically.
    """
    if solution_language not in LANGUAGE_LABELS:
        raise ValueError(f'Unsupported language: {solution_language}')
    if not solution_code or not solution_code.strip():
        raise ValueError('Reference solution code cannot be empty.')
    if len(solution_code.encode('utf-8')) > MAX_CODE_BYTES:
        raise ValueError('Reference solution code exceeds maximum allowed size (64 KB).')
    if not is_language_available(solution_language):
        raise ValueError(f'{LANGUAGE_LABELS[solution_language]} runtime is not available on this server.')

    has_inputs = bool(inputs)
    has_generator = bool(generator_code and generator_code.strip())
    if not has_inputs and not has_generator:
        raise ValueError('Provide either a Python generator script or at least one batch input.')

    if has_inputs:
        if len(inputs) > MAX_GENERATED_CASES:
            raise ValueError(f'At most {MAX_GENERATED_CASES} testcases can be generated per batch.')
        for idx, inp in enumerate(inputs, start=1):
            if len((inp or '').encode('utf-8')) > MAX_CODE_BYTES:
                raise ValueError(f'Batch input #{idx} exceeds 64 KB limit.')
        resolved_inputs = list(inputs)
    else:
        if len(generator_code.encode('utf-8')) > MAX_CODE_BYTES:
            raise ValueError('Generator script exceeds maximum allowed size (64 KB).')
        case_count = max(1, min(int(count or 5), MAX_GENERATED_CASES))
        resolved_inputs, gen_err = _run_python_generator(generator_code, case_count)
        if gen_err is not None:
            return {
                'status': 'Generator Error',
                'generator_error': gen_err,
                'compile_error': '',
                'generated_count': 0,
                'total_cases': 0,
                'all_ok': False,
                'runtime_ms': 0,
                'results': [],
            }

    timeout_sec = max(0.5, min((time_limit_ms or 2000) / 1000.0, 10.0))
    workdir = tempfile.mkdtemp(prefix='rec_sol_gen_')
    try:
        cmd, compile_err = _prepare_program(solution_language, solution_code, workdir)
        if compile_err is not None:
            return {
                'status': 'Compilation Error',
                'generator_error': '',
                'compile_error': compile_err,
                'generated_count': 0,
                'total_cases': len(resolved_inputs),
                'all_ok': False,
                'runtime_ms': 0,
                'results': [],
            }

        results = []
        max_runtime = 0
        ok_count = 0
        budget_start = time.perf_counter()

        for idx, inp in enumerate(resolved_inputs, start=1):
            if (time.perf_counter() - budget_start) > TOTAL_GENERATE_BUDGET_SEC:
                results.append({
                    'testcase_number': idx,
                    'input_data': inp,
                    'expected_output': '',
                    'status': 'Time Limit Exceeded',
                    'runtime_ms': int(timeout_sec * 1000),
                    'stderr': 'Total generation time budget exceeded.',
                })
                continue

            exec_res = _run_single(cmd, inp, workdir, timeout_sec)
            max_runtime = max(max_runtime, exec_res['runtime_ms'])
            if exec_res['status'] == 'OK':
                ok_count += 1
            results.append({
                'testcase_number': idx,
                'input_data': inp,
                'expected_output': exec_res['stdout'],
                'status': exec_res['status'],
                'runtime_ms': exec_res['runtime_ms'],
                'stderr': exec_res['stderr'],
            })

        all_ok = ok_count == len(results)
        return {
            'status': 'Generated' if all_ok else 'Partial Failure',
            'generator_error': '',
            'compile_error': '',
            'generated_count': ok_count,
            'total_cases': len(results),
            'all_ok': all_ok,
            'runtime_ms': max_runtime,
            'results': results,
        }
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
