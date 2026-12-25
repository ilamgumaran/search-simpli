const std = @import("std");

pub fn build(b: *std.Build) void {
    const target = b.standardTargetOptions(.{});
    const optimize = b.standardOptimizeOption(.{});

    // S6-T14: the layers are modules (docs/layers.md). zig/src/core/ is the module
    // `core`, zig/src/ops/ is `operations` (it imports `core`); an interface file
    // imports both by name and never reaches into their folders by path.
    const layers = layerModules(b, target, optimize);

    const executable_module = b.createModule(.{
        .root_source_file = b.path("src/interfaces/main.zig"),
        .target = target,
        .optimize = optimize,
        // S6-T29 (ADR 0008, F): the shipped mode is ReleaseFast, stripped,
        // as ReleaseSmall is by default.
        .strip = if (optimize == .ReleaseFast) true else null,
    });
    layers.addTo(executable_module);
    const executable = b.addExecutable(.{
        .name = "searchd",
        .root_module = executable_module,
    });
    // S4-T18: the word-wise memcpy/memmove/memset (src/core/fastmem.zig).
    executable_module.addObject(fastmemObject(b, target, optimize));
    b.installArtifact(executable);
    // S3-T6: the MCP server's tool descriptors carry contracts/tools/ verbatim.
    const tool_schema_options = toolSchemaOptions(b);
    executable_module.addOptions("tool_schemas", tool_schema_options);

    const run_command = b.addRunArtifact(executable);
    if (b.args) |args| run_command.addArgs(args);
    const run_step = b.step("run", "Run the search engine seed");
    run_step.dependOn(&run_command.step);

    // === S1-T0: contracts/CONTRACTS_VERSION -> abi.zig's ss_version() =====
    // @embedFile can't reach outside zig/'s module package, so build.zig
    // reads it directly and hands it in as a build option instead. Every
    // module that (transitively) imports src/interfaces/abi.zig needs this import.
    const contracts_version_options = contractsVersionOptions(b);
    // === end S1-T0 ==========================================================

    // S6-T14: a test build collects only the tests of its root module's files,
    // so the engine's tests run in four steps, one per root module, which
    // together are the one step `src/root.zig` was before the move: `core`
    // (core/core.zig), `operations` (ops/operations.zig), `interfaces`
    // (interfaces/interfaces.zig) and `tests` (tests/root.zig: the cross-layer
    // tests, over the three modules).
    const test_step = b.step("test", "Run engine unit tests");
    // S4-T18: the engine's tests run on the same copy the artifacts ship.
    const test_fastmem = fastmemObject(b, target, optimize);
    const interfaces_module = b.createModule(.{
        .root_source_file = b.path("src/interfaces/interfaces.zig"),
        .target = target,
        .optimize = optimize,
    });
    layers.addTo(interfaces_module);
    interfaces_module.addOptions("build_options", contracts_version_options);
    interfaces_module.addOptions("tool_schemas", tool_schema_options);
    const test_roots = [_]struct { name: []const u8, path: []const u8 }{
        .{ .name = "core", .path = "src/core/core.zig" },
        .{ .name = "operations", .path = "src/ops/operations.zig" },
        .{ .name = "interfaces", .path = "src/interfaces/interfaces.zig" },
        .{ .name = "tests", .path = "src/tests/root.zig" },
    };
    for (test_roots) |root| {
        const test_module = b.createModule(.{
            .root_source_file = b.path(root.path),
            .target = target,
            .optimize = optimize,
            // abi.zig (in the interfaces and the cross-layer tests) uses the C
            // allocator; every engine test build links libc, as the one before.
            .link_libc = true,
        });
        const name = root.name;
        if (!std.mem.eql(u8, name, "core")) test_module.addImport("core", layers.core);
        // S6-T28 rework 4: the core's own tests compile the core as this
        // root, so the profile module imports this root as `core`.
        if (std.mem.eql(u8, name, "core")) test_module.addImport("profile", profileModule(b, target, optimize, test_module));
        if (std.mem.eql(u8, name, "interfaces") or std.mem.eql(u8, name, "tests")) {
            test_module.addImport("operations", layers.operations);
            test_module.addOptions("build_options", contracts_version_options);
            test_module.addOptions("tool_schemas", tool_schema_options);
        }
        if (std.mem.eql(u8, name, "tests")) test_module.addImport("interfaces", interfaces_module);
        test_module.addObject(test_fastmem);
        const unit_tests = b.addTest(.{ .name = name, .root_module = test_module });
        test_step.dependOn(&b.addRunArtifact(unit_tests).step);
    }
    // S6-T28 rework 4: profile.zig's own tests, compiled as the module is
    // (its own optimize mode), over a core that imports it back.
    const profile_core = b.createModule(.{
        .root_source_file = b.path("src/core/core.zig"),
        .target = target,
        .optimize = optimize,
        .link_libc = true,
    });
    const profile_root = b.createModule(.{
        .root_source_file = b.path("src/core/profile.zig"),
        .target = target,
        .optimize = if (optimize == .ReleaseSmall) .ReleaseFast else optimize,
        .link_libc = true,
    });
    profile_root.addImport("core", profile_core);
    profile_core.addImport("profile", profile_root);
    const profile_tests = b.addTest(.{ .name = "profile", .root_module = profile_root });
    test_step.dependOn(&b.addRunArtifact(profile_tests).step);
    // S4-T18: fastmem.zig's own tests, compiled as the object is (-fno-builtin).
    const fastmem_tests = b.addTest(.{ .root_module = fastmemModule(b, target, optimize) });
    test_step.dependOn(&b.addRunArtifact(fastmem_tests).step);
    // S9-T21: the specification's vectors, put to the engine's functions, in a
    // step of `test` and alone as `test-vectors`. `-Dvectors=DIR` reads another
    // folder; a relative DIR is taken from zig/.
    const vectors_dir = b.option([]const u8, "vectors", "Folder of specification vectors (default: docs/vision/spec/vectors)") orelse "../docs/vision/spec/vectors";
    const vector_options = b.addOptions();
    vector_options.addOption([]const u8, "vectors_dir", b.pathFromRoot(vectors_dir));
    const vector_module = b.createModule(.{
        .root_source_file = b.path("src/tests/vector_runner_test.zig"),
        .target = target,
        .optimize = optimize,
        .link_libc = true,
    });
    layers.addTo(vector_module);
    vector_module.addOptions("build_options", vector_options);
    vector_module.addObject(test_fastmem);
    const vector_tests = b.addTest(.{ .name = "vectors", .root_module = vector_module });
    // The files of vectors are no inputs of the run, so it has side effects: under
    // a fixed `--seed` it would otherwise not read them again. The line of the
    // `test` step keeps the form scripts/check_layers.py reads.
    test_step.dependOn(&b.addRunArtifact(vector_tests).step);
    test_step.dependencies.getLast().cast(std.Build.Step.Run).?.has_side_effects = true;
    const vectors_alone = b.addRunArtifact(vector_tests);
    vectors_alone.has_side_effects = true;
    b.step("test-vectors", "Run the specification's vectors alone").dependOn(&vectors_alone.step);

    // === S1-T0: C ABI library builds and conformance harness =============
    // Additive only; owned by S1-T0 (docs/tasks/S1-T0.md). Keep this section
    // small and self-contained so it merges cleanly alongside S1-T1's own
    // `build.zig` additions.
    const lib_step = b.step("lib", "Build the C ABI static+shared libraries (aarch64-macos, aarch64-ios, aarch64-linux-android, x86_64-linux)");
    addAbiLibraries(b, lib_step, optimize, contracts_version_options);

    const test_abi_step = b.step("test-abi", "Build and run the C ABI conformance harness (zig/tests/abi_test.c) against a native build of the library");
    addAbiTest(b, test_abi_step, target, optimize, contracts_version_options);
    // === end S1-T0 =========================================================
}

