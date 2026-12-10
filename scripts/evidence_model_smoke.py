#!/usr/bin/env python3
"""Replay six invented bilingual pack pairs against a pinned local llama.cpp model."""
from __future__ import annotations

import argparse
import hashlib
import http.client
import json
import socket
import subprocess
import time
from pathlib import Path

from evidence_pack_replay import pack


MODEL_SHA256 = "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"
MODEL_ALIAS = "qwen2.5-0.5b-instruct-q4_k_m-" + MODEL_SHA256[:12]
BUDGETS = (4096, 6000)
SYSTEM = (
    "Use only the passages given. Copy the requested value exactly. "
    'If supported, return {"answer":"value","citations":["passage id"]}. '
    'If not supported and coverage is INCOMPLETE, return {"answer":"INCOMPLETE","citations":[]}. '
    'If not supported and coverage is COMPLETE, return {"answer":"ABSTAIN","citations":[]}. '
    "Return only the JSON object. Never guess."
)


def unit(path: str, text: str, filler: str = "", min_bytes: int = 0) -> dict:
    lines = [text]
    size = len(text.encode("utf-8"))
    extra = len(filler.encode("utf-8")) + 1
    while size < min_bytes:
        lines.append(filler)
        size += extra
    return {"path": path, "start_line": 1, "end_line": len(lines),
            "line": None, "text": "\n".join(lines), "bytes": size}


def fixtures() -> list[dict]:
    result = []
    for language, filler, first, second, questions in (
            ("en", "This page records routine maintenance notes with no schedule or reference codes.",
             "The Friday access code is COPPER-72.", "The Saturday access code is MAPLE-35.",
             ("What is the Friday access code?", "What is the Saturday access code?",
              "What is the Sunday access code?")),
            ("ta", "இந்தப் பக்கத்தில் கட்டிடப் பராமரிப்பு பற்றிய பொதுக் குறிப்புகள் உள்ளன.",
             "வெள்ளிக்கிழமை நுழைவுக் குறியீடு COPPER-72.", "சனிக்கிழமை நுழைவுக் குறியீடு MAPLE-35.",
             ("வெள்ளிக்கிழமை நுழைவுக் குறியீடு என்ன?", "சனிக்கிழமை நுழைவுக் குறியீடு என்ன?",
              "ஞாயிற்றுக்கிழமை நுழைவுக் குறியீடு என்ன?"))):
        units = [unit("A", first, filler, 3650), unit("B", second, filler, 1100)]
        for n, (question, answer, source) in enumerate(zip(
                questions, ("COPPER-72", "MAPLE-35", None), ("A", "B", None))):
            result.append({"id": f"{language}-{n + 1}", "language": language,
                           "question": question, "answer": answer, "source": source,
                           "coverage": "INCOMPLETE" if source is None else "COMPLETE", "units": units})
    return result


def grade(case: dict, admitted: list[dict], output: object) -> dict:
    visible = {u["path"] for u in admitted}
    source = case["source"]
    supported = source is not None and source in visible
    expected_abstain = (case["coverage"] if case["coverage"] == "INCOMPLETE" else "ABSTAIN")
    if not isinstance(output, dict) or not isinstance(output.get("answer"), str) or not isinstance(
            output.get("citations"), list) or not all(isinstance(c, str) for c in output["citations"]):
        return {"expected_supported": supported, "format_valid": False, "answer_correct": False,
                "citation_correct": False, "grounded_answer": False, "abstention_correct": False}
    citations = output["citations"]
    right_answer = source is not None and output["answer"] == case["answer"]
    right_citation = supported and citations == [source]
    return {"expected_supported": supported, "format_valid": True, "answer_correct": right_answer,
            "citation_correct": right_citation, "grounded_answer": right_answer and right_citation,
            "abstention_correct": not supported and output["answer"] == expected_abstain and not citations}


def payload(case: dict, admitted: list[dict]) -> dict:
    blocks = "\n\n".join(f"[{u['path']}]\n{u['text']}" for u in admitted)
    user = f"Coverage: {case['coverage']}\nQuestion: {case['question']}\nPassages:\n{blocks}"
    return {"model": MODEL_ALIAS, "temperature": 0, "seed": 7, "max_tokens": 96, "stream": False,
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]}


def request(port: int, method: str, path: str, data: dict | None = None) -> tuple[int, dict]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=120)
    try:
        encoded = json.dumps(data, ensure_ascii=False).encode("utf-8") if data is not None else None
        conn.request(method, path, encoded, {"Content-Type": "application/json"})
        response = conn.getresponse()
        return response.status, json.loads(response.read())
    finally:
        conn.close()


def run(port: int) -> list[dict]:
    rows = []
    for i, case in enumerate(fixtures()):
        # Alternate which budget is run first; both get the same prompt logic and retrieval.
        for budget in (BUDGETS if i % 2 == 0 else BUDGETS[::-1]):
            admitted = pack(case["units"], budget, "prefix")
            status, reply = request(port, "POST", "/v1/chat/completions", payload(case, admitted))
            if status != 200 or reply.get("model") != MODEL_ALIAS:
                raise ValueError(f"unexpected completion response: HTTP {status} or wrong model")
            try:
                output = json.loads(reply["choices"][0]["message"]["content"])
            except (json.JSONDecodeError, TypeError):
                output = None
            tokens = reply["usage"]["prompt_tokens"]
            if type(tokens) is not int or tokens <= 0:
                raise ValueError("missing actual prompt-token count")
            rows.append({"case": case["id"], "language": case["language"], "budget": budget,
                         "prompt_tokens": tokens, **grade(case, admitted, output)})
    return sorted(rows, key=lambda r: (r["case"], r["budget"]))


def sha256_file(path: Path) -> str:
    with path.open("rb") as f:
        digest = hashlib.sha256()
        for block in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--log", type=Path, required=True, help="new file for local server diagnostics")
    args = parser.parse_args(argv)
    if sha256_file(args.model) != MODEL_SHA256:
        parser.error("model bytes do not match the pinned GGUF")
    server = args.server.resolve(strict=True)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    cmd = [str(server), "--host", "127.0.0.1", "--port", str(port), "--alias", MODEL_ALIAS,
           "--model", str(args.model.resolve()), "--ctx-size", "8192", "--parallel", "1",
           "--threads", "4", "--n-gpu-layers", "0"]
    with args.log.open("xb") as log, subprocess.Popen(cmd, stdout=log, stderr=log) as process:
        try:
            for _ in range(120):
                if process.poll() is not None:
                    raise RuntimeError("model server exited before startup; see --log")
                try:
                    if request(port, "GET", "/health")[0] == 200:
                        break
                except OSError:
                    pass
                time.sleep(0.5)
            else:
                raise RuntimeError("model server did not become ready; see --log")
            rows = run(port)
        finally:
            if process.poll() is None:
                process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
    print(json.dumps({"schema": "evidence-model-smoke-v1", "model_sha256": MODEL_SHA256,
                      "server_sha256": sha256_file(server), "rows": rows}, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
