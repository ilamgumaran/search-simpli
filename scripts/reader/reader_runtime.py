"""The driver of the runtime (the registration's "The reader"): start on the loopback address, wait until ready, one
call at a time, stop. Only `127.0.0.1` is ever spoken to; no proxy of the environment is read."""

from __future__ import annotations

import http.client
import json
import os
import socket
import subprocess
import time

HOST = "127.0.0.1"
CALL_TIMEOUT_S = 120
READY_TIMEOUT_S = 180
CTX_SIZE = 16384
N_PREDICT = 512
SEED = 10


def server_argv(server: str, model: str, port: int) -> list[str]:
    """The page's start line."""
    return [server, "--model", model, "--host", HOST, "--port", str(port), "--offline", "--ctx-size", str(CTX_SIZE),
            "--parallel", "1", "--n-gpu-layers", "99", "--seed", str(SEED), "--cache-ram", "0"]


def completion_body(prompt: str) -> dict:
    """The page's call."""
    return {"prompt": prompt, "temperature": 0, "seed": SEED, "repeat_penalty": 1.0, "n_predict": N_PREDICT,
            "cache_prompt": False, "stream": False, "stop": ["<|im_end|>"]}


def server_env(cache_dir: str) -> dict:
    """The environment of the runtime: nothing that could change a setting or point it outward."""
    env = {k: v for k, v in os.environ.items()
           if not (k.startswith(("LLAMA_", "HF_", "GGML_", "SEARCH_SIMPLI_")) or k.lower().endswith("_proxy"))}
    env["LLAMA_CACHE"] = cache_dir
    return env


class CallError(Exception):
    pass


class Client:
    def __init__(self, port: int, timeout: float = CALL_TIMEOUT_S):
        self.port = port
        self.timeout = timeout

    def request(self, method: str, path: str, body: dict | None = None, timeout: float | None = None):
        conn = http.client.HTTPConnection(HOST, self.port, timeout=timeout or self.timeout)
        try:
            payload = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
            conn.request(method, path, payload, {"Content-Type": "application/json"})
            response = conn.getresponse()
            data = response.read()
            if response.status != 200:
                raise CallError("%s %s: status %d" % (method, path, response.status))
            return json.loads(data.decode("utf-8"))
        except (OSError, http.client.HTTPException, ValueError) as error:
            raise CallError("%s %s: %s" % (method, path, type(error).__name__)) from error
        finally:
            conn.close()

    def call(self, prompt: str) -> dict:
        """One call, and a second try after an error or a time-out. {response or None, seconds, tries, errors}:
        `seconds` is the time of the try that answered."""
        errors = []
        for attempt in (1, 2):
            started = time.monotonic()
            try:
                response = self.request("POST", "/completion", completion_body(prompt))
                if not isinstance(response.get("content"), str):
                    raise CallError("POST /completion: no content in the answer")
                return {"response": response, "seconds": time.monotonic() - started, "tries": attempt,
                        "errors": errors}
            except CallError as error:
                errors.append(str(error))
        return {"response": None, "seconds": time.monotonic() - started, "tries": 2, "errors": errors}

    def tokenize(self, text: str) -> list:
        return self.request("POST", "/tokenize", {"content": text, "add_special": True, "parse_special": True})[
            "tokens"]


def listening(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1)
        return s.connect_ex((HOST, port)) == 0


class Runtime:
    """`with Runtime(...) as client:` starts the server and stops it in every case."""

    def __init__(self, argv: list, port: int, log_path: str, env: dict | None = None,
                 ready_timeout: float = READY_TIMEOUT_S):
        self.argv, self.port, self.log_path, self.env = argv, port, log_path, env
        self.ready_timeout = ready_timeout
        self.process = None
        self.ready_seconds = None

    def __enter__(self) -> Client:
        if listening(self.port):
            raise CallError("something already listens on port %d" % self.port)
        started = time.monotonic()
        with open(self.log_path, "ab") as log:
            self.process = subprocess.Popen(self.argv, stdin=subprocess.DEVNULL, stdout=log, stderr=log, env=self.env)
        try:
            client = Client(self.port)
            while time.monotonic() - started < self.ready_timeout:
                if self.process.poll() is not None:
                    raise CallError("the runtime ended with status %d before it was ready" % self.process.returncode)
                try:
                    if client.request("GET", "/health", timeout=5).get("status") == "ok":
                        self.ready_seconds = time.monotonic() - started
                        return client
                except CallError:
                    pass
                time.sleep(0.25)
            raise CallError("the runtime was not ready in %d seconds" % self.ready_timeout)
        except BaseException:
            self.stop()
            raise

    def __exit__(self, *exc) -> None:
        self.stop()

    def alive(self) -> bool:
        """The process still runs and answers `/health`."""
        if self.process is None or self.process.poll() is not None:
            return False
        try:
            return Client(self.port).request("GET", "/health", timeout=5).get("status") == "ok"
        except CallError:
            return False

    def stop(self) -> None:
        if self.process is None or self.process.poll() is not None:
            return
        self.process.terminate()
        try:
            self.process.wait(timeout=20)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