/// Reads `../contracts/CONTRACTS_VERSION` (relative to `zig/`) at configure
/// time and exposes it as `@import("build_options").contracts_version`.
fn contractsVersionOptions(b: *std.Build) *std.Build.Step.Options {
    var buffer: [256]u8 = undefined;
    const raw = b.build_root.handle.readFile(b.graph.io, "../contracts/CONTRACTS_VERSION", &buffer) catch |err| {
        std.debug.print("build.zig: could not read contracts/CONTRACTS_VERSION: {s}\n", .{@errorName(err)});
        @panic("missing contracts/CONTRACTS_VERSION");
    };
    const trimmed = std.mem.trim(u8, raw, " \t\r\n");
    const options = b.addOptions();
    options.addOption([:0]const u8, "contracts_version", b.allocator.dupeZ(u8, trimmed) catch @panic("OOM"));
    return options;
}

/// The tools whose schemas `contracts/tools/` holds (S3-T5), in the MCP
/// server's listing order: CAP-13's four, the four folder reads, the write.
const tool_names = [_][]const u8{ "search_knowledge", "read_chunk", "list_sources", "index_status", "find", "outline", "read_span", "list_files", "scan", "profile", "folder_profile", "apply_changes" };

/// S3-T6: `@import("tool_schemas")` for `src/interfaces/mcp.zig`: for every tool,
/// `<tool>_request` and `<tool>_result`, the file
/// `../contracts/tools/<tool>.<kind>.schema.json` read at configure time
/// (`@embedFile` cannot reach outside `zig/`, as for CONTRACTS_VERSION) and
/// re-serialized on one line with its keys in file order: the same JSON
/// value, fit for a newline-delimited stdio message. Also `contracts_version`.
fn toolSchemaOptions(b: *std.Build) *std.Build.Step.Options {
    const options = b.addOptions();
    const buffer = b.allocator.alloc(u8, 1024 * 1024) catch @panic("OOM");
    for (tool_names) |name| {
        for ([_][]const u8{ "request", "result" }) |kind| {
            const path = b.fmt("../contracts/tools/{s}.{s}.schema.json", .{ name, kind });
            const raw = b.build_root.handle.readFile(b.graph.io, path, buffer) catch |err| {
                std.debug.print("build.zig: could not read {s}: {s}\n", .{ path, @errorName(err) });
                @panic("missing tool schema");
            };
            const value = std.json.parseFromSliceLeaky(std.json.Value, b.allocator, raw, .{}) catch |err| {
                std.debug.print("build.zig: {s} is not JSON: {s}\n", .{ path, @errorName(err) });
                @panic("invalid tool schema");
            };
            const line = std.json.Stringify.valueAlloc(b.allocator, value, .{}) catch @panic("OOM");
            options.addOption([]const u8, b.fmt("{s}_{s}", .{ name, kind }), line);
        }
    }
    var version_buffer: [256]u8 = undefined;
    const version = b.build_root.handle.readFile(b.graph.io, "../contracts/CONTRACTS_VERSION", &version_buffer) catch @panic("missing contracts/CONTRACTS_VERSION");
    options.addOption([]const u8, "contracts_version", b.dupe(std.mem.trim(u8, version, " \t\r\n")));
    return options;
}

