"""Serial low-priority command runner with RSS/pressure guard. No new package.

Usage: python low-memory.py REPORT COMMAND [ARG ...]
Only terminates the launched job’s descendants. Never closes user applications.
"""

import fcntl
import json
import os
from pathlib import Path
import signal
import resource
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]


def pressure():
    result = subprocess.run(
        ["sysctl", "-n", "kern.memorystatus_vm_pressure_level"],
        capture_output=True,
        text=True,
    )
    return int(result.stdout.strip()) if result.returncode == 0 else None


def headroom():
    result = subprocess.run(["memory_pressure", "-Q"], capture_output=True, text=True)
    match = re.search(r"System-wide memory free percentage: (\d+)%", result.stdout)
    return int(match[1]) if result.returncode == 0 and match else None


def safe_memory(level, free, floor=35):
    # Warning can coexist with substantial reclaimable memory on macOS. Keep a
    # selected headroom floor as well as rejecting critical pressure.
    return level in (1, 2) and free is not None and free >= floor


def memory_policy(profile):
    profiles = {
        "conservative": (524288, 35, 192),
        "moderate": (1048576, 20, 256),
    }
    if profile not in profiles:
        raise ValueError("Choose conservative or moderate memory profile.")
    return profiles[profile]


def process_tree(pid):
    rows = subprocess.check_output(
        ["ps", "-Ao", "pid=,ppid=,rss="], text=True
    ).splitlines()
    values = [tuple(map(int, row.split())) for row in rows if row.strip()]
    owned = {pid}
    for _ in range(20):
        expanded = owned | {child for child, parent, _ in values if parent in owned}
        if expanded == owned:
            break
        owned = expanded
    return owned, sum(rss for child, _, rss in values if child in owned)


def local_db_rss():
    path = ROOT / ".local/postgres/data/postmaster.pid"
    if not path.exists():
        return 0
    try:
        pid = int(path.read_text().splitlines()[0])
        command = subprocess.check_output(
            ["ps", "-p", str(pid), "-o", "comm="], text=True
        ).strip()
        if command != str(ROOT / ".local/postgres/runtime/bin/postgres"):
            return 0
        return process_tree(pid)[1]
    except (OSError, ValueError, IndexError, subprocess.CalledProcessError):
        return 0


def stop_owned_tree(child):
    # Browser subprocesses may create their own process groups. Capture only this
    # job's descendants before terminating the parent; never match by app name.
    owned, _ = process_tree(child.pid)
    for pid in sorted(owned, reverse=True):
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    try:
        child.wait(timeout=4)
    except subprocess.TimeoutExpired:
        for pid in sorted(owned, reverse=True):
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass


def main():
    profile = os.environ.get("SUPPORTLOOP_MEMORY_PROFILE", "conservative")
    rss_limit, free_floor, node_heap = memory_policy(profile)
    report = Path(sys.argv[1])
    command = sys.argv[2:]
    if not command:
        raise SystemExit("Specify a command")
    report.parent.mkdir(parents=True, exist_ok=True)
    lock_path = ROOT / ".local/low-memory.lock"
    with lock_path.open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit("Another guarded job is running. Run checks serially.")
        initial = pressure()
        initial_free = headroom()
        result = {
            "command": Path(command[0]).name,
            "profile": profile,
            "mode": f"serial; nice 15; one worker; Node old heap {node_heap} MiB",
            "limit_rss_kib": rss_limit,
            "initial_pressure": initial,
            "initial_headroom_percent": initial_free,
            "minimum_headroom_percent": initial_free,
            "headroom_floor_percent": free_floor,
            "peak_pressure": initial,
            "peak_process_tree_rss_kib": 0,
            "rss_scope": "sampled child tree plus this repository local DB; excludes compressed memory and user applications",
            "guard": None,
        }
        if not safe_memory(initial, initial_free, free_floor):
            result["guard"] = (
                "Insufficient verified memory headroom; heavy command not started."
            )
            report.write_text(json.dumps(result, indent=2) + "\n")
            print(result["guard"], flush=True)
            return 75
        env = dict(os.environ)
        env.update(
            NODE_OPTIONS=f"--max-old-space-size={node_heap} --v8-pool-size=1",
            UV_THREADPOOL_SIZE="1",
            OMP_NUM_THREADS="1",
            OPENBLAS_NUM_THREADS="1",
            VECLIB_MAXIMUM_THREADS="1",
            RAYON_NUM_THREADS="1",
            GOMAXPROCS="1",
        )
        start = time.monotonic()
        child = subprocess.Popen(
            ["nice", "-n", "15", *command], env=env, start_new_session=True
        )
        try:
            while child.poll() is None:
                _, rss = process_tree(child.pid)
                rss += local_db_rss()
                current = pressure()
                free = headroom()
                if free is not None:
                    result["minimum_headroom_percent"] = min(
                        result["minimum_headroom_percent"], free
                    )
                result["peak_process_tree_rss_kib"] = max(
                    result["peak_process_tree_rss_kib"], rss
                )
                if current is not None:
                    result["peak_pressure"] = max(result["peak_pressure"] or 0, current)
                if rss > result["limit_rss_kib"] or not safe_memory(
                    current, free, free_floor
                ):
                    result["guard"] = (
                        "Memory guard stopped this job; reduce its work before retrying."
                    )
                    stop_owned_tree(child)
                    break
                time.sleep(1)
        except BaseException:
            if child.poll() is None:
                stop_owned_tree(child)
            raise
        finally:
            result["elapsed_seconds"] = round(time.monotonic() - start, 3)
            result["exit_code"] = child.wait()
            result["peak_single_child_rss_kib"] = round(
                resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024
            )
            report.write_text(json.dumps(result, indent=2) + "\n")
        return 75 if result["guard"] else result["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
