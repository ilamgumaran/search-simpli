# Search Simpli documentation

This directory is the durable knowledge base for Search Simpli. It separates why the system exists, what it must do, how it is implemented, what has been measured, and which product situations it should serve.

## Start here

| Need | Read |
|---|---|
| **Start or resume a session (CLI or web)** | [**The journey**](journey/README.md) |
| **See the current order of work** | [Objective plan](plans/2026-11-16-objective-plan.md) (16 Nov 2026), [local context retrieval plan](plans/2026-12-06-local-context-retrieval-plan.md) (series S7, 6 Dec 2026, "the one queue"), then [Next](journey/03-next.md) |
| **Know who does what in a task (builder, tester, orchestrator)** | [Process and roles](process/ROLES.md) |
| **Contribute: build, run the suites, propose a change** | [Contributor guide](../CONTRIBUTING.md) |
| See how the Zig code is divided: core, operations, interfaces | [Layers](layers.md) (checked by `scripts/check_layers.py`) |
| See the names the core offers the other layers | [Core API](core-api.md) |
| See what `searchd` costs from outside the process, and what an update writes | [Measured baseline](measured-baseline.md) (S7-T3) · [SQLite FTS5 beside the engine](engine-comparison-fts5.md) (S7-T4) |
| Read what the root README said up to 16 Nov 2026 | [Status history](status-history.md) |
| Understand the vision, principles, and objective | [Vision](journey/01-vision.md) |
| Read the proposed expanded vision: one engine from a phone to a network of instances (a draft, nothing approved) | [Vision draft](vision/README.md) · [its decisions](vision/decisions.md) · [how to check or dispute it](vision/governance.md) |
| See what is being researched now, and how to take part | [research/](../research/README.md) · [the hypotheses and their sources](vision/research-track/README.md) |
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
| Read the October 2026 quality plan (19 Oct 2026; its tasks SQ-01 to SQ-10 are proposed and unclaimed, and the order of work is the plans above) | [October quality plan](search-quality-plan-2026-10.md) · [Task breakdown](tasks/search-quality-follow-ups.md) |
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

What `searchd index` and `apply` write today is marked **current**; the older formats are still read.

- [Documents record v5 and source section v2](documents-v5-source-v2-format.md) (**current**, S6-T7)
- [Document/vector segment v4](segment-format-v4.md) (records v4, still read; the folder writer writes v5 above; older: [v1](segment-format-v1.md), [v2](segment-format-v2.md), [v3](segment-format-v3.md))
- [Source section v1](source-section-v1.md) (older than source v2)
- [Lexical segment v4](lexical-segment-format-v4.md) (**current**, S6-T8; older: [v1](lexical-segment-format-v1.md), [v2](lexical-segment-format-v2.md), [v3](lexical-segment-format-v3.md), S6-T4)
- [Generation manifest v2](manifest-format-v2.md) (**current**, minor 2.6; older: [v1](manifest-format-v1.md))
- [State section v3](state-section-format-v3.md) (**current**, S6-T9; older: [v2](state-section-format-v2.md))
- [File-name catalog record v6](filename-catalog-format-v6.md) (**current**, S6-T9) and the [file-name field](filename-field-format-v1.md)
- [A profile per file](profile.md) (the profile section, `HYBPRF01`, S6-T28)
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