/// S6-T14: the modules `core` (zig/src/core/, rooted at core.zig) and
/// `operations` (zig/src/ops/, rooted at operations.zig, importing `core`) for
/// one target and mode. They set no other option: like the files of the root
/// module they were before the move, they take the compilation's.
const Layers = struct {
    core: *std.Build.Module,
    operations: *std.Build.Module,

    /// Lets `module` (an interface, or a test root) import both by name.
    fn addTo(self: Layers, module: *std.Build.Module) void {
        module.addImport("core", self.core);
        module.addImport("operations", self.operations);
    }
};

fn layerModules(b: *std.Build, target: std.Build.ResolvedTarget, optimize: std.builtin.OptimizeMode) Layers {
    const core = b.createModule(.{
        .root_source_file = b.path("src/core/core.zig"),
        .target = target,
        .optimize = optimize,
    });
    const operations = b.createModule(.{
        .root_source_file = b.path("src/ops/operations.zig"),
        .target = target,
        .optimize = optimize,
    });
    operations.addImport("core", core);
    core.addImport("profile", profileModule(b, target, optimize, core));
    return .{ .core = core, .operations = operations };
}

/// S6-T28 rework 4 (ruling X3): `src/core/profile.zig`, the profile's
/// analysis, as a module of its own, importing `core` (which imports it back by
/// the name `profile`). A `ReleaseSmall` build compiles this one module
/// `ReleaseFast`, as `fastmem` is: LLVM's machine outliner works only on
/// `minsize` functions, and with the analysis' 3,000 lines among them it found
/// more repeated instruction sequences and moved some out of the read path's
/// own functions (the file-name query, the candidates' top list and `find`)
/// into calls, which every warm file-name, `both` and `find` query paid (8-14 %
/// on prose-10k's file-name queries; the timing run of 3 Dec 2026 and its
/// diagnostic, `docs/tasks/S6-T28.md`). Outside `minsize` the analysis is not a
/// candidate: 43 failing timing cells became 6. It does not make the read path
/// `main`'s: the rest of what the task adds is still `minsize`, and 117 of the
/// read path's 627 functions still differ from `main`'s (rework 5). The
/// analysis computes the same fields in every mode (no float mode is changed).
/// Other modes keep their own.
fn profileModule(b: *std.Build, target: std.Build.ResolvedTarget, optimize: std.builtin.OptimizeMode, core: *std.Build.Module) *std.Build.Module {
    const module = b.createModule(.{
        .root_source_file = b.path("src/core/profile.zig"),
        .target = target,
        .optimize = if (optimize == .ReleaseSmall) .ReleaseFast else optimize,
    });
    module.addImport("core", core);
    return module;
}

