"""Minimal but complete DEX writer + Dalvik instruction encoder (dex 035)."""
import struct, hashlib, zlib

NO_INDEX = 0xFFFFFFFF

# access flags
ACC_PUBLIC = 0x1
ACC_PRIVATE = 0x2
ACC_PROTECTED = 0x4
ACC_STATIC = 0x8
ACC_FINAL = 0x10
ACC_SYNCHRONIZED = 0x20
ACC_BRIDGE = 0x40
ACC_VARARGS = 0x80
ACC_NATIVE = 0x100
ACC_INTERFACE = 0x200
ACC_ABSTRACT = 0x400
ACC_STRICT = 0x800
ACC_SYNTHETIC = 0x1000
ACC_ANNOTATION = 0x2000
ACC_ENUM = 0x4000
ACC_CONSTRUCTOR = 0x10000
ACC_DECLARED_SYNCHRONIZED = 0x20000


def uleb128(v):
    out = bytearray()
    while True:
        b = v & 0x7F
        v >>= 7
        if v:
            b |= 0x80
        out.append(b)
        if not v:
            return bytes(out)


def sleb128(v):
    out = bytearray()
    more = True
    while more:
        b = v & 0x7F
        v >>= 7
        if (v == 0 and (b & 0x40) == 0) or (v == -1 and (b & 0x40) != 0):
            more = False
        else:
            b |= 0x80
        out.append(b)
    return bytes(out)


def mutf8(s):
    out = bytearray()
    for ch in s:
        c = ord(ch)
        if c != 0 and c <= 0x7F:
            out.append(c)
        elif c <= 0x7FF:
            out.append(0xC0 | ((c >> 6) & 0x1F))
            out.append(0x80 | (c & 0x3F))
        else:
            # encode UTF-16 code units (handles surrogate pairs naturally if we process raw units)
            if c > 0xFFFF:
                c -= 0x10000
                units = [0xD800 + (c >> 10), 0xDC00 + (c & 0x3FF)]
            else:
                units = [c]
            for u in units:
                out.append(0xE0 | ((u >> 12) & 0x0F))
                out.append(0x80 | ((u >> 6) & 0x3F))
                out.append(0x80 | (u & 0x3F))
    return bytes(out)


def utf16_len(s):
    return len(s.encode("utf-16-le")) // 2


def shorty_char(desc):
    return "L" if desc[0] in "L[" else desc[0]


def shorty_of(ret, params):
    return shorty_char(ret) + "".join(shorty_char(p) for p in params)


def split_method_desc(desc):
    """'(ILjava/lang/String;)V' -> (['I','Ljava/lang/String;'], 'V')"""
    assert desc[0] == "("
    j = desc.index(")")
    params = []
    i = 1
    while i < j:
        t, i = _parse_type(desc, i)
        params.append(t)
    ret, k = _parse_type(desc, j + 1)
    assert k == len(desc)
    return params, ret


def _parse_type(desc, i):
    c = desc[i]
    if c == "[":
        t, j = _parse_type(desc, i + 1)
        return desc[i:j], j
    if c == "L":
        j = desc.index(";", i)
        return desc[i:j + 1], j + 1
    return c, i + 1


def type_is_wide(desc):
    return desc in ("J", "D")


def type_is_ref(desc):
    return desc[0] in "L["


class Label:
    __slots__ = ("name", "pos")
    _counter = 0
    def __init__(self, name="L"):
        Label._counter += 1
        self.name = "%s_%d" % (name, Label._counter)
        self.pos = None
    def __repr__(self):
        return "<%s>" % self.name


