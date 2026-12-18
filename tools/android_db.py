"""Android framework signature database backed by Robolectric android-all jar (API 36) via HTTP Range."""
import os, sys, struct, zlib, pickle, urllib.request, time, json

CACHE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "android_ref")
JAR_URL = "https://repo1.maven.org/maven2/org/robolectric/android-all/16-robolectric-13921718-2/android-all-16-robolectric-13921718-2.jar"
CD_PICKLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "robo_entries.pkl")

os.makedirs(CACHE_DIR + "/classes", exist_ok=True)
_entries = None
_remote_cache = {}

def entries():
    global _entries
    if _entries is None:
        _entries = pickle.load(open(CD_PICKLE, "rb"))
    return _entries

def _read_range(a, b):
    for attempt in range(5):
        try:
            req = urllib.request.Request(JAR_URL, headers={"Range": f"bytes={a}-{b}", "User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.read()
        except Exception as e:
            if attempt == 4:
                raise
            time.sleep(1 + attempt)

def fetch_class_bytes(internal_name):
    """internal_name like 'android/app/Activity' (no .class)."""
    p = os.path.join(CACHE_DIR, "classes", internal_name + ".class")
    if os.path.exists(p):
        return open(p, "rb").read()
    entry = None
    for e in entries():
        if e[0] == internal_name + ".class":
            entry = e
            break
    if entry is None:
        raise KeyError("class not in android-all jar: " + internal_name)
    fn, lo, csize, usize, comp, flag = entry
    # fetch local header + compressed data + slack
    ln = len(internal_name) + 6
    raw = _read_range(lo, lo + 30 + ln + 64 + csize + 8)
    if raw[:4] != b"PK\x03\x04":
        raise ValueError("bad local header for " + internal_name)
    fnl, exl = struct.unpack_from("<HH", raw, 26)
    start = 30 + fnl + exl
    data = raw[start:start + csize]
    if comp == 0:
        out = data
    elif comp == 8:
        out = zlib.decompress(data, -15)
    else:
        raise ValueError("unsupported compression %d" % comp)
    if len(out) != usize:
        raise ValueError("size mismatch for %s: %d vs %d" % (internal_name, len(out), usize))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        f.write(out)
    return out

def has_class(internal_name):
    return any(e[0] == internal_name + ".class" for e in entries())

# ---------------- class file parser ----------------
class ClassInfo:
    __slots__ = ("internal", "name", "super_name", "interfaces", "access", "methods", "fields", "is_interface", "source_file")
    def __init__(self):
        self.internal = ""
        self.name = ""
        self.super_name = None
        self.interfaces = []
        self.access = 0
        self.methods = {}
        self.fields = {}
        self.is_interface = False
        self.source_file = None

def _decode_mutf8(b):
    # quick decode for class names/descriptors (ASCII mostly)
    try:
        return b.decode("utf-8")
    except Exception:
        return b.replace(b"\xc0\x80", b"\x00").decode("utf-8", "replace")

def parse_class(data):
    if data[:4] != b"\xca\xfe\xba\xbe":
        raise ValueError("not a class file")
    minor, major, cp_count = struct.unpack_from(">HHH", data, 4)
    pos = 10
    cp = [None] * cp_count
    i = 1
    while i < cp_count:
        tag = data[pos]; pos += 1
        if tag == 1:
            ln = struct.unpack_from(">H", data, pos)[0]; pos += 2
            cp[i] = ("utf8", _decode_mutf8(data[pos:pos + ln])); pos += ln
        elif tag in (3, 4):
            cp[i] = ("num", struct.unpack_from(">I", data, pos)[0]); pos += 4
        elif tag in (5, 6):
            cp[i] = ("long", struct.unpack_from(">Q", data, pos)[0]); pos += 8; i += 1
        elif tag in (7, 8, 16, 19, 20):
            cp[i] = (tag, struct.unpack_from(">H", data, pos)[0]); pos += 2
        elif tag in (9, 10, 11, 12, 17, 18):
            cp[i] = (tag, struct.unpack_from(">HH", data, pos)); pos += 4
        elif tag == 15:
            pos += 3
        else:
            raise ValueError("bad cp tag %d" % tag)
        i += 1
    def utf(idx):
        return cp[idx][1]
    def cls_name(idx):
        return utf(cp[idx][1])
    access, this_c, super_c, if_count = struct.unpack_from(">HHHH", data, pos); pos += 8
    ci = ClassInfo()
    ci.access = access
    ci.is_interface = bool(access & 0x0200)
    ci.internal = cls_name(this_c)
    ci.name = ci.internal.replace("/", ".")
    ci.super_name = cls_name(super_c) if super_c else None
    ci.interfaces = [cls_name(struct.unpack_from(">H", data, pos + 2 * k)[0]) for k in range(if_count)]
    pos += 2 * if_count
    fc = struct.unpack_from(">H", data, pos)[0]; pos += 2
    for _ in range(fc):
        fa, fn, fd, ac = struct.unpack_from(">HHHH", data, pos); pos += 8
        name = utf(fn); desc = utf(fd)
        ci.fields[name] = (desc, fa)
        for _ in range(ac):
            an, al = struct.unpack_from(">HI", data, pos); pos += 6 + al
    mc = struct.unpack_from(">H", data, pos)[0]; pos += 2
    for _ in range(mc):
        ma, mn, md, ac = struct.unpack_from(">HHHH", data, pos); pos += 8
        name = utf(mn); desc = utf(md)
        ci.methods.setdefault(name, []).append((desc, ma))
        for _ in range(ac):
            an, al = struct.unpack_from(">HI", data, pos)
            if utf(an) == "SourceFile" and al >= 2:
                ci.source_file = utf(struct.unpack_from(">H", data, pos + 6)[0])
            pos += 6 + al
    return ci

_class_cache = {}
def get_class(internal_name):
    """internal_name with slashes, e.g. 'android/app/Activity' or 'java/lang/Object'."""
    if internal_name in _class_cache:
        return _class_cache[internal_name]
    # normalize array descriptors -> Object-ish? caller shouldn't
    data = fetch_class_bytes(internal_name)
    ci = parse_class(data)
    _class_cache[internal_name] = ci
    return ci

def desc_to_internal(desc):
    if desc.startswith("L") and desc.endswith(";"):
        return desc[1:-1]
    return None

def parse_method_desc(desc):
    assert desc[0] == "("
    j = desc.index(")")
    params = []
    i = 1
    while i < j:
        t, i = parse_type_desc(desc, i)
        params.append(t)
    ret, _ = parse_type_desc(desc, j + 1)
    return params, ret

def parse_type_desc(desc, i):
    c = desc[i]
    if c == "[":
        t, j = parse_type_desc(desc, i + 1)
        return desc[i:j], j
    if c == "L":
        j = desc.index(";", i)
        return desc[i:j + 1], j + 1
    return c, i + 1

if __name__ == "__main__":
    for n in sys.argv[1:]:
        ci = get_class(n)
        print(ci.name, "extends", ci.super_name, "implements", ci.interfaces, "methods", sum(len(v) for v in ci.methods.values()))