const AbiTargetSpec = struct {
    /// Install subdirectory under zig-out/lib/, and the ADR 0002 target name.
    dir_name: []const u8,
    query: std.Target.Query,
    /// aarch64-linux-android has no libc of its own to cross-compile
    /// against; it needs the Android NDK's sysroot (SS_ANDROID_NDK below).
    needs_android_libc: bool = false,
    /// aarch64-ios has no libc in Zig's bundled set (Zig ships libc headers
    /// for macOS only); it needs the iPhoneOS SDK from Xcode (appleIosSdk).
    needs_apple_sdk: bool = false,
};

const abi_targets = [_]AbiTargetSpec{
    .{ .dir_name = "aarch64-macos", .query = .{ .cpu_arch = .aarch64, .os_tag = .macos } },
    .{
        .dir_name = "aarch64-linux-android",
        .query = .{ .cpu_arch = .aarch64, .os_tag = .linux, .abi = .android },
        .needs_android_libc = true,
    },
    .{
        .dir_name = "aarch64-ios",
        // MinimumOSVersion 17.0 (ADR 0002; docs/tasks/S1-T21.md).
        .query = .{ .cpu_arch = .aarch64, .os_tag = .ios, .os_version_min = .{ .semver = .{ .major = 17, .minor = 0, .patch = 0 } } },
        .needs_apple_sdk = true,
    },
    .{ .dir_name = "x86_64-linux", .query = .{ .cpu_arch = .x86_64, .os_tag = .linux, .abi = .gnu } },
};