class Insn:
    """Numeric-register Dalvik instruction. args interpretation depends on fmt."""
    __slots__ = ("op", "fmt", "args", "name", "target")
    def __init__(self, op, fmt, args=(), name="", target=None):
        self.op = op
        self.fmt = fmt
        self.args = args
        self.name = name
        self.target = target
    def size(self):
        return FMT_UNITS[self.fmt]
    def encode(self, addr, labels, resolver):
        op = self.op
        f = self.fmt
        a = self.args
        if f == "10x":
            return struct.pack("<H", op)
        if f == "12x":
            A, B = a
            return struct.pack("<H", op | (A << 8) | (B << 12))
        if f == "11n":
            A, lit = a
            return struct.pack("<H", op | (A << 8) | ((lit & 0xF) << 12))
        if f == "11x":
            return struct.pack("<HH", op | ((a[0] & 0xFF) << 8), 0)[:2]
        if f == "10t":
            off = labels[self.target] - addr
            return struct.pack("<Hb", op, off)
        if f == "20t":
            off = labels[self.target] - addr
            return struct.pack("<Hh", op, off)
        if f == "22x":
            A, B = a
            return struct.pack("<HH", op | (A << 8), B)
        if f == "21t":
            A, = a
            off = labels[self.target] - addr
            return struct.pack("<Hh", op | (A << 8), off)
        if f == "21s":
            A, lit = a
            return struct.pack("<Hh", op | (A << 8), lit)
        if f == "21h":
            A, lit = a
            return struct.pack("<HH", op | (A << 8), (lit >> 16) & 0xFFFF)
        if f == "21c":
            A, ref = a
            idx = resolver(ref)
            return struct.pack("<HH", op | (A << 8), idx)
        if f == "23x":
            A, B, C = a
            return struct.pack("<HHH", op | (A << 8), (B & 0xFF) | ((C & 0xFF) << 8), 0)[:4]
        if f == "22t":
            A, B = a
            off = labels[self.target] - addr
            return struct.pack("<Hh", op | (A << 8) | (B << 12), off)
        if f == "22s":
            A, B, lit = a
            return struct.pack("<Hh", op | (A << 8) | (B << 12), lit)
        if f == "22c":
            A, B, ref = a
            idx = resolver(ref)
            return struct.pack("<HH", op | (A << 8) | (B << 12), idx)
        if f == "30t":
            off = labels[self.target] - addr
            return struct.pack("<HHH", op, off & 0xFFFF, (off >> 16) & 0xFFFF)
        if f == "32x":
            A, B = a
            return struct.pack("<HHH", op, A, B)
        if f == "31i":
            A, lit = a
            v = lit & 0xFFFFFFFF
            return struct.pack("<HHH", op | (A << 8), v & 0xFFFF, (v >> 16) & 0xFFFF)
        if f == "31c":
            A, ref = a
            idx = resolver(ref)
            return struct.pack("<HHH", op | (A << 8), idx & 0xFFFF, (idx >> 16) & 0xFFFF)
        if f == "35c":
            regs, ref = a
            idx = resolver(ref)
            argc = len(regs)
            r = list(regs) + [0] * (5 - argc)
            u0 = op | ((r[4] & 0xF) << 8) | ((argc & 0xF) << 12)
            u2 = (r[0] & 0xF) | ((r[1] & 0xF) << 4) | ((r[2] & 0xF) << 8) | ((r[3] & 0xF) << 12)
            return struct.pack("<HHH", u0, idx, u2)
        if f == "3rc":
            start, count, ref = a
            idx = resolver(ref)
            return struct.pack("<HHH", op | ((count & 0xFF) << 8), idx, start & 0xFFFF)
        if f == "51l":
            A, lit = a
            v = lit & 0xFFFFFFFFFFFFFFFF
            return struct.pack("<HHHHH", op | ((A & 0xFF) << 8), v & 0xFFFF, (v >> 16) & 0xFFFF, (v >> 32) & 0xFFFF, (v >> 48) & 0xFFFF)
        raise ValueError("encode fmt " + f)

FMT_UNITS = {
    "10x": 1, "12x": 1, "11n": 1, "11x": 1, "10t": 1,
    "20t": 2, "22x": 2, "21t": 2, "21s": 2, "21h": 2, "21c": 2, "23x": 2,
    "22b": 2, "22t": 2, "22s": 2, "22c": 2,
    "30t": 3, "32x": 3, "31i": 3, "31t": 3, "31c": 3, "35c": 3, "3rc": 3, "51l": 5,
}

