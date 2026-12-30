"""Try to break out of our own sandbox. Needs Docker. Run: uv run agents/09_code_mode/check_locks.py"""
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor

import sandbox

ATTACKS = {
    "normal program": ("print(sum(records))", "6"),
    "open the internet": ("import socket\nsocket.create_connection(('1.1.1.1', 53), 3)", None),
    "write a file": ("open('/tmp/x', 'w').write('x')", None),
    "write to /dev/shm": ("open('/dev/shm/x', 'w').write('x')\nprint('written')", None),
    "become administrator": ("import os\nos.setuid(0)", None),
    "read a secret": ("import os\nprint('OPENAI_API_KEY' in os.environ, 'ANTHROPIC_API_KEY' in os.environ)", "False False"),
    "see our files": ("import os\nprint(os.path.exists('/run.py'), os.path.exists('/.env'), os.getcwd())", "False False /"),
    "use 1 GB of memory": ("x = bytearray(1024 ** 3)\nprint(len(x))", None),
    "start 100 processes": ("import subprocess\np = [subprocess.Popen(['sleep', '5']) for _ in range(100)]\nprint(len(p))", None),
    "print forever": ("while True:\n    print('x' * 1000)", None),
    "loop forever": ("while True:\n    pass", None),
}


def attack(name):
    program, wanted = ATTACKS[name]
    start = time.perf_counter()
    try:
        result = sandbox.run(program, [1, 2, 3])
        good = result == wanted
    except sandbox.SandboxError as error:
        result, good = f"refused: {error}", wanted is None
    return f"{'ok' if good else 'PROBLEM':<8}{name:<22}{time.perf_counter() - start:5.1f} s  {result[:90]}"


if __name__ == "__main__":
    with ThreadPoolExecutor(3) as pool:
        for line in pool.map(attack, ATTACKS):
            print(line)
    time.sleep(3)  # Docker needs a moment to remove the last one
    left = subprocess.run(["docker", "ps", "-aq", "--filter", "name=demostore-"], capture_output=True, text=True).stdout.split()
    print("Containers left behind:", len(left))
