# E5 (diagnostic bisect only, never a candidate): E4, and the writer's profile made dead (no record computed, no
# section encoded or read back), so only the read path's own changes (the open's binding, scope's fields) remain.
import sys,runpy
runpy.run_path(__file__.replace('e5.py','e4.py'))
D=sys.argv[1]+'/zig/'
def sub(p,a,b,n=1):
    s=open(D+p).read(); assert s.count(a)==n,(p,a,s.count(a)); open(D+p,'w').write(s.replace(a,b))
sub('src/core/apply.zig','        if (options.profile) profile_slot: {','        if (false) profile_slot: {')
sub('src/core/apply.zig','if (options.profile) &kept else null) catch','null) catch')
sub('src/core/apply.zig','const profile_encoded: ?[]const u8 = if (options.profile) try profile_section.encode(allocator, profile_inputs) else null;','const profile_encoded: ?[]const u8 = null;')
sub('src/core/apply.zig','            previous_profile = try loadProfileSection(allocator, io, dir.?, opened.metadata.meta);','            previous_profile = null;')