# opcode tables
OP = {
    "nop": (0x00, "10x"),
    "move": (0x01, "12x"), "move/from16": (0x02, "22x"), "move/16": (0x03, "32x"),
    "move-wide": (0x04, "12x"), "move-wide/from16": (0x05, "22x"), "move-wide/16": (0x06, "32x"),
    "move-object": (0x07, "12x"), "move-object/from16": (0x08, "22x"), "move-object/16": (0x09, "32x"),
    "move-result": (0x0A, "11x"), "move-result-wide": (0x0B, "11x"), "move-result-object": (0x0C, "11x"),
    "move-exception": (0x0D, "11x"),
    "return-void": (0x0E, "10x"), "return": (0x0F, "11x"), "return-wide": (0x10, "11x"), "return-object": (0x11, "11x"),
    "const/4": (0x12, "11n"), "const/16": (0x13, "21s"), "const": (0x14, "31i"), "const/high16": (0x15, "21h"),
    "const-wide/16": (0x16, "21s"), "const-wide/32": (0x17, "31i"), "const-wide": (0x18, "51l"),
    "const-string": (0x1A, "21c"), "const-string/jumbo": (0x1B, "31c"), "const-class": (0x1C, "21c"),
    "check-cast": (0x1F, "21c"), "instance-of": (0x20, "22c"), "array-length": (0x21, "12x"),
    "new-instance": (0x22, "21c"), "new-array": (0x23, "22c"), "throw": (0x27, "11x"),
    "goto": (0x28, "10t"), "goto/16": (0x29, "20t"), "goto/32": (0x2A, "30t"),
    "cmpl-float": (0x2D, "23x"), "cmpg-float": (0x2E, "23x"), "cmpl-double": (0x2F, "23x"),
    "cmpg-double": (0x30, "23x"), "cmp-long": (0x31, "23x"),
    "if-eq": (0x32, "22t"), "if-ne": (0x33, "22t"), "if-lt": (0x34, "22t"), "if-ge": (0x35, "22t"),
    "if-gt": (0x36, "22t"), "if-le": (0x37, "22t"),
    "if-eqz": (0x38, "21t"), "if-nez": (0x39, "21t"), "if-ltz": (0x3A, "21t"), "if-gez": (0x3B, "21t"),
    "if-gtz": (0x3C, "21t"), "if-lez": (0x3D, "21t"),
    "aget": (0x44, "23x"), "aget-wide": (0x45, "23x"), "aget-object": (0x46, "23x"),
    "aget-boolean": (0x47, "23x"), "aget-byte": (0x48, "23x"), "aget-char": (0x49, "23x"), "aget-short": (0x4A, "23x"),
    "aput": (0x4B, "23x"), "aput-wide": (0x4C, "23x"), "aput-object": (0x4D, "23x"),
    "aput-boolean": (0x4E, "23x"), "aput-byte": (0x4F, "23x"), "aput-char": (0x50, "23x"), "aput-short": (0x51, "23x"),
    "iget": (0x52, "22c"), "iget-wide": (0x53, "22c"), "iget-object": (0x54, "22c"), "iget-boolean": (0x55, "22c"),
    "iget-byte": (0x56, "22c"), "iget-char": (0x57, "22c"), "iget-short": (0x58, "22c"),
    "iput": (0x59, "22c"), "iput-wide": (0x5A, "22c"), "iput-object": (0x5B, "22c"), "iput-boolean": (0x5C, "22c"),
    "iput-byte": (0x5D, "22c"), "iput-char": (0x5E, "22c"), "iput-short": (0x5F, "22c"),
    "sget": (0x60, "21c"), "sget-wide": (0x61, "21c"), "sget-object": (0x62, "21c"), "sget-boolean": (0x63, "21c"),
    "sget-byte": (0x64, "21c"), "sget-char": (0x65, "21c"), "sget-short": (0x66, "21c"),
    "sput": (0x67, "21c"), "sput-wide": (0x68, "21c"), "sput-object": (0x69, "21c"), "sput-boolean": (0x6A, "21c"),
    "sput-byte": (0x6B, "21c"), "sput-char": (0x6C, "21c"), "sput-short": (0x6D, "21c"),
    "invoke-virtual": (0x6E, "35c"), "invoke-super": (0x6F, "35c"), "invoke-direct": (0x70, "35c"),
    "invoke-static": (0x71, "35c"), "invoke-interface": (0x72, "35c"),
    "invoke-virtual/range": (0x74, "3rc"), "invoke-super/range": (0x75, "3rc"), "invoke-direct/range": (0x76, "3rc"),
    "invoke-static/range": (0x77, "3rc"), "invoke-interface/range": (0x78, "3rc"),
    "neg-int": (0x7B, "12x"), "not-int": (0x7C, "12x"), "neg-long": (0x7D, "12x"), "not-long": (0x7E, "12x"),
    "neg-float": (0x7F, "12x"), "neg-double": (0x80, "12x"),
    "int-to-long": (0x81, "12x"), "int-to-float": (0x82, "12x"), "int-to-double": (0x83, "12x"),
    "long-to-int": (0x84, "12x"), "long-to-float": (0x85, "12x"), "long-to-double": (0x86, "12x"),
    "float-to-int": (0x87, "12x"), "float-to-long": (0x88, "12x"), "float-to-double": (0x89, "12x"),
    "double-to-int": (0x8A, "12x"), "double-to-long": (0x8B, "12x"), "double-to-float": (0x8C, "12x"),
    "int-to-byte": (0x8D, "12x"), "int-to-char": (0x8E, "12x"), "int-to-short": (0x8F, "12x"),
    "add-int": (0x90, "23x"), "sub-int": (0x91, "23x"), "mul-int": (0x92, "23x"), "div-int": (0x93, "23x"),
    "rem-int": (0x94, "23x"), "and-int": (0x95, "23x"), "or-int": (0x96, "23x"), "xor-int": (0x97, "23x"),
    "shl-int": (0x98, "23x"), "shr-int": (0x99, "23x"), "ushr-int": (0x9A, "23x"),
    "add-long": (0x9B, "23x"), "sub-long": (0x9C, "23x"), "mul-long": (0x9D, "23x"), "div-long": (0x9E, "23x"),
    "rem-long": (0x9F, "23x"), "and-long": (0xA0, "23x"), "or-long": (0xA1, "23x"), "xor-long": (0xA2, "23x"),
    "shl-long": (0xA3, "23x"), "shr-long": (0xA4, "23x"), "ushr-long": (0xA5, "23x"),
    "add-float": (0xA6, "23x"), "sub-float": (0xA7, "23x"), "mul-float": (0xA8, "23x"), "div-float": (0xA9, "23x"), "rem-float": (0xAA, "23x"),
    "add-double": (0xAB, "23x"), "sub-double": (0xAC, "23x"), "mul-double": (0xAD, "23x"), "div-double": (0xAE, "23x"), "rem-double": (0xAF, "23x"),
}