/// `zig build lib`: static and shared `search_simpli` libraries over the C
/// ABI (`src/interfaces/abi.zig`) for every target in `abi_targets`, installed under
/// `zig-out/lib/<target>/`.
///
/// The Android target needs the NDK's bundled libc (Zig ships no Android
/// libc of its own): set `SS_ANDROID_NDK` to the NDK root (the directory
/// containing `toolchains/`) before running `zig build lib`. Without it, the
/// Android artifacts are skipped (a warning is printed) and the other two
/// targets still build.
fn addAbiLibraries(
    b: *std.Build,
    step: *std.Build.Step,
    optimize: std.builtin.OptimizeMode,
    contracts_version_options: *std.Build.Step.Options,
) void {
    const android_libc_file = androidLibcFile(b);
    if (android_libc_file == null) {
        std.debug.print(
            "zig build lib: SS_ANDROID_NDK is not set; skipping the aarch64-linux-android libraries.\n",
            .{},
        );
    }

    const ios_libc_file = appleIosLibcFile(b);
    if (ios_libc_file == null) {
        std.debug.print(
            "zig build lib: the iOS SDK was not found (needs macOS with Xcode and `xcrun --sdk iphoneos`); skipping the aarch64-ios libraries.\n",
            .{},
        );
    }

    for (abi_targets) |spec| {
        if (spec.needs_android_libc and android_libc_file == null) continue;
        if (spec.needs_apple_sdk and ios_libc_file == null) continue;
        const resolved_target = b.resolveTargetQuery(spec.query);
        // S4-T18: one word-wise memcpy/memmove/memset object per target,
        // linked into both linkages (in the static archive it is a member).
        const fastmem = fastmemObject(b, resolved_target, optimize);
        // S6-T14: the core and operations modules, for this target.
        const target_layers = layerModules(b, resolved_target, optimize);

        inline for (.{ std.builtin.LinkMode.static, std.builtin.LinkMode.dynamic }) |linkage| {
            const module = b.createModule(.{
                .root_source_file = b.path("src/interfaces/abi.zig"),
                .target = resolved_target,
                .optimize = optimize,
                .link_libc = true,
                // S6-T29 (ADR 0008, F): the shipped mode is ReleaseFast,
                // stripped, as ReleaseSmall is by default. Unstripped, the
                // iOS link fails: std.debug pulls in an undefined
                // __dyld_get_image_header_containing_address.
                .strip = if (optimize == .ReleaseFast) true else null,
            });
            target_layers.addTo(module);
            module.addOptions("build_options", contracts_version_options);
            module.addObject(fastmem);
            const library = b.addLibrary(.{
                .name = "search_simpli",
                .linkage = linkage,
                .root_module = module,
            });
            if (spec.needs_android_libc) library.setLibCFile(android_libc_file.?);
            if (spec.needs_apple_sdk) {
                library.setLibCFile(ios_libc_file.?);
                // The dylib ships only inside search_simpli.framework (S1-T21
                // ruling 2); the linker leaves no header room to rewrite it later.
                // Not shipped: the shipped framework binary is linked by Apple's ld in tool/build_native.sh (S1-T22).
                if (linkage == .dynamic) library.install_name = "@rpath/search_simpli.framework/search_simpli";
                // tool/build_native.sh links the shipped framework binary with
                // Apple's linker from this static library (S1-T22 ruling 1,
                // way (b): Zig 0.16's Mach-O linker leaves segment sizes
                // unrounded, which iOS code signing refuses). The Zig object
                // calls compiler_rt (f128 helpers, roundq), so the archive
                // carries it; its symbols are private externs, not exported.
                if (linkage == .static) library.bundle_compiler_rt = true;
            }
            const install = b.addInstallArtifact(library, .{
                .dest_dir = .{ .override = .{ .custom = b.fmt("lib/{s}", .{spec.dir_name}) } },
            });
            step.dependOn(&install.step);
        }
    }
}

/// S4-T18: `src/core/fastmem.zig`'s module: compiled with `-fno-builtin`, so
/// LLVM never turns its loops back into calls to `memcpy` (the function it
/// defines), and position-independent, for the shared libraries. A
/// `ReleaseSmall` build compiles this one object `ReleaseFast` (bar 4(c)'s
/// remedy): in `ReleaseSmall` the machine outliner gave `memcpy` a stack
/// frame and moved its 2-32 byte paths into calls, which every one of
/// `find`'s 56,424 copies of 1-15 B paid. Other modes keep their own.
fn fastmemModule(b: *std.Build, target: std.Build.ResolvedTarget, optimize: std.builtin.OptimizeMode) *std.Build.Module {
    return b.createModule(.{
        .root_source_file = b.path("src/core/fastmem.zig"),
        .target = target,
        .optimize = if (optimize == .ReleaseSmall) .ReleaseFast else optimize,
        // ReleaseSmall strips by default and ReleaseFast does not: without
        // this the object kept its debug info, and Apple's linker wrote a
        // debug map naming the build's own paths into the iOS binary.
        .strip = if (optimize == .ReleaseSmall or optimize == .ReleaseFast) true else null,
        .no_builtin = true,
        .pic = true,
    });
}

/// S4-T18: the library's word-wise `memcpy`, `memmove` and `memset`, as an
/// object of its own (its own compilation, so `-fno-builtin` applies to all
/// of it). Its strong hidden symbols are bound in every artifact over the
/// bundled `compiler_rt`'s, whose `ReleaseSmall` versions copy one byte at a
/// time; nothing new is exported (docs/tasks/S4-T18.md).
fn fastmemObject(b: *std.Build, target: std.Build.ResolvedTarget, optimize: std.builtin.OptimizeMode) *std.Build.Step.Compile {
    return b.addObject(.{
        .name = "fastmem",
        .root_module = fastmemModule(b, target, optimize),
    });
}

