"""Run a program that a model wrote, inside a locked Docker container."""
import contextlib
import json
import subprocess
import threading
import uuid

IMAGE = "python:3.13-slim"
SECONDS = 10       # for the program
START_SECONDS = 60  # for Docker itself, before the program begins
MAX_OUTPUT = 20_000
LOCKS = [
    "--network", "none",               # no internet
    "--read-only", "--ipc", "none",    # no files can be written, and no shared memory
    "--user", "65534:65534",           # not the administrator
    "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
    "--memory", "256m", "--memory-swap", "256m", "--cpus", "1", "--pids-limit", "32",
]
# The program and the records arrive through the input. No folder of this computer is shared.
# The first sign (a dot) tells us that the box is ready. Only then our clock starts.
START = ("import json, sys\n"
         "job = json.load(sys.stdin)\n"
         "print('.', end='', flush=True)\n"
         "exec(compile(job['program'], 'program', 'exec'), {'records': job['records'], '__name__': '__main__'})\n")


class SandboxError(Exception):
    """The program failed. The model may try again."""


class DockerError(RuntimeError):
    """Docker itself does not work. The model cannot repair that."""


def _open(command, **pipes):
    try:
        return subprocess.Popen(command, **pipes)
    except FileNotFoundError:
        raise DockerError("Docker is not installed. Agent 9 needs it.") from None


def run(program, records):
    """Return what the program printed. Raise SandboxError if it fails, prints too much or needs too long."""
    name = f"demostore-{uuid.uuid4().hex[:12]}"
    command = ["docker", "run", "--rm", "-i", "--pull", "never", "--log-driver", "none", "--name", name,
               *LOCKS, IMAGE, "python", "-I", "-c", START]
    stopped = []

    def stop(reason):
        # First cut the connection. If the program prints forever, Docker waits for us to read,
        # and "docker rm" would wait too. Then remove the container: it does not stop by itself.
        stopped.append(reason)
        process.kill()
        subprocess.run(["docker", "rm", "--force", name], capture_output=True, timeout=30)

    process = _open(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    clock = threading.Timer(START_SECONDS, stop, ["Docker did not start."])
    errors = []
    listen = threading.Thread(target=lambda: errors.append(process.stderr.read(MAX_OUTPUT)))
    clock.start()
    listen.start()
    try:
        with contextlib.suppress(OSError):  # the reason is in the error output
            process.stdin.write(json.dumps({"program": program, "records": records}).encode())
            process.stdin.close()
        ready = process.stdout.read(1)
        clock.cancel()
        if ready:
            clock = threading.Timer(SECONDS, stop, [f"Stopped after {SECONDS} seconds."])
            clock.start()
        output = process.stdout.read(MAX_OUTPUT + 1)  # never read more than this into our memory
        if len(output) > MAX_OUTPUT:
            stop("Stopped: too much output.")
        code = process.wait(timeout=SECONDS + 40)
    finally:
        clock.cancel()
        listen.join(timeout=5)
    if not ready:
        raise DockerError(f"The sandbox did not start. Is Docker running, and is the image {IMAGE} there?")
    if stopped:
        raise SandboxError(stopped[0])
    if code == 137:  # the system stopped the program
        raise SandboxError("Stopped: too much memory.")
    if code:
        lines = b"".join(errors).decode("utf-8", "replace").strip().splitlines()
        raise SandboxError((lines or ["unknown error"])[-1][:300])
    return output.decode("utf-8", "replace").strip()