def I(name, *args, target=None):
    op, fmt = OP[name]
    return Insn(op, fmt, args, name, target)


class TryBlock:
    __slots__ = ("start", "end", "handlers")
    def __init__(self, start, end, handlers):
        self.start = start
        self.end = end
        self.handlers = handlers  # list of (type_desc or None, Label)


class Code:
    """Concrete method code: list of Insn and Label, numeric registers."""
    def __init__(self, registers_size, ins_size, outs_size, items, tries=None):
        self.registers_size = registers_size
        self.ins_size = ins_size
        self.outs_size = outs_size
        self.items = items  # Insn or Label
        self.tries = tries or []
        # layout
        self.labels = {}
        addr = 0
        for it in items:
            if isinstance(it, Label):
                self.labels[it] = addr
            else:
                addr += it.size()
        self.insns_size = addr
        # verify labels are in bounds
        for k, v in self.labels.items():
            if v > addr:
                raise ValueError("label past end: %r" % k)
    def normalize_tries(self):
        """DEX try_items must be sorted and non-overlapping. Our compiler emits one
        TryBlock per source try statement, so nested try/catch produces overlapping
        ranges. Split intervals at every boundary and merge active handlers
        innermost-to-outermost so the resulting try_items are disjoint and valid."""
        entries = []
        for tb in self.tries:
            s = self.labels[tb.start]
            e = self.labels[tb.end]
            if e <= s:
                continue
            typed = []
            catchall = None
            for (t, l) in tb.handlers:
                if t is None:
                    catchall = l
                else:
                    typed.append((t, l))
            entries.append((s, e, typed, catchall, len(entries)))
        if not entries:
            return []
        points = set()
        for (s, e, _, _, _) in entries:
            points.add(s); points.add(e)
        pts = sorted(p for p in points if 0 <= p <= self.insns_size)
        segs = []
        for i in range(len(pts) - 1):
            a = pts[i]; b = pts[i + 1]
            if b <= a:
                continue
            active = [en for en in entries if en[0] <= a and b <= en[1]]
            if not active:
                continue
            # innermost first: smaller range first; for equal ranges, later-defined try is inner
            active.sort(key=lambda en: (en[1] - en[0], -en[4]))
            typed = []
            seen = set()
            catchall = None
            for (_, _, tl, ca, _) in active:
                for (t, l) in tl:
                    if t not in seen:
                        seen.add(t)
                        typed.append((t, l))
                if ca is not None:
                    catchall = ca
                    break
            if not typed and catchall is None:
                continue
            handlers = list(typed)
            if catchall is not None:
                handlers.append((None, catchall))
            segs.append((a, b, handlers))
        # merge adjacent segments with identical handlers
        merged = []
        for (a, b, hs) in segs:
            if merged and merged[-1][1] == a and merged[-1][2] == hs:
                merged[-1] = (merged[-1][0], b, hs)
            else:
                merged.append((a, b, hs))
        return merged

    def encode(self, resolver, type_resolver):
        insns = bytearray()
        addr = 0
        for it in self.items:
            if isinstance(it, Label):
                continue
            b = it.encode(addr, self.labels, resolver)
            insns.extend(b)
            addr += it.size()
        assert addr == self.insns_size
        out = bytearray()
        tries = self.normalize_tries()
        out.extend(struct.pack("<HHHHII", self.registers_size, self.ins_size, self.outs_size, len(tries), 0, self.insns_size))
        out.extend(insns)
        if tries:
            if self.insns_size % 2 == 1:
                out.extend(b"\x00\x00")
            # build encoded handlers list
            handled = bytearray()
            try_encoded = bytearray()
            prefix_len = len(uleb128(len(tries)))
            for (s, e, handlers) in tries:
                cnt = e - s
                if cnt <= 0 or cnt > 0xFFFF:
                    raise ValueError("bad try range %d..%d" % (s, e))
                hoff = prefix_len + len(handled)
                # handlers: list of (type_desc or None, Label); catch-all must be last
                typed = [(t, l) for (t, l) in handlers if t is not None]
                catchall = None
                for (t, l) in handlers:
                    if t is None:
                        catchall = l
                if catchall is not None:
                    handled.extend(sleb128(-len(typed)))
                else:
                    handled.extend(sleb128(len(typed)))
                for (t, l) in typed:
                    handled.extend(uleb128(type_resolver(t)))
                    handled.extend(uleb128(self.labels[l]))
                if catchall is not None:
                    handled.extend(uleb128(self.labels[catchall]))
                try_encoded.extend(struct.pack("<IHH", s, cnt, hoff))
            out.extend(try_encoded)
            out.extend(uleb128(len(tries)))
            out.extend(handled)
        return bytes(out)