/// Writes a Zig `--libc` paths file pointing at the Android NDK's sysroot
/// (`$SS_ANDROID_NDK/toolchains/llvm/prebuilt/<host>/sysroot`), or null if
/// `SS_ANDROID_NDK` is unset. API level 29 is an arbitrary modern default;
/// the NDK ships every level from 21 to the current one under the same
/// sysroot, so this is a one-line change if the app needs a different floor.
fn androidLibcFile(b: *std.Build) ?std.Build.LazyPath {
    const ndk_path = b.graph.environ_map.get("SS_ANDROID_NDK") orelse return null;
    const host_tag = switch (@import("builtin").os.tag) {
        .macos => "darwin-x86_64",
        .windows => "windows-x86_64",
        else => "linux-x86_64",
    };
    const sysroot = b.fmt("{s}/toolchains/llvm/prebuilt/{s}/sysroot", .{ ndk_path, host_tag });
    const crt_dir = b.fmt("{s}/usr/lib/aarch64-linux-android/29", .{sysroot});
    const contents = b.fmt(
        \\include_dir={s}/usr/include
        \\sys_include_dir={s}/usr/include
        \\crt_dir={s}
        \\msvc_lib_dir=
        \\kernel32_lib_dir=
        \\gcc_dir=
        \\
    , .{ sysroot, sysroot, crt_dir });
    const write_files = b.addWriteFiles();
    return write_files.add("android-libc.txt", contents);
}

/// Writes a Zig `--libc` paths file pointing at the iPhoneOS SDK reported by
/// `xcrun --sdk iphoneos --show-sdk-path`, or null when this host is not
/// macOS or the SDK is absent. Same mechanism as androidLibcFile: the
/// `include_dir`/`sys_include_dir`/`crt_dir` keys are the libc paths-file
/// format printed by `zig libc`. For a Darwin target Zig derives the SDK root
/// (sysroot, hence libSystem.tbd and the frameworks) from `sys_include_dir`
/// (lib/std/zig/LibCDirs.zig, detectFromInstallation); `crt_dir` is optional.
fn appleIosLibcFile(b: *std.Build) ?std.Build.LazyPath {
    if (@import("builtin").os.tag != .macos) return null;
    var code: u8 = undefined;
    const raw = b.runAllowFail(&.{ "xcrun", "--sdk", "iphoneos", "--show-sdk-path" }, &code, .ignore) catch return null;
    const sdk = std.mem.trim(u8, raw, " \t\r\n");
    if (sdk.len == 0) return null;
    const contents = b.fmt(
        \\include_dir={s}/usr/include
        \\sys_include_dir={s}/usr/include
        \\crt_dir={s}/usr/lib
        \\msvc_lib_dir=
        \\kernel32_lib_dir=
        \\gcc_dir=
        \\
    , .{ sdk, sdk, sdk });
    const write_files = b.addWriteFiles();
    return write_files.add("ios-libc.txt", contents);
}

/// `zig build test-abi`: compile `tests/abi_test.c` against `include/` and
/// link it with a native (host-target) static build of the C ABI library,
/// then run it. Criterion 3 of docs/tasks/S1-T0.md.
fn addAbiTest(
    b: *std.Build,
    step: *std.Build.Step,
    target: std.Build.ResolvedTarget,
    optimize: std.builtin.OptimizeMode,
    contracts_version_options: *std.Build.Step.Options,
) void {
    const native_module = b.createModule(.{
        .root_source_file = b.path("src/interfaces/abi.zig"),
        .target = target,
        .optimize = optimize,
        .link_libc = true,
    });
    layerModules(b, target, optimize).addTo(native_module);
    native_module.addOptions("build_options", contracts_version_options);
    // S4-T18: the harness runs the library on the copy it ships.
    native_module.addObject(fastmemObject(b, target, optimize));
    const native_library = b.addLibrary(.{
        .name = "search_simpli",
        .linkage = .static,
        .root_module = native_module,
    });

    const harness = b.addExecutable(.{
        .name = "abi_test",
        .root_module = b.createModule(.{
            .target = target,
            .optimize = optimize,
            .link_libc = true,
        }),
    });
    harness.root_module.addCSourceFile(.{ .file = b.path("tests/abi_test.c"), .flags = &.{ "-std=c11", "-Wall", "-Wextra" } });
    harness.root_module.addIncludePath(b.path("include"));
    harness.root_module.linkLibrary(native_library);

    const run_harness = b.addRunArtifact(harness);
    step.dependOn(&run_harness.step);
}
