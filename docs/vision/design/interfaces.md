# Part j: the interfaces, apart from the core

**Status: Proposed.** Part of the [design](README.md).

## What it is for

People and programs meet the engine through a C interface, a Dart package, a server and a command line. Each turns outside requests into one call of the core and writes the answer. If a rule about ranking, rights or budgets slips into one of them, the others answer differently. This part says what each gains, and what must stay out.

## What exists today

[The layers](../../layers.md): `core` ← `operations` ← `interfaces`, kept by `scripts/check_layers.py`. The C interface has 19 functions in [`search_simpli.h`](../../../zig/include/search_simpli.h). `searchd` has `serve` (JSON-RPC, local machine only), `mcp` and commands. Contracts are at 2.12.0.
Three imports between interfaces are allowed as **debts**: `abi → rpc` (it borrows the result writer), `mcp → rpc`, `mcp → cli`.

## The design

### One operation, one place

Every new ability is one function in `ops/` that takes parsed JSON and writes JSON. The C interface, `serve`, `mcp` and the command line call it and add nothing. So each gives the same bytes for the same request, and one parity test checks it. The new files: `ops/pack.zig`, `ops/records.zig`, `ops/set.zig`, `ops/hardware.zig`.

**Paying the debts** (step A0). All three go down to `ops/`, none sideways. What each file really borrows, read in the source:

| Debt in [`check_layers.py`](../../../scripts/check_layers.py) | What is borrowed | Goes to |
| --- | --- | --- |
| `abi → rpc` | `parseMode`, `writeSearchResultValueWith` (and `writeSearchResultValue`, `writeChunkFields` under them) | `ops/search_response.zig` |
| `mcp → rpc` | `Generation`, `Current` with `ManifestIdentity` (open, notice a new `MANIFEST`, reload) | `ops/generation.zig` |
| | `errorCodeOf`, `unavailable_code`, `max_line_bytes`, `large_request_bytes`, `lineTooLongMessage` | `ops/line_protocol.zig`: what two servers that speak JSON-RPC by lines share |
| `mcp → cli` | `writePathFailure` with `PathFailure` (what is said when an index cannot be opened; `main.zig` borrows it too) | `ops/path_failure.zig`, or beside the options: the builder of A0 proposes it |
| | `McpArgs` | `ops/server_options.zig`. **Not** into `mcp.zig`: the command line fills it, so `cli` would have to import `mcp`, a pair the checker does not allow either |

The checker's list `ALLOWED` then holds only the three pairs of kind `entry`, by which `main.zig` starts things. That is the measure, and the checker can already say it: a listed pair that no longer occurs is an error, so none can stay by oversight. Four new files (five with `path_failure.zig`) enter its table of files, and `--write-doc` renews `docs/layers.md`. `check_test_counts.py` compares the tests of each build step, and some move from the step of the interfaces to that of the operations. Tests of `Current` that also send a line through `handleLine` stay in `rpc.zig`. The error numbers of JSON-RPC in `ops/` are a small stain; two copies of them in two servers would be a larger one. No byte of an answer changes.

### What each gains, by phase

All additions; no function changes its form. Struct growth is avoided: options travel as JSON with unknown fields refused.

| Phase | C interface | Dart | `serve` and `mcp` | Command line |
| --- | --- | --- | --- | --- |
| 0 | `ss_open_with`, `ss_trim`, `ss_prepare` | `Engine.open(dir, options)`, `trim()` | `limits` at start | `--kept-bytes` |
| 1 | `ss_evidence_pack`, `ss_list_unembedded`, `ss_apply_vectors` | the same, typed | tool `evidence_pack` | `searchd pack` |
| 2 | nothing new: `ss_apply_changes` takes records; `ss_query` takes `filter`, `facets`, `order`, `group` | typed builders | the same fields; tool `product_search` only if wished | `--where`, `--facet`, `--sort`, `--group` |
| 3 | `ss_set_open`, `_query`, `_evidence_pack`, `_close` | `EngineSet` | `serve` with several folders | `searchd search dir1 dir2` |
| 4 | `ss_merge` (step 2 only) | `merge()` | method `merge` | `searchd merge` |
| 5 | `ss_configure`, `ss_machine_report` | the same | shown in status | `searchd hardware` |
| 6 on | `ss_node_open`, `_event`, `_run`, `_cards`, `_close` | the app's own transport over them | an HTTP and TLS program beside `serve`, not in it | `searchd node` for tests |

- **Every operation of today,** what it becomes over several indexes and between instances, and what a host changes in each phase: [today and later](today-and-later.md).
- **Results in Dart:** the package calls on a helper isolate, as today; `trim` may be called from any.
- **Versions:** each row raises the minor number of the contracts; the tools' schemas in `contracts/tools/` come first, then code.
- **The Python reference** follows with planner, leaf, join, filters and the pack: it is the second reading of each rule. It needs no store format, kernels or network.

### What must never enter the core

| Stays outside | Whose | Why |
| --- | --- | --- |
| Models, prompts, vectors' making | the host | INV-01 |
| Sockets, TLS, keys, sign-in | the host | VD-07, INV-06 |
| The clock, except as a number given in | the host | repeatable tests |
| Environment variables, command-line words, JSON-RPC and MCP shapes | interfaces | one core for all. (The machine's mode is read from the environment by the interface and passed on) |
| The language of sentences for people | the app; the core gives a rule's id, numbers and one English sentence | |
| The choice of what to fetch or index | the app | it knows the user's wish |
| Names of apps, shops, platforms' folders | nobody | |

And the reverse: **never outside the core:** order, ties, merging, rights, counting coverage, choosing a spelling, cutting to a budget. A host that sorts results again gives up `exact`.

`check_layers.py` gets two rules: files in `core/` and `net/` may not name sockets or HTTP, clocks, or the environment, with a list of today's exceptions: `scan`, `hybrid` and `apply` read a clock (budget, reports), and `apply` reads an environment variable for its timing report.

## What it costs, and what it should give

Paying the debts: about 500 lines moved. Each new function: 60 to 150 lines at the C interface and as many in Dart, with tests *(guess)*. The number of functions goes from 19 to about 35 by phase 6.

## What could go wrong

[F-13](../failure-register.md) (a front door drops the coverage). An interface that leaves `coverage` out of its answer fails the parity test.

## How it is proven

One request file, run through C, Dart, `serve`, `mcp` and the command line: equal JSON apart from the wrapping. The header compared with the version before: only additions. *Stop:* an addition that would change a present answer waits for a major version.

## What it needs from the maintainer

S7-T5's say on the operation's name and defaults ([VD-54](../decisions.md)).

## Alternatives refused

- **One call `ss_call(name, json)` for all.** Small header; but `ss_query`'s vectors and error codes do not fit, and Dart loses its types. Worth a new look above 40 functions.
- **A stable C++ or Rust interface.** Each host language reads C.
- **Streaming results through callbacks.** Dart and phones make them hard; pages do the work.

## Weakest point, by its author

Thirty-five functions is a wide door for a "light engine". Some rows may prove needless, and each once shipped stays for years.
