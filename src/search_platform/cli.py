from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .core import build_index, context_envelope, load_index, save_index, search
from .providers import (
    DEFAULT_FASTEMBED_MODEL,
    FastEmbedProvider,
    ProviderError,
    provider_from_index,
)
from .access import load_access_rules, normalize_labels


def _per_file(value: str) -> int:
    """S6-T27 rework (ruling R7): `--per-file` as the engine's command line reads it
    (`cli.zig`, `parseDigits`): ASCII digits only (so `+3`, ` 3` and `3.0` are
    refused; `03` is 3), then 1 to 5."""
    message = f"invalid value for --per-file: {value!r} (expected a whole number 1-5)"
    if not value or not all("0" <= ch <= "9" for ch in value):
        raise argparse.ArgumentTypeError(message)
    number = int(value)
    if not 1 <= number <= 5:
        raise argparse.ArgumentTypeError(message)
    return number


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Index local knowledge and retrieve cited evidence.")
    commands = parser.add_subparsers(dest="command", required=True)

    index_command = commands.add_parser("index", help="Index a directory of text and source files.")
    index_command.add_argument("root", type=Path)
    index_command.add_argument("--out", type=Path, default=Path(".search/index.json"))
    index_command.add_argument(
        "--vector-mode", choices=("none", "hash", "cooccurrence", "neural"), default="none"
    )
    index_command.add_argument("--model", default=DEFAULT_FASTEMBED_MODEL)
    index_command.add_argument("--model-cache", type=Path, default=Path(".search/models"))
    index_command.add_argument("--access-rules", type=Path)
    index_command.add_argument("--filename-index", action="store_true")
    index_command.add_argument(
        "--incremental-from",
        type=Path,
        help="reuse unchanged files/chunks/vectors from a compatible previous index",
    )

    for name, help_text in (
        ("query", "Show ranked passages for a person."),
        ("context", "Emit a model/tool-friendly evidence envelope."),
    ):
        command = commands.add_parser(name, help=help_text)
        command.add_argument("index", type=Path)
        command.add_argument("query")
        command.add_argument("--top-k", type=int, default=5)
        command.add_argument("--candidate-k", type=int, default=100)
        command.add_argument("--path-prefix")
        command.add_argument("--mode", choices=("lexical", "vector", "hybrid"), default="hybrid")
        command.add_argument("--search-field", choices=("content", "filename", "both"), default="content")
        command.add_argument("--model-cache", type=Path, default=Path(".search/models"))
        command.add_argument("--principal-label", action="append", default=[])
        # S6-T27 (contract 2.11.0).
        command.add_argument("--per-file", type=_per_file, default=1, metavar="N")
        command.add_argument("--collapse", choices=("none", "exact"), default="none")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.command == "index":
        if args.out.exists():
            existing = load_index(args.out)
            if bool(existing.get("filename_index")) != args.filename_index:
                print("filename-index setting changed; use a separate output path for a full rebuild", file=sys.stderr)
                return 2
        try:
            provider = (
                FastEmbedProvider(model_name=args.model, cache_dir=args.model_cache)
                if args.vector_mode == "neural"
                else None
            )
        except ProviderError as exc:
            print(f"embedding provider error: {exc}", file=sys.stderr)
            return 2
        index = build_index(
            args.root,
            vector_mode=args.vector_mode,
            embedding_provider=provider,
            access_rules=load_access_rules(args.access_rules) if args.access_rules else None,
            previous_index=load_index(args.incremental_from) if args.incremental_from else None,
            filename_index=args.filename_index,
        )
        save_index(index, args.out)
        print(json.dumps({"index": str(args.out), **index["stats"]}, indent=2))
        return 0

    index = load_index(args.index)
    principal_labels = normalize_labels(args.principal_label)
    if args.search_field != "content" and args.mode != "lexical":
        print("filename and both search fields require --mode lexical", file=sys.stderr)
        return 2
    try:
        provider = (
            None
            if args.mode == "lexical"
            else provider_from_index(index, cache_dir=args.model_cache)
        )
    except ProviderError as exc:
        print(f"embedding provider error: {exc}", file=sys.stderr)
        return 2
    if args.command == "context":
        payload = context_envelope(
            index,
            args.query,
            top_k=args.top_k,
            candidate_k=args.candidate_k,
            path_prefix=args.path_prefix,
            retrieval_mode=args.mode,
            embedding_provider=provider,
            principal_labels=principal_labels,
            search_field=args.search_field,
            per_file=args.per_file,
            collapse=args.collapse,
        )
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    results = search(
        index,
        args.query,
        top_k=args.top_k,
        candidate_k=args.candidate_k,
        path_prefix=args.path_prefix,
        retrieval_mode=args.mode,
        embedding_provider=provider,
        principal_labels=principal_labels,
        search_field=args.search_field,
        per_file=args.per_file,
        collapse=args.collapse,
    )
    if not results:
        print("No evidence found.")
        return 0
    for position, result in enumerate(results, start=1):
        if args.search_field in {"filename", "both"}:
            print(f"{position}. {result['basename']}")
            for key in ("filename", "content"):
                section = result["match_sections"][key]
                citation = section["citation"]
                location = citation["path"]
                if citation["field"] == "content":
                    location += f":{citation['start_line']}-{citation['end_line']}"
                status = "matching" if section["matched"] else "context"
                print(f"  {section['label']} ({status}) — {location}")
                print(f"    matched terms: {', '.join(section['matched_terms']) or 'none'}")
                print(f"    {section['text']}")
            print()
            continue
        citation = result["citation"]
        print(f"{position}. {citation['path']}:{citation['start_line']}-{citation['end_line']} score={result['score']:.6f}")
        print(result["content"])
        print()
    return 0
