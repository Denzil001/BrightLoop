"""Measure both cache modes on the guarded benchmark schema, then stop own servers."""
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]


def run():
    for port in (8001, 3001):
        with socket.socket() as probe:
            assert probe.connect_ex(("127.0.0.1", port)) != 0, f"Port {port} occupied"
    env = os.environ.copy()
    env.update(BRIGHTLOOP_BUILD_DIR=".next-benchmark", NEXT_PUBLIC_API_BASE_URL="http://localhost:8001/api/v1")
    subprocess.run([sys.executable, str(ROOT / "scripts/seed_benchmark.py")], cwd=ROOT, check=True)
    output = ROOT / "test-results" / "release-performance"
    output.mkdir(exist_ok=True)
    processes, handles = [], []
    try:
        for index, (args, cwd) in enumerate([
            ([sys.executable, "-u", "scripts/run_benchmark_api.py"], ROOT),
            (["C:/Program Files/nodejs/node.exe", "node_modules/next/dist/bin/next", "start", "--hostname", "127.0.0.1", "--port", "3001"], ROOT / "frontend")]):
            log = (output / f"server-{index}.log").open("w", encoding="utf-8")
            handles.append(log)
            processes.append(subprocess.Popen(args, cwd=cwd, env=env, stdout=log, stderr=subprocess.STDOUT,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0))
        for address in ("http://127.0.0.1:8001/ready", "http://127.0.0.1:3001/login"):
            for _ in range(60):
                try:
                    with urllib.request.urlopen(address, timeout=2) as response:
                        if response.status == 200:
                            break
                except OSError:
                    pass
                time.sleep(1)
            else:
                raise RuntimeError("Benchmark service did not become ready")
        subprocess.run([sys.executable, "-u", "scripts/test_completion_navigation.py"], cwd=ROOT, env=env, check=True)
        for cache in ("cold", "warm"):
            subprocess.run([sys.executable, "-u", "scripts/benchmark_pages.py", "--client-cache", cache,
                            "--repeats", "5", "--concurrency", "1", "5", "--output", f"release-{cache}.json"],
                           cwd=ROOT, env=env, check=True)
    finally:
        for process in reversed(processes):
            if process.poll() is None:
                if os.name == "nt":
                    subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], capture_output=True)
                else:
                    process.terminate(); process.wait(timeout=10)
        for handle in handles:
            handle.close()


if __name__ == "__main__":
    run()
