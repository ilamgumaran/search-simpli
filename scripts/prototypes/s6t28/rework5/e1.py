# S6-T28 rework 5, ruling Y3, experiment E1 (python3 -I e1.py COPY, by mkasm.sh): core/profile_section.zig as a module of its own, ReleaseFast in a ReleaseSmall build (as profile.zig).
import sys,re
D=sys.argv[1]+'/zig/'
def sub(p,a,b,n=1):
    s=open(D+p).read(); assert s.count(a)==n,(p,a,s.count(a)); open(D+p,'w').write(s.replace(a,b))
sub('src/core/apply.zig','@import("profile_section.zig")','@import("profile_section")')
sub('src/core/scope.zig','@import("profile_section.zig")','@import("profile_section")')
sub('src/core/core.zig','@import("profile_section.zig")','@import("profile_section")')
sub('src/core/profile_section.zig','const checksum = @import("checksum.zig");','const checksum = @import("core").checksum;')
sub('build.zig','    core.addImport("profile", profileModule(b, target, optimize, core));','''    core.addImport("profile", profileModule(b, target, optimize, core));
    const ps = b.createModule(.{ .root_source_file = b.path("src/core/profile_section.zig"), .target = target,
        .optimize = if (optimize == .ReleaseSmall) .ReleaseFast else optimize });
    ps.addImport("core", core); ps.addImport("profile", core.import_table.get("profile").?);
    core.addImport("profile_section", ps);''')
