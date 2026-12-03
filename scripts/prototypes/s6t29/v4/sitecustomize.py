# S6-T29 rework 1 (V4): at exit, record which search_simpli library images this Python process had loaded.
import atexit, ctypes, hashlib, os
def _record():
    try:
        libc = ctypes.CDLL(None)
        libc._dyld_image_count.restype = ctypes.c_uint32
        libc._dyld_get_image_name.restype = ctypes.c_char_p
        names = [libc._dyld_get_image_name(i).decode() for i in range(libc._dyld_image_count())]
        hits = [n for n in names if "search_simpli" in n]
        with open(os.environ["V4_LOADED_LOG"], "a") as f:
            for n in hits:
                f.write(f"{os.getpid()} {hashlib.sha256(open(n, 'rb').read()).hexdigest()[:16]} {n}\n")
            if not hits:
                f.write(f"{os.getpid()} none\n")
    except Exception as e:
        pass
atexit.register(_record)
