# Search Simpli documentation

This directory is the durable knowledge base for Search Simpli. It separates why the system exists, what it must do, how it is implemented, what has been measured, and which product situations it should serve.

## Start here

| Need | Read |
|---|---|
| **Start or resume a session (CLI or web)** | [**The journey**](journey/README.md) |
| **See the current order of work (objective plan, 16 Nov 2026)** | [Objective plan](plans/2026-11-16-objective-plan.md) |
| **Contribute: build, run the suites, propose a change** | [Contributor guide](../CONTRIBUTING.md) |
| See how the Zig code is divided: core, operations, interfaces | [Layers](layers.md) (checked by `scripts/check_layers.py`) |
| Read what the root README said up to 16 Nov 2026 | [Status history](status-history.md) |
| Understand the vision, principles, and objective | [Vision](journey/01-vision.md) |
| Know how we work (evidence, governance, protocol) | [Approach](journey/02-approach.md) |
| Find the next task and current blockers | [Next](journey/03-next.md) |
| See how the project evolved and why | [Evolution record](journey/04-evolution.md) |
| Re-create the project from an empty repository | [Recreation kit](recreation/README.md) |
| Understand the required behavior | [Executable specification](recreation/specification.md) |
| Give the build to a coding agent | [Recreation prompts](recreation/prompts.md) |
| Add or review a product scenario | [Use-case library](use-cases/README.md) |
| See every requirement in one place / resolve conflicts | [Requirements register](requirements/README.md) |
| Add a new capability or use case (the process) | [Capability process](capability-process.md) |
| Folder knowledge (CAP-19): formats, ABI, benchmark profile, plan | [Implementation](folder-knowledge-implementation.md) · [Plan](plans/folder-knowledge-plan.md) · [Tool schemas](tool-schemas.md) · [MCP server](mcp-server.md) |
| Understand retrieval and grounding | [Search and answer theory](theory.md) |
| Measure relevance and run the product-search smoke gate | [Relevance benchmark](relevance-benchmark.md) |
| Compare simple, single-node, and distributed options | [Architecture](architecture.md) |
| See completed and failed experiments | [Experiment ledger](../EXPERIMENTS.md) |
| Continue current implementation work | [Project state](../PROJECT-STATE.md) |
| Pick up the next improvement (human or agent) | [Improvement board](../IMPROVEMENT-BOARD.md) |
| Review the next quality improvements and bounded tasks | [October quality plan](search-quality-plan-2026-10.md) · [Task breakdown](tasks/search-quality-follow-ups.md) |
| Review the next evaluator design before implementation | [SQ-01 / E-02 negative-query evaluation](requirements/cap-11-e02-negative-evaluation.md) |
| Understand how search should learn from use | [The learning loop](learning-loop.md) |

## Theory and decisions

- [Search and answer theory](theory.md)
- [Architecture and option comparison](architecture.md)
- [Experiment-driven roadmap](roadmap.md)
- [The learning loop: search that improves from use](learning-loop.md)
- [Why Zig and where it belongs](decisions/0001-zig-engine-boundary.md)
- [Ground-up PPMI semantics](cooccurrence-semantics.md)
- [Measured scale behavior](scale-benchmark.md)
- [Index size: where the bytes go and what to change](index-size.md) (S6-T3, plan item D1)
- [Product-search relevance benchmark and smoke gate](relevance-benchmark.md)
- [Text-search score: the right file and the right passage](text-search-score.md) (S6-T22, plan step H1)
- [Proposed E-01A real-folder judgment-pack workflow](requirements/cap-11-e01a-judgment-packs.md)

## Interfaces and safety

- [Layers: the core and the interfaces](layers.md)
- [Local LLM/agent tool protocol](tool-protocol.md)
- [Tool schemas for the twelve folder-knowledge tools](tool-schemas.md)
- [Pattern search (`scan`): exact strings and a small pattern language](scan.md)
- [A profile per file (`profile`, `folder_profile`): what each file holds](profile.md)
- [MCP server (`searchd mcp`)](mcp-server.md)
- [Searching a folder directly (`searchd search`), and when to build an index](direct-search.md)
- [Zig JSON-RPC service](zig-rpc-service.md)
- [Python-to-Zig bridge](python-zig-bridge.md)
- [Query embedding gateway](query-embedding-gateway.md)
- [Pre-retrieval authorization](authorization.md)
- [Incremental indexing](incremental-indexing.md)

## Persistence

- [Document/vector segment v1](segment-format-v1.md), [v2](segment-format-v2.md), and [v3](segment-format-v3.md)
- [Lexical segment v1](lexical-segment-format-v1.md)
- [Lexical segment v2](lexical-segment-format-v2.md)
- [Lexical segment v3](lexical-segment-format-v3.md) (S6-T4, plan item D2 step 1)
- [Generation manifest](manifest-format-v1.md)
- [Atomic publication and recovery](publication-recovery.md)
- [Generation lifecycle](generation-lifecycle.md)
- [Postings design](postings-design.md)
- [Zig engine API](zig-engine-api.md)

- [Filename/content implementation, sectioned results and platform handoff](tasks/directory-filename-implementation.md)
- [Directory search audit, measured boundaries and filename implementation stages](tasks/directory-search.md)
- [CAP-16 filename retrieval specification](requirements/cap-16-directory-filename-search.md)

## Evidence rule

Documentation must distinguish:

- **implemented and verified** behavior;
- **observed** benchmark or evaluation results;
- **working hypotheses** that still require evidence;
- **future options** that are not yet justified.

When an experiment changes a decision, record its setup, what worked, what failed, limits, and conclusion in `EXPERIMENTS.md`, then update `PROJECT-STATE.md` so another session can continue without reconstructing history.
