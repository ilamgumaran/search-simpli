"""The doors the smoke goes through: the command line, `searchd serve` over the loopback address, and the start of
`searchd mcp` with one tool call. Every server is a child of this program, started and stopped in one call."""

from __future__ import annotations

import json
import socket
import subprocess
import threading
import time
from pathlib import Path

import common
import harness_sampler as hs


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


class Serve:
    """`searchd serve INDEX --http 127.0.0.1:PORT`, read only; ready once it says it is serving."""

    def __init__(self, searchd: Path, index: Path, limit_s: float = 500):
        self.port = free_port()
        self.started = time.monotonic()
        self.process = subprocess.Popen(
            [str(searchd), "serve", str(index), "--http", "127.0.0.1:%d" % self.port],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, env=hs.mb.clean_env(),
            pass_fds=tuple(common.held_lock))
        self.timer = threading.Timer(limit_s, self.process.kill)
        self.timer.daemon = True
        self.timer.start()
        line = self.process.stderr.readline().decode("utf-8", "replace")
        if "serving http://127.0.0.1:%d" % self.port not in line:
            self.stop()
            raise RuntimeError("searchd serve did not start: %s" % line[:200])
        self.open_seconds = time.monotonic() - self.started
        self._drain = threading.Thread(target=self.process.stderr.read, daemon=True)
        self._drain.start()

    def stop(self) -> None:
        self.timer.cancel()
        if self.process.poll() is None:
            self.process.terminate()
        self.process.wait(timeout=30)

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        self.stop()


def cli_query(searchd: Path, index: Path, text: str, top_k: int = 10, field: str = "both",
              timeout_s: float = 300) -> dict:
    return _json([searchd, "query", index, text, "--json", "--top-k", top_k, "--search-field", field], timeout_s)


class Stopped(RuntimeError):
    """A search passed the memory line."""


def direct_search(searchd: Path, folder: Path, text: str, top_k: int = 10, field: str = "both",
                  max_total_bytes: int = None, timeout_s: float = 300, memory_line: int = None,
                  run_dir: Path = None) -> dict:
    """The engine's own search without an index: the exact plan's oracle. It reads and builds the whole folder for
    each question; `max_total_bytes` is raised for a folder over the default 512 MiB. It holds as much memory as a
    build, so with `memory_line` it runs under the sampler as a build does, its output in new files of `run_dir`."""
    limit = ["--max-total-bytes", max_total_bytes] if max_total_bytes else []
    argv = [searchd, "search", folder, text, "--json", "--top-k", top_k, "--search-field", field] + limit
    if memory_line is None:
        return _json(argv, timeout_s)
    costs = hs.run_sampled(argv, run_dir, timeout_s=timeout_s, memory_line=memory_line)
    if costs["stopped_at_memory_line"]:
        raise Stopped("passed the memory line (highest footprint %s bytes, line %d)"
                      % (costs["peak_footprint_bytes"], memory_line))
    if costs["returncode"] != 0:
        raise RuntimeError("searchd search failed: %s" % costs["stderr"].strip()[:300])
    body = json.loads(costs["stdout"])
    return body if isinstance(body, dict) else {"results": body}


def _json(argv, timeout_s: float) -> dict:
    done = subprocess.run([str(a) for a in argv], capture_output=True, text=True, timeout=timeout_s,
                          env=hs.mb.clean_env())
    if done.returncode != 0:
        raise RuntimeError("searchd %s failed: %s" % (argv[1], done.stderr.strip()[:300]))
    body = json.loads(done.stdout)
    return body if isinstance(body, dict) else {"results": body}


def mcp_one_call(searchd: Path, index: Path, query: str) -> dict:
    """Start `searchd mcp`, do the handshake and one `tools/call`; report what came back."""
    messages = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2025-11-25", "capabilities": {},
                    "clientInfo": {"name": "ladder-harness", "version": "1"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
         "params": {"name": "search_knowledge", "arguments": {"query": query, "retrieval_mode": "lexical"}}}]
    text = "".join(json.dumps(m) + "\n" for m in messages)
    started = time.monotonic()
    done = subprocess.run([str(searchd), "mcp", str(index)], input=text, capture_output=True, text=True, timeout=120,
                          env=hs.mb.clean_env())
    replies = {r.get("id"): r for r in (json.loads(line) for line in done.stdout.splitlines() if line.strip())}
    initialized = "result" in replies.get(1, {})
    call = replies.get(2, {}).get("result", {})
    answered = bool(call) and not call.get("isError")
    return {"initialized": initialized, "tool_call_answered": answered,
            "seconds": round(time.monotonic() - started, 3), "exit_status": done.returncode}