class DexField:
    __slots__ = ("access", "name", "desc")
    def __init__(self, access, name, desc):
        self.access = access
        self.name = name
        self.desc = desc


class DexMethod:
    __slots__ = ("access", "name", "desc", "code")
    def __init__(self, access, name, desc, code=None):
        self.access = access
        self.name = name
        self.desc = desc
        self.code = code


class DexClass:
    def __init__(self, desc, access, super_desc, interfaces=(), source_file=None):
        self.desc = desc
        self.access = access
        self.super_desc = super_desc
        self.interfaces = list(interfaces)
        self.source_file = source_file
        self.fields = []
        self.methods = []
    def add_field(self, access, name, desc):
        f = DexField(access, name, desc)
        self.fields.append(f)
        return f
    def add_method(self, access, name, desc, code=None):
        m = DexMethod(access, name, desc, code)
        self.methods.append(m)
        return m


class DexWriter:
    def __init__(self, classes):
        self.classes = sorted(classes, key=lambda c: c.desc)
        # collect strings/types/protos/fields/methods
        strings = set()
        types = set()
        protos = set()
        fields = set()
        methods = set()
        def add_type(t):
            strings.add(t); types.add(t)
        def add_proto(desc):
            params, ret = split_method_desc(desc)
            add_type(ret)
            for p in params:
                add_type(p)
            strings.add(shorty_of(ret, params))
            protos.add((ret, tuple(params)))
        for c in self.classes:
            add_type(c.desc)
            if c.super_desc:
                add_type(c.super_desc)
            for it in c.interfaces:
                add_type(it)
            if c.source_file:
                strings.add(c.source_file)
            for f in c.fields:
                add_type(f.desc); strings.add(f.name)
                fields.add((c.desc, f.name, f.desc))
            for m in c.methods:
                strings.add(m.name); add_proto(m.desc)
                methods.add((c.desc, m.name, m.desc))
        # collect refs from code
        self.type_lists = set()
        for c in self.classes:
            if c.interfaces:
                self.type_lists.add(tuple(c.interfaces))
        for (ret, params) in protos:
            if params:
                self.type_lists.add(tuple(params))
        refs = []
        for c in self.classes:
            for m in c.methods:
                if m.code is None:
                    continue
                for it in m.code.items:
                    if isinstance(it, Label):
                        continue
                    if it.fmt in ("21c", "22c", "31c", "35c", "3rc"):
                        ref = it.args[-1]
                        refs.append(ref)
                        kind = ref[0]
                        if kind == "string":
                            strings.add(ref[1])
                        elif kind == "type":
                            add_type(ref[1])
                        elif kind == "field":
                            add_type(ref[1]); strings.add(ref[2]); add_type(ref[3])
                            fields.add((ref[1], ref[2], ref[3]))
                        elif kind == "method":
                            add_type(ref[1]); strings.add(ref[2]); add_proto(ref[3])
                            methods.add((ref[1], ref[2], ref[3]))
                        else:
                            raise ValueError("bad ref %r" % (ref,))
                for tb in m.code.tries:
                    for (t, l) in tb.handlers:
                        if t is not None:
                            add_type(t)
        # sort pools
        self.strings = sorted(strings, key=lambda s: s.encode("utf-16-be"))
        self.s_idx = {s: i for i, s in enumerate(self.strings)}
        self.types = sorted(types, key=lambda t: self.s_idx[t])
        self.t_idx = {t: i for i, t in enumerate(self.types)}
        self.protos = sorted(protos, key=lambda p: (self.t_idx[p[0]], tuple(self.t_idx[x] for x in p[1])))
        self.p_idx = {p: i for i, p in enumerate(self.protos)}
        self.fields = sorted(fields, key=lambda f: (self.t_idx[f[0]], self.s_idx[f[1]], self.t_idx[f[2]]))
        self.f_idx = {f: i for i, f in enumerate(self.fields)}
        self.methods = sorted(methods, key=lambda m: (self.t_idx[m[0]], self.s_idx[m[1]], self.p_idx[(split_method_desc(m[2])[1], tuple(split_method_desc(m[2])[0]))]))
        self.m_idx = {m: i for i, m in enumerate(self.methods)}
        iface_lists = set(tuple(c.interfaces) for c in self.classes if c.interfaces)
        param_lists = set(params for (ret, params) in self.protos if params)
        self.type_lists = sorted(iface_lists | param_lists, key=lambda tl: tuple(self.t_idx[t] for t in tl))

    def _resolve_insn_ref(self, ref):
        k = ref[0]
        if k == "string":
            return self.s_idx[ref[1]]
        if k == "type":
            return self.t_idx[ref[1]]
        if k == "field":
            return self.f_idx[(ref[1], ref[2], ref[3])]
        if k == "method":
            return self.m_idx[(ref[1], ref[2], ref[3])]
        raise ValueError("ref " + repr(ref))

    def build(self):
        # layout
        header_size = 112
        str_ids_off = header_size
        type_ids_off = str_ids_off + len(self.strings) * 4
        proto_ids_off = type_ids_off + len(self.types) * 4
        field_ids_off = proto_ids_off + len(self.protos) * 12
        method_ids_off = field_ids_off + len(self.fields) * 8
        class_defs_off = method_ids_off + len(self.methods) * 8
        data_off_raw = class_defs_off + len(self.classes) * 32
        data_off = (data_off_raw + 3) & ~3
        data = bytearray()
        def cur():
            return data_off + len(data)
        def align4():
            while len(data) % 4:
                data.append(0)
        # 1. type lists
        type_list_offs = {}
        first_type_list_off = 0
        for tl in self.type_lists:
            align4()
            off = cur()
            if first_type_list_off == 0:
                first_type_list_off = off
            type_list_offs[tl] = off
            data.extend(struct.pack("<I", len(tl)))
            for t in tl:
                data.extend(struct.pack("<H", self.t_idx[t]))
        # 2. string data
        align4()
        first_string_off = cur()
        string_data_offs = []
        for s in self.strings:
            string_data_offs.append(cur())
            data.extend(uleb128(utf16_len(s)))
            data.extend(mutf8(s))
            data.append(0)
        # 3. code items
        code_offs = {}  # id(method) -> off
        first_code_off = 0
        code_items = []
        for c in self.classes:
            for m in c.methods:
                if m.code is not None:
                    code_items.append(m)
        for m in code_items:
            align4()
            off = cur()
            if first_code_off == 0:
                first_code_off = off
            raw = m.code.encode(self._resolve_insn_ref, lambda t: self.t_idx[t])
            code_offs[id(m)] = off
            data.extend(raw)
        # 4. class data
        class_data_offs = {}
        first_class_data_off = 0
        for c in self.classes:
            # ensure code built for all methods
            static_fields = sorted([f for f in c.fields if f.access & ACC_STATIC], key=lambda f: self.f_idx[(c.desc, f.name, f.desc)])
            inst_fields = sorted([f for f in c.fields if not (f.access & ACC_STATIC)], key=lambda f: self.f_idx[(c.desc, f.name, f.desc)])
            direct = []
            virtual = []
            for m in c.methods:
                is_direct = bool(m.access & (ACC_STATIC | ACC_PRIVATE | ACC_CONSTRUCTOR)) or m.name in ("<init>", "<clinit>")
                (direct if is_direct else virtual).append(m)
            key = lambda m: self.m_idx[(c.desc, m.name, m.desc)]
            direct.sort(key=key)
            virtual.sort(key=key)
            if not (static_fields or inst_fields or direct or virtual):
                class_data_offs[c.desc] = 0
                continue
            off = cur()
            if first_class_data_off == 0:
                first_class_data_off = off
            class_data_offs[c.desc] = off
            buf = bytearray()
            buf.extend(uleb128(len(static_fields)))
            buf.extend(uleb128(len(inst_fields)))
            buf.extend(uleb128(len(direct)))
            buf.extend(uleb128(len(virtual)))
            def enc_fields(fl):
                idx = 0
                for f in fl:
                    fi = self.f_idx[(c.desc, f.name, f.desc)]
                    buf.extend(uleb128(fi - idx)); idx = fi
                    buf.extend(uleb128(f.access))
            def enc_methods(ml):
                idx = 0
                for m in ml:
                    mi = self.m_idx[(c.desc, m.name, m.desc)]
                    buf.extend(uleb128(mi - idx)); idx = mi
                    buf.extend(uleb128(m.access))
                    buf.extend(uleb128(code_offs.get(id(m), 0)))
            enc_fields(static_fields)
            enc_fields(inst_fields)
            enc_methods(direct)
            enc_methods(virtual)
            data.extend(buf)
        # 5. map list
        align4()
        map_off = cur()
        map_entries = []
        def madd(t, count, off):
            if count > 0:
                map_entries.append((off, t, count))
        madd(0x0000, 1, 0)
        madd(0x0001, len(self.strings), str_ids_off)
        madd(0x0002, len(self.types), type_ids_off)
        madd(0x0003, len(self.protos), proto_ids_off)
        madd(0x0004, len(self.fields), field_ids_off)
        madd(0x0005, len(self.methods), method_ids_off)
        madd(0x0006, len(self.classes), class_defs_off)
        if self.type_lists:
            madd(0x1001, len(self.type_lists), first_type_list_off)
        madd(0x2002, len(self.strings), first_string_off)
        if code_items:
            madd(0x2001, len(code_items), first_code_off)
        if first_class_data_off:
            count_cd = sum(1 for c in self.classes if class_data_offs.get(c.desc, 0))
            madd(0x2000, count_cd, first_class_data_off)
        madd(0x1000, 1, map_off)
        map_entries.sort(key=lambda e: e[0])
        data.extend(struct.pack("<I", len(map_entries)))
        for (off, t, cnt) in map_entries:
            data.extend(struct.pack("<HHII", t, 0, cnt, off))
        # assemble file
        out = bytearray()
        # placeholder header
        out.extend(b"\x00" * 112)
        # string ids
        for off in string_data_offs:
            out.extend(struct.pack("<I", off))
        # type ids
        for t in self.types:
            out.extend(struct.pack("<I", self.s_idx[t]))
        # proto ids
        for (ret, params) in self.protos:
            ret_i = self.t_idx[ret]
            params_off = type_list_offs[params] if params else 0
            shorty_i = self.s_idx[shorty_of(ret, params)]
            out.extend(struct.pack("<III", shorty_i, ret_i, params_off))
        # field ids
        for (cls, name, typ) in self.fields:
            out.extend(struct.pack("<HHI", self.t_idx[cls], self.t_idx[typ], self.s_idx[name]))
        # method ids
        for (cls, name, desc) in self.methods:
            params, ret = split_method_desc(desc)
            out.extend(struct.pack("<HHI", self.t_idx[cls], self.p_idx[(ret, tuple(params))], self.s_idx[name]))
        # class defs
        for c in self.classes:
            if len(out) != class_defs_off + 0:  # noop
                pass
            out.extend(struct.pack("<IIIIIIII",
                self.t_idx[c.desc], c.access,
                self.t_idx[c.super_desc] if c.super_desc else NO_INDEX,
                type_list_offs[tuple(c.interfaces)] if c.interfaces else 0,
                self.s_idx[c.source_file] if c.source_file else NO_INDEX,
                0, class_data_offs.get(c.desc, 0), 0))
        if len(out) < data_off:
            out.extend(b"\x00" * (data_off - len(out)))
        out.extend(data)
        file_size = len(out)
        # header
        struct.pack_into("<8sI20s", out, 0, b"dex\n035\x00", 0, b"\x00" * 20)
        struct.pack_into("<IIIIIIIIIIIIIIIIIIII", out, 32,
            file_size, header_size, 0x12345678, 0, 0, map_off,
            len(self.strings), str_ids_off,
            len(self.types), type_ids_off,
            len(self.protos), proto_ids_off,
            len(self.fields), field_ids_off,
            len(self.methods), method_ids_off,
            len(self.classes), class_defs_off,
            len(data), data_off)
        # signature & checksum
        sig = hashlib.sha1(out[32:]).digest()
        out[12:32] = sig
        csum = zlib.adler32(out[12:]) & 0xFFFFFFFF
        struct.pack_into("<I", out, 8, csum)
        return bytes(out)
