# E4 (diagnostic bisect only, never a candidate): E1, and the two profile entry points of the ABI made to return at
# once, so that the profile's operations (ops, service) are dead code in the library.
import sys,runpy
runpy.run_path(__file__.replace('e4.py','e1.py'))
D=sys.argv[1]+'/zig/'
def sub(p,a,b,n=1):
    s=open(D+p).read(); assert s.count(a)==n,(p,a,s.count(a)); open(D+p,'w').write(s.replace(a,b))
sub('src/interfaces/abi.zig','    return runOperation("ss_profile", h, request_json, ops.profileOf);','    _ = h; _ = request_json; return null;')
sub('src/interfaces/abi.zig','    return runOperation("ss_folder_profile", h, request_json, ops.folderProfile);','    _ = h; _ = request_json; return null;')
