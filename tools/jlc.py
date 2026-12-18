#!/usr/bin/env python3
"""J-Lang -> DEX compiler for QingLv Player (pure Python)."""
import os, sys, struct, glob, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import android_db, java_stubs, dexlib
from jlang import parse_source, CompileError, Node, PRIMITIVES
from dexlib import (DexClass, DexWriter, Label, Code, TryBlock, I, OP, FMT_UNITS,
                    ACC_PUBLIC, ACC_PRIVATE, ACC_PROTECTED, ACC_STATIC, ACC_FINAL, ACC_ABSTRACT,
                    ACC_INTERFACE, ACC_CONSTRUCTOR, ACC_SYNTHETIC)

PRIM_DESC = {"void": "V", "boolean": "Z", "byte": "B", "short": "S", "char": "C", "int": "I", "long": "J", "float": "F", "double": "D"}
INT_LIKE = set("ZBSCI")
INT_RET = {"Z": "Z", "B": "B", "S": "S", "C": "C", "I": "I"}
JAVA_LANG_DEFAULT = set("Object String StringBuilder Integer Long Float Double Boolean Character Math System Thread Runnable Exception Throwable RuntimeException IllegalArgumentException IllegalStateException NullPointerException NumberFormatException Class CharSequence Iterable Comparable Error StackTraceElement".split())

def is_ref(desc):
    return desc[0] in "L["
def is_wide(desc):
    return desc in ("J", "D")
def width(desc):
    return 2 if desc in ("J", "D") else 1
def desc_to_internal(desc):
    if desc.startswith("L") and desc.endswith(";"):
        return desc[1:-1]
    return None
def internal_to_desc(internal):
    return "L" + internal + ";"
def type_category(desc):
    if desc == "V": return "V"
    if desc in INT_LIKE: return "I"
    if desc in ("J", "D", "F"): return desc
    if desc[0] in "L[": return "R"
    return "?"

class FieldRef:
    __slots__ = ("owner", "name", "desc", "access", "static", "const", "is_own")
    def __init__(self, owner, name, desc, access, static, const=None, is_own=False):
        self.owner = owner; self.name = name; self.desc = desc; self.access = access
        self.static = static; self.const = const; self.is_own = is_own
    def ref(self):
        return ("field", internal_to_desc(self.owner), self.name, self.desc)

class MethodRef:
    __slots__ = ("owner", "name", "desc", "access", "params", "ret", "is_interface", "is_static", "is_private", "is_ctor")
    def __init__(self, owner, name, desc, access, params, ret, is_interface):
        self.owner = owner; self.name = name; self.desc = desc; self.access = access
        self.params = params; self.ret = ret; self.is_interface = is_interface
        self.is_static = bool(access & ACC_STATIC)
        self.is_private = bool(access & ACC_PRIVATE)
        self.is_ctor = (name == "<init>")
    def ref(self, owner_override=None):
        return ("method", internal_to_desc(owner_override or self.owner), self.name, self.desc)

class Meta:
    __slots__ = ("internal", "desc", "super_internal", "interfaces", "is_interface", "access", "methods", "fields", "uclass")
    def __init__(self, internal, super_internal, interfaces, is_interface, access, methods, fields, uclass=None):
        self.internal = internal; self.desc = internal_to_desc(internal)
        self.super_internal = super_internal; self.interfaces = interfaces
        self.is_interface = is_interface; self.access = access
        self.methods = methods; self.fields = fields; self.uclass = uclass

class UnitCtx:
    __slots__ = ("package", "imports_map", "wildcards", "filename", "unit")
    def __init__(self, unit):
        self.package = unit.package
        self.filename = unit.filename
        self.unit = unit
        self.imports_map = {}
        self.wildcards = []
        for imp in unit.imports:
            if imp.endswith(".*"):
                self.wildcards.append(imp[:-2])
            else:
                self.imports_map[imp.rsplit(".", 1)[-1]] = imp

class UField:
    __slots__ = ("name", "desc", "access", "mods", "init", "const_value", "owner")
    def __init__(self, name, desc, access, mods, init, owner):
        self.name = name; self.desc = desc; self.access = access; self.mods = mods; self.init = init; self.owner = owner; self.const_value = None

class UMethod:
    __slots__ = ("name", "desc", "access", "mods", "params", "ret", "body", "decl", "is_ctor", "owner", "params_src")
    def __init__(self, name, desc, access, mods, params, ret, body, decl, is_ctor, owner):
        self.name = name; self.desc = desc; self.access = access; self.mods = mods; self.params = params; self.ret = ret
        self.body = body; self.decl = decl; self.is_ctor = is_ctor; self.owner = owner

class UClass:
    __slots__ = ("internal", "desc", "name", "access", "super_internal", "interfaces", "uctx", "decl", "fields", "field_map", "methods", "method_map", "simple")
    def __init__(self, internal, name, access, uctx, decl):
        self.internal = internal; self.desc = internal_to_desc(internal); self.name = name; self.access = access
        self.uctx = uctx; self.decl = decl; self.simple = name
        self.super_internal = "java/lang/Object"; self.interfaces = []
        self.fields = []; self.field_map = {}; self.methods = []; self.method_map = {}

PRIMITIVE_WIDEN = {
    "Z": {"Z": 0},
    "B": {"B": 0, "S": 1, "I": 1, "J": 2, "F": 2, "D": 2},
    "S": {"S": 0, "I": 1, "J": 2, "F": 2, "D": 2},
    "C": {"C": 0, "I": 1, "J": 2, "F": 2, "D": 2},
    "I": {"I": 0, "J": 1, "F": 1, "D": 1},
    "J": {"J": 0, "F": 1, "D": 1},
    "F": {"F": 0, "D": 1},
    "D": {"D": 0},
}

class Compiler:
    def __init__(self, verbose=False):
        self.user_classes = {}
        self.meta_cache = {}
        self.verbose = verbose
        self.errors = 0
        # load Java stubs eagerly
        for internal in java_stubs._STUBS:
            self.get_meta(internal)

    # ---------- framework lookup ----------
    def class_exists_internal(self, internal):
        if internal in self.user_classes: return True
        if internal in java_stubs._STUBS: return True
        try:
            return android_db.has_class(internal)
        except Exception:
            return False

    def get_meta(self, internal):
        if internal in self.meta_cache:
            return self.meta_cache[internal]
        if internal in self.user_classes:
            uc = self.user_classes[internal]
            methods = {}
            for m in uc.methods:
                methods.setdefault(m.name, []).append((m.desc, m.access))
            fields = {}
            # inherited fields resolved via hierarchy, not copied
            for f in uc.fields:
                fields[f.name] = (f.desc, f.access)
            meta = Meta(internal, uc.super_internal, uc.interfaces, False, uc.access, methods, fields, uc)
        elif internal in java_stubs._STUBS:
            ci = java_stubs.make_class_info(internal)
            meta = Meta(internal, ci.super_name, ci.interfaces, ci.is_interface, ci.access, ci.methods, ci.fields)
        else:
            ci = android_db.get_class(internal)
            methods = {k: list(v) for k, v in ci.methods.items()}
            fields = dict(ci.fields)
            meta = Meta(internal, ci.super_name, ci.interfaces, ci.is_interface, ci.access, methods, fields)
        self.meta_cache[internal] = meta
        return meta
    meta = get_meta

    def _lookup_dotted(self, dotted):
        parts = dotted.split(".")
        n = len(parts)
        for k in range(n, 0, -1):
            prefix = "/".join(parts[:k])
            if k < n:
                internal = prefix + "$" + "$".join(parts[k:])
            else:
                internal = prefix
            if self.class_exists_internal(internal):
                return internal
        return None

    def resolve_type_internal(self, type_str, uctx):
        """Returns descriptor for a source type string in context uctx."""
        t = type_str.strip()
        dims = 0
        while t.endswith("[]"):
            dims += 1; t = t[:-2].strip()
        if t in PRIM_DESC:
            d = PRIM_DESC[t]
        else:
            internal = None
            if "." in t:
                internal = self._lookup_dotted(t)
                if internal is None:
                    first, rest = t.split(".", 1)
                    if first in uctx.imports_map:
                        internal = self._lookup_dotted(uctx.imports_map[first] + "." + rest)
                    if internal is None and uctx.package:
                        internal = self._lookup_dotted(uctx.package + "." + t)
            else:
                if t in uctx.imports_map:
                    internal = self._lookup_dotted(uctx.imports_map[t])
                if internal is None and uctx.package:
                    cand = uctx.package.replace(".", "/") + "/" + t
                    if self.class_exists_internal(cand):
                        internal = cand
                if internal is None and t in self.user_classes:  # simple global fallback
                    internal = t
                if internal is None:
                    # same-package user classes
                    for uc in self.user_classes.values():
                        if uc.simple == t:
                            internal = uc.internal; break
                if internal is None and t in JAVA_LANG_DEFAULT:
                    internal = self._lookup_dotted("java.lang." + t)
                if internal is None:
                    for w in uctx.wildcards:
                        internal = self._lookup_dotted(w + "." + t)
                        if internal is not None: break
            if internal is None:
                raise CompileError("unknown type '%s' in %s" % (type_str, uctx.filename))
            d = internal_to_desc(internal)
        return "[" * dims + d

    # ---------- resolution ----------
    def is_assignable(self, from_desc, to_desc):
        if from_desc == to_desc: return True
        if from_desc == "N":
            return is_ref(to_desc)
        if is_ref(to_desc) and to_desc[0] == "[":
            if from_desc[0] != "[": return False
            fa, ta = from_desc[1:], to_desc[1:]
            if fa == ta: return True
            if fa[0] in "L[" and ta[0] in "L[":
                return self.is_assignable(fa, ta)
            return False
        if not is_ref(from_desc) or not is_ref(to_desc):
            return False
        if to_desc in ("Ljava/lang/Object;", "Ljava/lang/Cloneable;", "Ljava/io/Serializable;"):
            return True
        if from_desc[0] == "[":
            return to_desc in ("Ljava/lang/Object;", "Ljava/lang/Cloneable;", "Ljava/io/Serializable;")
        fi = desc_to_internal(from_desc); ti = desc_to_internal(to_desc)
        if fi is None or ti is None: return False
        visited = set(); stack = [fi]
        while stack:
            cur = stack.pop()
            if cur == ti: return True
            if cur in visited: continue
            visited.add(cur)
            try:
                m = self.meta(cur)
            except Exception:
                continue
            if m.super_internal: stack.append(m.super_internal)
            stack.extend(m.interfaces)
        return False

    def super_distance(self, from_desc, to_desc):
        if from_desc == to_desc: return 0
        fi = desc_to_internal(from_desc); ti = desc_to_internal(to_desc)
        if fi is None or ti is None: return 99
        # BFS
        q = [(fi, 0)]; seen = set()
        while q:
            cur, d = q.pop(0)
            if cur in seen: continue
            seen.add(cur)
            if cur == ti: return d
            try: m = self.meta(cur)
            except Exception: continue
            if m.super_internal: q.append((m.super_internal, d + 1))
            for it in m.interfaces: q.append((it, d + 1))
        return 99

    def compat_score(self, arg, param):
        if arg == param: return 0
        if arg == "N":
            return 1 if is_ref(param) else None
        if arg in PRIMITIVE_WIDEN:
            if param in PRIMITIVE_WIDEN[arg]:
                return PRIMITIVE_WIDEN[arg][param]
            return None
        if is_ref(arg) and is_ref(param):
            if self.is_assignable(arg, param):
                return 1 + self.super_distance(arg, param)
            return None
        return None

    def _collect_hierarchy(self, owner_internal):
        """Class chain first (most derived to Object), then interfaces BFS."""
        chain = []
        seen = set()
        cur = owner_internal
        while cur is not None and cur not in seen:
            seen.add(cur); chain.append(cur)
            try: m = self.meta(cur)
            except Exception: break
            cur = m.super_internal
        # interfaces
        ifaces = []
        q = []
        for c in chain:
            try: m = self.meta(c)
            except Exception: continue
            for it in m.interfaces:
                if it not in seen:
                    seen.add(it); q.append(it)
        while q:
            it = q.pop(0); ifaces.append(it)
            try: m = self.meta(it)
            except Exception: continue
            for x in m.interfaces:
                if x not in seen:
                    seen.add(x); q.append(x)
            if m.super_internal and m.super_internal not in seen and m.super_internal != "java/lang/Object":
                pass
        return chain + ifaces

    def _accessible(self, access, declaring_internal, cur_internal):
        if access & ACC_PUBLIC: return True
        if access & ACC_PROTECTED: return True
        if declaring_internal == cur_internal: return True
        if access & ACC_PRIVATE: return False
        # package-private framework/own: allow only same package
        if cur_internal and declaring_internal.rsplit("/", 1)[0] == cur_internal.rsplit("/", 1)[0]:
            return True
        if declaring_internal in java_stubs._STUBS and not (access & (ACC_PRIVATE)):
            # our own stubs not marked public explicitly? they are public
            return bool(access & ACC_PUBLIC)
        return False

    def resolve_method(self, owner_desc, name, arg_descs, cur_internal, is_super=False):
        owner_internal = desc_to_internal(owner_desc)
        order = self._collect_hierarchy(owner_internal)
        best = None  # (score, order_idx, MethodRef)
        for idx, di in enumerate(order):
            try: m = self.meta(di)
            except Exception:
                continue
            for (desc, access) in m.methods.get(name, []):
                if not self._accessible(access, di, cur_internal):
                    continue
                try:
                    params = dexlib.split_method_desc(desc)[0]
                except Exception:
                    continue
                if len(params) != len(arg_descs):
                    continue
                total = 0; ok = True
                for a, p in zip(arg_descs, params):
                    sc = self.compat_score(a, p)
                    if sc is None:
                        ok = False; break
                    total += sc
                if not ok: continue
                _p, ret = dexlib.split_method_desc(desc)
                cand = (total, idx, MethodRef(di, name, desc, access, _p, ret, m.is_interface))
                if best is None or cand[:2] < best[:2]:
                    best = cand
        if best is None:
            raise CompileError("cannot resolve method %s.%s(%s) in %s" % (owner_internal.replace("/", "."), name, ",".join(arg_descs), cur_internal))
        return best[2]

    def resolve_field(self, owner_internal, name, cur_internal):
        for di in self._collect_hierarchy(owner_internal):
            try: m = self.meta(di)
            except Exception: continue
            if name in m.fields:
                desc, access = m.fields[name]
                if not self._accessible(access, di, cur_internal):
                    continue
                static = bool(access & ACC_STATIC)
                const = None; is_own = False
                if m.uclass is not None:
                    uf = m.uclass.field_map.get(name)
                    if uf is not None:
                        is_own = True
                        if static and (access & ACC_FINAL) and uf.const_value is not None:
                            const = uf.const_value
                return FieldRef(di, name, desc, access, static, const, is_own)
        raise CompileError("cannot resolve field %s.%s in %s" % (owner_internal.replace("/", "."), name, cur_internal))

    # ---------- registration ----------
    def register_units(self, units):
        # pass 1: classes
        uclass_by_unit = {}
        for unit in units:
            ctx = UnitCtx(unit)
            pkg_slash = unit.package.replace(".", "/")
            for decl in unit.classes:
                internal = (pkg_slash + "/" if pkg_slash else "") + decl.name
                if internal in self.user_classes:
                    raise CompileError("duplicate class " + internal, decl.line, 1, unit.filename)
                access = ACC_PUBLIC
                if "final" in decl.mods: access |= ACC_FINAL
                if "abstract" in decl.mods: access |= ACC_ABSTRACT
                uc = UClass(internal, decl.name, access, ctx, decl)
                self.user_classes[internal] = uc
        # pass 2: super/interfaces/fields/methods
        for uc in list(self.user_classes.values()):
            ctx = uc.uctx; decl = uc.decl
            if decl.super_name:
                sd = self.resolve_type_internal(decl.super_name, ctx)
                if not is_ref(sd): raise CompileError("bad superclass " + decl.super_name, decl.line, 1, ctx.filename)
                uc.super_internal = desc_to_internal(sd)
            uc.interfaces = [desc_to_internal(self.resolve_type_internal(x, ctx)) for x in decl.interfaces]
            for f in decl.fields:
                fd = self.resolve_type_internal(f.type, ctx)
                acc = 0
                if "public" in f.mods: acc |= ACC_PUBLIC
                elif "protected" in f.mods: acc |= ACC_PROTECTED
                elif "private" in f.mods: acc |= ACC_PRIVATE
                else: acc |= ACC_PUBLIC  # package default -> public for simplicity
                if "static" in f.mods: acc |= ACC_STATIC
                if "final" in f.mods: acc |= ACC_FINAL
                uf = UField(f.name, fd, acc, f.mods, f.init, uc)
                if f.init is not None:
                    if (acc & ACC_STATIC) and (acc & ACC_FINAL):
                        cv = self.eval_const(f.init, fd, ctx)
                        if cv is None:
                            raise CompileError("static final field %s.%s initializer is not a compile-time constant" % (uc.internal, f.name), decl.line, 1, ctx.filename)
                        uf.const_value = cv
                    elif acc & ACC_STATIC:
                        raise CompileError("non-final static field %s.%s cannot have an initializer; initialize it in a method" % (uc.internal, f.name), decl.line, 1, ctx.filename)
                uc.fields.append(uf); uc.field_map[f.name] = uf
            def add_method(name, mtype_ast, ret_desc, params, body, mods, decl_obj, is_ctor):
                acc = 0
                if "public" in mods: acc |= ACC_PUBLIC
                elif "protected" in mods: acc |= ACC_PROTECTED
                elif "private" in mods: acc |= ACC_PRIVATE
                else: acc |= ACC_PUBLIC
                if "static" in mods: acc |= ACC_STATIC
                if "final" in mods: acc |= ACC_FINAL
                if "abstract" in mods: acc |= ACC_ABSTRACT
                if is_ctor: acc |= ACC_CONSTRUCTOR
                pdescs = [self.resolve_type_internal(p.type, ctx) for p in params]
                desc = "(" + "".join(pdescs) + ")" + ret_desc
                um = UMethod(name, desc, acc, mods, pdescs, ret_desc, body, decl_obj, is_ctor, uc)
                uc.methods.append(um); uc.method_map.setdefault(name, []).append(um)
            for c in decl.ctors:
                add_method("<init>", None, "V", c.params, c.body, c.mods, c, True)
            for m in decl.methods:
                rd = self.resolve_type_internal(m.ret_type, ctx)
                add_method(m.name, m.ret_type, rd, m.params, m.body, m.mods, m, False)
            # default ctor if none
            if not decl.ctors:
                # synthesise: super()
                sd = uc.super_internal
                has_noarg = False
                try:
                    mr = self.resolve_method(internal_to_desc(sd), "<init>", [], uc.internal)
                    has_noarg = True
                except Exception:
                    has_noarg = False
                if has_noarg:
                    body = Node("Block", stmts=[Node("CtorCall", target="super", args=[])])
                    add_method("<init>", None, "V", [], body, ["public"], None, True)
        # clear meta cache for user classes built earlier
        for uc in self.user_classes.values():
            self.meta_cache.pop(uc.internal, None)

    def eval_const(self, expr, expected_desc, ctx):
        v = self._eval_const_node(expr, ctx)
        if v is None: return None
        desc, val = v
        if val is None:
            return None if is_ref(expected_desc) else None
        if expected_desc in PRIMITIVE_WIDEN:
            if desc == expected_desc: return val
            if desc in PRIMITIVE_WIDEN and expected_desc in PRIMITIVE_WIDEN[desc]:
                if expected_desc in ("J",): return int(val)
                if expected_desc in ("F", "D"): return float(val)
                return int(val)
            return None
        if is_ref(expected_desc):
            if desc == expected_desc or (desc == "Ljava/lang/String;" and expected_desc == "Ljava/lang/String;"):
                return val
            if desc == "N" and val is None: return None
        return None

    def _eval_const_node(self, n, ctx):
        k = n.kind
        if k == "Literal":
            if n.lit == "null": return ("N", None)
            if n.lit == "int": return ("I", n.value)
            if n.lit == "long": return ("J", n.value)
            if n.lit == "float": return ("F", float(n.value))
            if n.lit == "double": return ("D", float(n.value))
            if n.lit == "string": return ("Ljava/lang/String;", n.value)
            if n.lit == "boolean": return ("Z", n.value)
            if n.lit == "char": return ("C", n.value)
        if k == "Unary" and n.op in ("-", "+", "~"):
            r = self._eval_const_node(n.expr, ctx)
            if r is None: return None
            d, v = r
            if n.op == "+": return (d, v)
            if n.op == "-":
                if d in INT_LIKE: return ("I", -v)
                if d in ("J", "F", "D"): return (d, -v)
            if n.op == "~" and d in INT_LIKE: return ("I", ~v)
            return None
        if k == "Cast":
            r = self._eval_const_node(n.expr, ctx)
            if r is None: return None
            d, v = r
            td = self.resolve_type_internal(n.type, ctx)
            if td in PRIMITIVE_WIDEN and d in PRIMITIVE_WIDEN:
                if td == "I": return ("I", int(v))
                if td == "J": return ("J", int(v))
                if td == "F": return ("F", float(v))
                if td == "D": return ("D", float(v))
                if td == "C": return ("C", int(v) & 0xFFFF)
                if td == "B": return ("B", ((int(v) + 128) & 0xFF) - 128)
                if td == "S": return ("S", ((int(v) + 32768) & 0xFFFF) - 32768)
                if td == "Z": return ("Z", 1 if v else 0)
            return None
        if k == "Binary":
            l = self._eval_const_node(n.l, ctx); r = self._eval_const_node(n.r, ctx)
            if l is None or r is None: return None
            ld, lv = l; rd, rv = r
            if n.op == "+" and (ld == "Ljava/lang/String;" or rd == "Ljava/lang/String;"):
                return ("Ljava/lang/String;", str(lv) + str(rv))
            if ld in PRIMITIVE_WIDEN and rd in PRIMITIVE_WIDEN and n.op in ("+", "-", "*", "/", "%", "&", "|", "^", "<<", ">>", ">>>"):
                if "D" in (ld, rd): t = "D"
                elif "F" in (ld, rd): t = "F"
                elif "J" in (ld, rd): t = "J"
                else: t = "I"
                a = float(lv) if t in ("F", "D") else int(lv); b = float(rv) if t in ("F", "D") else int(rv)
                if n.op == "+": res = a + b
                elif n.op == "-": res = a - b
                elif n.op == "*": res = a * b
                elif n.op == "/":
                    if b == 0: return None
                    res = a / b if t in ("F", "D") else int(a // b if a * b >= 0 else -((-a) // b))
                elif n.op == "%":
                    if b == 0: return None
                    res = a % b
                elif n.op == "&": res = int(a) & int(b)
                elif n.op == "|": res = int(a) | int(b)
                elif n.op == "^": res = int(a) ^ int(b)
                elif n.op == "<<": res = int(a) << (int(b) & 31)
                elif n.op == ">>": res = int(a) >> (int(b) & 31)
                elif n.op == ">>>": res = (int(a) & 0xFFFFFFFF) >> (int(b) & 31)
                if t in ("I", "J"): res = int(res)
                return (t, res)
        return None

# =====================================================================
# MethodCompiler: AST -> symbolic Dalvik instructions
# =====================================================================
S0 = ("S", 0); S1 = ("S", 1); S2 = ("S", 2); S3 = ("S", 3); S4 = ("S", 4); S5 = ("S", 5)

class SI:
    __slots__ = ("name", "args", "target")
    def __init__(self, name, args=(), target=None):
        self.name = name; self.args = list(args); self.target = target

class MethodCompiler:
    def __init__(self, comp, uc, um):
        self.comp = comp; self.uc = uc; self.um = um
        self.items = []
        self.local_slots = 0; self.temp_top = 0; self.max_temp = 0; self.max_outs = 0
        self.tries = []
        self.scopes = [{}]
        self.break_stack = []; self.continue_stack = []
        self.is_static = bool(um.access & ACC_STATIC)
        self.is_ctor = um.is_ctor
        self.ctor_called = False
        self.cur_desc = uc.desc
        self.slot_cursor = 0
        if not self.is_static:
            self.slot_cursor = 1  # P0 = this
        params = getattr(um.decl, "params", None) or []
        pdescs = um.params
        if len(pdescs) != len(params):
            # synthetic/default
            params = params[:len(pdescs)] if params else []
        for i, pd in enumerate(pdescs):
            reg = ("P", self.slot_cursor)
            if i < len(params):
                name = params[i].name
                self.scopes[0][name] = (reg, pd)
            self.slot_cursor += width(pd)
        self.ins_size = self.slot_cursor

    # ---------- low-level helpers ----------
    def emit(self, name, *args, target=None):
        self.items.append(SI(name, args, target))
    def label(self, hint="L"):
        return Label(hint)
    def emit_label(self, l):
        self.items.append(l)
    def alloc_t(self, n):
        top = self.temp_top
        self.temp_top += n
        if self.temp_top > self.max_temp:
            self.max_temp = self.temp_top
        return ("T", top)
    def alloc_local(self, desc):
        slot = self.local_slots
        self.local_slots += width(desc)
        return ("L", slot)
    def push_scope(self):
        self.scopes.append({})
    def pop_scope(self):
        self.scopes.pop()
    def declare_local(self, name, desc, reg):
        self.scopes[-1][name] = (reg, desc)
    def lookup_var(self, name):
        for sc in reversed(self.scopes):
            if name in sc:
                return sc[name]
        return None
    def move(self, dst, src, desc):
        if dst == src: return
        if is_wide(desc): self.emit("move-wide/from16", dst, src)
        elif is_ref(desc) or desc == "N": self.emit("move-object/from16", dst, src)
        else: self.emit("move/from16", dst, src)
    def xor_fail(self, msg, line=None):
        raise CompileError(msg, line, None, self.uc.uctx.filename)

    # ---------- constants ----------
    def ld_int(self, v):
        t = self.alloc_t(1)
        if v is None: v = 0
        if isinstance(v, bool): v = 1 if v else 0
        v = int(v)
        if -32768 <= v <= 32767:
            self.emit("const/16", t, v)
        else:
            self.emit("const", t, v & 0xFFFFFFFF)
        return t
    def ld_long(self, v):
        t = self.alloc_t(2)
        v = int(v)
        if -2147483648 <= v <= 2147483647:
            self.emit("const-wide/32", t, v)
        else:
            self.emit("const-wide", t, v)
        return t
    def ld_float(self, f):
        bits = struct.unpack("<I", struct.pack("<f", float(f)))[0]
        t = self.alloc_t(1)
        self.emit("const", t, bits)
        return t
    def ld_double(self, d):
        bits = struct.unpack("<Q", struct.pack("<d", float(d)))[0]
        t = self.alloc_t(2)
        self.emit("const-wide", t, bits)
        return t
    def ld_string(self, s):
        t = self.alloc_t(1)
        self.emit("const-string", t, ("string", s))
        return t
    def ld_null(self):
        t = self.alloc_t(1)
        self.emit("const/16", t, 0)
        return t
    def ld_const(self, desc, val):
        if desc == "Ljava/lang/String;":
            if val is None: return self.ld_null()
            return self.ld_string(val)
        if desc in ("I", "Z", "B", "S", "C"): return self.ld_int(val)
        if desc == "J": return self.ld_long(val)
        if desc == "F": return self.ld_float(val)
        if desc == "D": return self.ld_double(val)
        if val is None: return self.ld_null()
        self.xor_fail("unsupported constant type " + desc)

    # ---------- coercions / conversions ----------
    def conv(self, opname, reg, from_d, to_d):
        self.move(S2, reg, from_d)
        self.emit(opname, S4, S2)
        out = self.alloc_t(width(to_d))
        self.move(out, S4, to_d)
        return out

    def coerce(self, reg, from_d, to_d):
        if from_d == to_d: return reg
        if from_d == "N" and is_ref(to_d): return reg
        if to_d in INT_LIKE:
            if from_d in INT_LIKE:
                if to_d in PRIMITIVE_WIDEN.get(from_d, {}): return reg
                self.xor_fail("implicit narrowing %s -> %s" % (from_d, to_d))
            self.xor_fail("cannot coerce %s -> %s" % (from_d, to_d))
        if to_d == "J":
            if from_d in INT_LIKE: return self.conv("int-to-long", reg, "I", "J")
            if from_d == "J": return reg
            if from_d == "F": return self.conv("float-to-long", reg, "F", "J")
            if from_d == "D": return self.conv("double-to-long", reg, "D", "J")
        if to_d == "F":
            if from_d in INT_LIKE: return self.conv("int-to-float", reg, "I", "F")
            if from_d == "J": return self.conv("long-to-float", reg, "J", "F")
            if from_d == "F": return reg
            if from_d == "D": return self.conv("double-to-float", reg, "D", "F")
        if to_d == "D":
            if from_d in INT_LIKE: return self.conv("int-to-double", reg, "I", "D")
            if from_d == "J": return self.conv("long-to-double", reg, "J", "D")
            if from_d == "F": return self.conv("float-to-double", reg, "F", "D")
            if from_d == "D": return reg
        if is_ref(to_d) and (is_ref(from_d) or from_d == "N"):
            if from_d == "N" or self.comp.is_assignable(from_d, to_d):
                return reg
            self.xor_fail("incompatible reference types %s -> %s" % (from_d, to_d))
        self.xor_fail("cannot coerce %s -> %s" % (from_d, to_d))

    def convert_explicit(self, reg, from_d, to_d):
        if from_d == to_d: return reg
        if is_ref(to_d):
            if from_d == "N": return reg
            if not is_ref(from_d): self.xor_fail("bad cast %s -> %s" % (from_d, to_d))
            if from_d != to_d:
                self.emit("check-cast", reg, ("type", to_d))
            return reg
        if to_d == "V": self.xor_fail("cannot cast to void")
        if from_d == "N": self.xor_fail("cannot cast null to primitive")
        if not is_ref(from_d) and not is_ref(to_d):
            if to_d in INT_LIKE:
                if from_d in ("F", "D"):
                    op = "float-to-int" if from_d == "F" else "double-to-int"
                    r = self.conv(op, reg, from_d, "I")
                elif from_d == "J":
                    r = self.conv("long-to-int", reg, "J", "I")
                elif from_d in INT_LIKE:
                    r = reg
                else:
                    self.xor_fail("bad cast")
                if to_d == "B": return self.conv("int-to-byte", r, "I", "I")
                if to_d == "C": return self.conv("int-to-char", r, "I", "I")
                if to_d == "S": return self.conv("int-to-short", r, "I", "I")
                if to_d == "Z": self.xor_fail("cannot cast numeric to boolean")
                return r
            # target J/F/D
            if to_d == "J":
                if from_d in INT_LIKE: return self.conv("int-to-long", reg, "I", "J")
                if from_d == "J": return reg
                if from_d == "F": return self.conv("float-to-long", reg, "F", "J")
                if from_d == "D": return self.conv("double-to-long", reg, "D", "J")
            if to_d == "F":
                if from_d in INT_LIKE: return self.conv("int-to-float", reg, "I", "F")
                if from_d == "J": return self.conv("long-to-float", reg, "J", "F")
                if from_d == "F": return reg
                if from_d == "D": return self.conv("double-to-float", reg, "D", "F")
            if to_d == "D":
                if from_d in INT_LIKE: return self.conv("int-to-double", reg, "I", "D")
                if from_d == "J": return self.conv("long-to-double", reg, "J", "D")
                if from_d == "F": return self.conv("float-to-double", reg, "F", "D")
                if from_d == "D": return reg
        self.xor_fail("bad cast %s -> %s" % (from_d, to_d))

    # ---------- field/array ops ----------
    @staticmethod
    def _suffix(desc):
        if desc in ("J", "D"): return "-wide"
        if is_ref(desc): return "-object"
        if desc == "Z": return "-boolean"
        if desc == "B": return "-byte"
        if desc == "C": return "-char"
        if desc == "S": return "-short"
        return ""

    def field_get(self, obj, fr):
        d = fr.desc
        self.move(S0, obj, "Ljava/lang/Object;")
        self.emit("iget" + self._suffix(d), S1, S0, fr.ref())
        out = self.alloc_t(width(d))
        self.move(out, S1, d)
        return (out, d)

    def field_set(self, obj, val, fr):
        d = fr.desc
        if is_wide(d):
            # wide value occupies S0/S1, so the object must go to S2 to avoid overlap
            self.move(S0, val, d)
            self.move(S2, obj, "Ljava/lang/Object;")
            self.emit("iput-wide", S0, S2, fr.ref())
        else:
            self.move(S0, val, d)
            self.move(S1, obj, "Ljava/lang/Object;")
            self.emit("iput" + self._suffix(d), S0, S1, fr.ref())

    def sfield_get(self, fr):
        if fr.const is not None:
            return (self.ld_const(fr.desc, fr.const), fr.desc)
        d = fr.desc
        out = self.alloc_t(width(d))
        self.emit("sget" + self._suffix(d), out, fr.ref())
        return (out, d)

    def sfield_set(self, fr, val):
        d = fr.desc
        self.emit("sput" + self._suffix(d), val, fr.ref())

    def array_get(self, arr, idx, elem_desc):
        out = self.alloc_t(width(elem_desc))
        self.emit("aget" + self._suffix(elem_desc), out, arr, idx)
        return (out, elem_desc)

    def array_set(self, arr, idx, val, elem_desc):
        self.emit("aput" + self._suffix(elem_desc), val, arr, idx)

    def new_array(self, size_reg, arr_desc):
        self.move(S0, size_reg, "I")
        self.emit("new-array", S1, S0, ("type", arr_desc))
        out = self.alloc_t(1)
        self.move(out, S1, arr_desc)
        return out

    def array_length(self, arr):
        self.move(S0, arr, "Ljava/lang/Object;")
        self.emit("array-length", S1, S0)
        out = self.alloc_t(1)
        self.move(out, S1, "I")
        return out

    def instance_of(self, obj, type_desc):
        self.move(S0, obj, "Ljava/lang/Object;")
        self.emit("instance-of", S1, S0, ("type", type_desc))
        out = self.alloc_t(1)
        self.move(out, S1, "I")
        return out

    # ---------- invokes ----------
    def emit_invoke(self, kind, owner_internal, name, desc, triples, ret_desc, want_value):
        # triples: (reg, actual_desc, param_desc)
        converted = []
        total = 0
        for (reg, ad, pd) in triples:
            creg = self.coerce(reg, ad, pd)
            converted.append((creg, pd))
            total += width(pd)
        out_start = self.alloc_t(max(total, 1))
        cur = out_start
        for (creg, pd) in converted:
            dest = ("T", cur[1])
            self.move(dest, creg, pd)
            cur = ("T", cur[1] + width(pd))
        opname = {"virtual": "invoke-virtual/range", "super": "invoke-super/range", "direct": "invoke-direct/range",
                  "static": "invoke-static/range", "interface": "invoke-interface/range"}[kind]
        self.emit(opname, out_start, total, ("method", internal_to_desc(owner_internal), name, desc))
        if total > self.max_outs: self.max_outs = total
        if want_value:
            if ret_desc == "V": self.xor_fail("void method used as value")
            r = self.alloc_t(width(ret_desc))
            if ret_desc in ("J", "D"): self.emit("move-result-wide", r)
            elif is_ref(ret_desc): self.emit("move-result-object", r)
            else: self.emit("move-result", r)
            return (r, ret_desc)
        return (None, ret_desc)

    def call(self, mr, receiver, argpairs, need_value, kind, owner_override=None):
        triples = []
        if receiver is not None and not mr.is_static:
            triples.append((receiver[0], receiver[1], receiver[1]))
        if len(argpairs) != len(mr.params):
            self.xor_fail("arity mismatch calling %s" % mr.name)
        for (r, d), pd in zip(argpairs, mr.params):
            triples.append((r, d, pd))
        want = need_value and mr.ret != "V"
        got = self.emit_invoke(kind, owner_override or mr.owner, mr.name, mr.desc, triples, mr.ret, want)
        if mr.ret == "V":
            return (None, "V")
        if not need_value:
            return (None, mr.ret)
        return got

    def triple_direct(self, recv_reg, recv_type_desc, mr, argpairs):
        triples = [(recv_reg, recv_type_desc, recv_type_desc)]
        for (r, d), pd in zip(argpairs, mr.params):
            triples.append((r, d, pd))
        return triples

    def kind_for_virtual(self, mr):
        if mr.is_static: return "static"
        if mr.is_private or mr.is_ctor: return "direct"
        if mr.is_interface: return "interface"
        return "virtual"

    # ---------- resolution helpers ----------
    def resolve_type(self, name):
        return self.comp.resolve_type_internal(name, self.uc.uctx)

    def type_desc_or_none(self, name):
        if self.lookup_var(name) is not None:
            return None
        try:
            self.comp.resolve_field(self.uc.internal, name, self.uc.internal)
            return None
        except CompileError:
            pass
        try:
            return self.resolve_type(name)
        except CompileError:
            return None

    def resolve_cur_field(self, name):
        return self.comp.resolve_field(self.uc.internal, name, self.uc.internal)

    # ---------- expressions ----------
    def compile_expr(self, e, need_value=True, expected=None):
        k = e.kind
        if k == "Literal":
            lit = e.lit
            if lit == "null":
                return (self.ld_null(), expected if expected else "N")
            if lit == "int": return (self.ld_int(e.value), "I")
            if lit == "long": return (self.ld_long(e.value), "J")
            if lit == "float": return (self.ld_float(e.value), "F")
            if lit == "double": return (self.ld_double(e.value), "D")
            if lit == "string": return (self.ld_string(e.value), "Ljava/lang/String;")
            if lit == "boolean": return (self.ld_int(e.value), "Z")
            if lit == "char": return (self.ld_int(e.value), "C")
        if k == "Name":
            return self.compile_name(e.name)
        if k == "This":
            if self.is_static: self.xor_fail("'this' in static method", e.line)
            return (("P", 0), self.uc.desc)
        if k == "FieldAccess":
            return self.compile_field_access(e)
        if k == "Call":
            return self.compile_call(e, need_value)
        if k == "New":
            return self.compile_new(e)
        if k == "NewArray":
            return self.compile_new_array(e)
        if k == "ArrayAccess":
            arr, ad = self.compile_expr(e.base)
            if ad[0] != "[": self.xor_fail("array access on non-array", e.line)
            idx, idd = self.compile_expr(e.index)
            idx = self.coerce(idx, idd, "I")
            return self.array_get(arr, idx, ad[1:])
        if k == "ArrayInit":
            if expected is None or expected[0] != "[":
                self.xor_fail("array initializer needs array type", e.line)
            return self.compile_array_init(expected, e.elems)
        if k == "Unary":
            return self.compile_unary(e)
        if k == "Prefix" or k == "Postfix":
            return self.compile_incdec(e)
        if k == "Binary":
            op = e.op
            if op in ("&&", "||", "==", "!=", "<", ">", "<=", ">="):
                return self.materialize_cond(e)
            lr, ld = self.compile_expr(e.l)
            rr, rd = self.compile_expr(e.r)
            return self.apply_binop(op, lr, ld, rr, rd, e.line)
        if k == "Assign":
            return self.compile_assign(e)
        if k == "Ternary":
            return self.compile_ternary(e)
        if k == "Cast":
            td = self.resolve_type(e.type)
            r, d = self.compile_expr(e.expr)
            if is_ref(td):
                if d == "N": return (r, td)
                return (self.convert_explicit(r, d, td), td)
            return (self.convert_explicit(r, d, td), td)
        if k == "InstanceOf":
            td = self.resolve_type(e.type)
            r, d = self.compile_expr(e.expr)
            return (self.instance_of(r, td), "Z")
        self.xor_fail("unsupported expr kind " + k, getattr(e, "line", None))

    def compile_name(self, name):
        v = self.lookup_var(name)
        if v is not None: return v
        try:
            fr = self.resolve_cur_field(name)
        except CompileError:
            fr = None
        if fr is not None:
            if fr.static:
                return self.sfield_get(fr)
            if self.is_static: self.xor_fail("instance field '%s' in static context" % name)
            return self.field_get(("P", 0), fr)
        self.xor_fail("unknown identifier '%s' in %s.%s" % (name, self.uc.internal, self.um.name))

    def compile_field_access(self, e):
        base = e.base; fname = e.name
        # static field accessed via type name?
        if base.kind == "Name":
            td = self.type_desc_or_none(base.name)
            if td is not None:
                internal = desc_to_internal(td)
                if internal is None: self.xor_fail("bad static field base", e.line)
                fr = self.comp.resolve_field(internal, fname, self.uc.internal)
                if not fr.static: self.xor_fail("instance field accessed via type", e.line)
                return self.sfield_get(fr)
        br, bd = self.compile_expr(base)
        if bd[0] == "[" and fname == "length":
            return (self.array_length(br), "I")
        internal = desc_to_internal(bd)
        if internal is None: self.xor_fail("field access on non-object", e.line)
        fr = self.comp.resolve_field(internal, fname, self.uc.internal)
        if fr.static:
            return self.sfield_get(fr)
        return self.field_get(br, fr)

    def emit_call_ref(self, owner_internal, name, argpairs, argdescs, receiver, need_value, kind_override=None, is_ctor=False, is_super=False):
        owner_desc = internal_to_desc(owner_internal)
        if is_ctor:
            mr = self.comp.resolve_method(owner_desc, "<init>", argdescs, self.uc.internal)
        else:
            mr = self.comp.resolve_method(owner_desc, name, argdescs, self.uc.internal, is_super=is_super)
        if kind_override:
            kind = kind_override
        elif is_ctor:
            kind = "direct"
        elif mr.is_static:
            kind = "static"
        elif is_super:
            kind = "super"
        elif mr.is_private:
            kind = "direct"
        elif mr.is_interface:
            kind = "interface"
        else:
            kind = "virtual"
        return self.call(mr, receiver, argpairs, need_value, kind, owner_override=owner_internal if is_super else None)

    def compile_call(self, e, need_value):
        target = e.target; name = e.name
        if target is None:
            argpairs = [self.compile_expr(a) for a in e.args]
            argdescs = [d for (r, d) in argpairs]
            mr = self.comp.resolve_method(self.uc.desc, name, argdescs, self.uc.internal)
            if mr.is_static:
                return self.call(mr, None, argpairs, need_value, "static")
            if self.is_static: self.xor_fail("instance call in static context: " + name, e.line)
            kind = "direct" if mr.is_private else ("interface" if mr.is_interface else "virtual")
            return self.call(mr, (("P", 0), self.uc.desc), argpairs, need_value, kind)
        if target.kind == "Super":
            if self.is_static: self.xor_fail("super call in static context", e.line)
            argpairs = [self.compile_expr(a) for a in e.args]
            argdescs = [d for (r, d) in argpairs]
            return self.emit_call_ref(self.uc.super_internal, name, argpairs, argdescs, (("P", 0), self.uc.desc), need_value, kind_override="super", is_super=True)
        if target.kind == "Name":
            if target.name == "this":
                argpairs = [self.compile_expr(a) for a in e.args]
                argdescs = [d for (r, d) in argpairs]
                return self.emit_call_ref(self.uc.internal, name, argpairs, argdescs, (("P", 0), self.uc.desc), need_value)
            td = self.type_desc_or_none(target.name)
            if td is not None:
                internal = desc_to_internal(td)
                if internal is None: self.xor_fail("bad static call target", e.line)
                argpairs = [self.compile_expr(a) for a in e.args]
                argdescs = [d for (r, d) in argpairs]
                mr = self.comp.resolve_method(td, name, argdescs, self.uc.internal)
                if not mr.is_static:
                    # e.g. Outer.this? unsupported
                    self.xor_fail("static call to non-static method %s.%s" % (target.name, name), e.line)
                return self.call(mr, None, argpairs, need_value, "static")
        # receiver expression
        recv, rd = self.compile_expr(target)
        argpairs = [self.compile_expr(a) for a in e.args]
        argdescs = [d for (r, d) in argpairs]
        internal = desc_to_internal(rd)
        if internal is None: self.xor_fail("call on non-object type %s" % rd, e.line)
        mr = self.comp.resolve_method(rd, name, argdescs, self.uc.internal)
        kind = self.kind_for_virtual(mr)
        return self.call(mr, None if mr.is_static else (recv, rd), argpairs, need_value, kind)

    def compile_new(self, e):
        td = self.resolve_type(e.type)
        internal = desc_to_internal(td)
        if internal is None: self.xor_fail("bad new type", e.line)
        argpairs = [self.compile_expr(a) for a in e.args]
        argdescs = [d for (r, d) in argpairs]
        mr = self.comp.resolve_method(td, "<init>", argdescs, self.uc.internal)
        obj = self.alloc_t(1)
        self.emit("new-instance", obj, ("type", td))
        triples = self.triple_direct(obj, td, mr, argpairs)
        self.emit_invoke("direct", internal, "<init>", mr.desc, triples, "V", False)
        return (obj, td)

    def compile_new_array(self, e):
        base_td = self.resolve_type(e.type)
        arr_desc = "[" + base_td
        elem_desc = base_td
        if e.size is None:
            return self.compile_array_init(arr_desc, e.elems)
        sr, sd = self.compile_expr(e.size)
        sr = self.coerce(sr, sd, "I")
        return (self.new_array(sr, arr_desc), arr_desc)

    def compile_array_init(self, arr_desc, elems):
        elem_desc = arr_desc[1:]
        size = self.ld_int(len(elems))
        arr = self.new_array(size, arr_desc)
        for i, el in enumerate(elems):
            idx = self.ld_int(i)
            vr, vd = self.compile_expr(el, expected=elem_desc)
            vr = self.coerce(vr, vd, elem_desc)
            self.array_set(arr, idx, vr, elem_desc)
        return (arr, arr_desc)

    def compile_unary(self, e):
        op = e.op
        if op == "!":
            return self.materialize_cond(e)
        r, d = self.compile_expr(e.expr)
        if op == "+":
            return (r, d)
        if op == "-":
            if d in INT_LIKE:
                return (self.conv("neg-int", r, "I", "I"), "I")
            if d == "J": return (self.conv("neg-long", r, "J", "J"), "J")
            if d == "F": return (self.conv("neg-float", r, "F", "F"), "F")
            if d == "D": return (self.conv("neg-double", r, "D", "D"), "D")
        if op == "~":
            if d in INT_LIKE: return (self.conv("not-int", r, "I", "I"), "I")
            if d == "J": return (self.conv("not-long", r, "J", "J"), "J")
        self.xor_fail("bad unary " + op, e.line)

    @staticmethod
    def num_common(a, b):
        seq = ("D", "F", "J", "I")
        def norm(x): return "I" if x in INT_LIKE else x
        na, nb = norm(a), norm(b)
        if "R" in (type_category(na), type_category(nb)) or type_category(na) == "?" or type_category(nb) == "?":
            return None
        for t in seq:
            if na == t or nb == t:
                # choose highest rank among na, nb, t? simple: return first in seq present
                pass
        order = {"I": 0, "J": 1, "F": 2, "D": 3}
        return na if order[na] >= order[nb] else nb

    def apply_binop(self, op, lr, ld, rr, rd, line=None):
        if op == "+" and (ld == "Ljava/lang/String;" or rd == "Ljava/lang/String;"):
            # convert both to String and Rt.join
            ls = self.to_string(lr, ld)
            rs = self.to_string(rr, rd)
            mr = self.comp.resolve_method("Lcom/qinglv/player/Rt;", "join", ["Ljava/lang/String;", "Ljava/lang/String;"], self.uc.internal)
            return self.call(mr, None, [(ls, "Ljava/lang/String;"), (rs, "Ljava/lang/String;")], True, "static")
        if op in ("&&", "||"):
            self.xor_fail("logical op in binop", line)
        if op in ("+", "-", "*", "/", "%"):
            common = self.num_common(ld, rd)
            if common is None: self.xor_fail("bad arithmetic operands %s %s %s" % (ld, op, rd), line)
            la = self.coerce(lr, ld, common)
            ra = self.coerce(rr, rd, common)
            opmap = {"+": "add", "-": "sub", "*": "mul", "/": "div", "%": "rem"}
            suffix = {"I": "int", "J": "long", "F": "float", "D": "double"}[common]
            dst = self.alloc_t(width(common))
            self.emit(opmap[op] + "-" + suffix, dst, la, ra)
            return (dst, common)
        if op in ("&", "|", "^"):
            common = self.num_common(ld, rd)
            if common not in ("I", "J"): self.xor_fail("bitwise op needs integer", line)
            la = self.coerce(lr, ld, common); ra = self.coerce(rr, rd, common)
            opmap = {"&": "and", "|": "or", "^": "xor"}
            suffix = "int" if common == "I" else "long"
            dst = self.alloc_t(width(common))
            self.emit(opmap[op] + "-" + suffix, dst, la, ra)
            return (dst, common)
        if op in ("<<", ">>", ">>>"):
            if ld in INT_LIKE: common = "I"
            elif ld == "J": common = "J"
            else: self.xor_fail("shift needs integer", line)
            la = self.coerce(lr, ld, common)
            ra = self.coerce(rr, rd, "I")
            opmap = {"<<": "shl", ">>": "shr", ">>>": "ushr"}
            dst = self.alloc_t(width(common))
            self.emit(opmap[op] + ("-int" if common == "I" else "-long"), dst, la, ra)
            return (dst, common)
        self.xor_fail("unsupported binary op " + op, line)

    def to_string(self, reg, desc):
        if desc == "Ljava/lang/String;": return reg
        if desc == "N":
            return self.ld_string("null")
        if desc in INT_LIKE:
            pd = "I"
        elif desc in ("J", "F", "D"):
            pd = desc
        else:
            pd = "Ljava/lang/Object;"
        mr = self.comp.resolve_method("Ljava/lang/String;", "valueOf", [pd], self.uc.internal) if False else None
        # resolve via stub directly to avoid overload issues
        owner = "java/lang/String"
        descs = {"I": "(I)Ljava/lang/String;", "J": "(J)Ljava/lang/String;", "F": "(F)Ljava/lang/String;", "D": "(D)Ljava/lang/String;",
                 "Ljava/lang/Object;": "(Ljava/lang/Object;)Ljava/lang/String;"}
        d = descs[pd]
        params, _ret = dexlib.split_method_desc(d)
        ref = MethodRef(owner, "valueOf", d, ACC_PUBLIC | ACC_STATIC, params, "Ljava/lang/String;", False)
        return self.call(ref, None, [(reg, pd)], True, "static")[0]

    # ---------- conditionals ----------
    def is_null_literal(self, e):
        return e.kind == "Literal" and e.lit == "null"

    def emit_goto(self, target):
        self.emit("goto/32", target=target)

    def emit_ifz(self, cond, reg, target):
        self.emit("if-" + cond + "z", reg, target=target)

    def emit_if_cmp(self, cond, a, b, target, desc):
        self.move(S2, a, desc)
        self.move(S3, b, desc)
        self.emit("if-" + cond, S2, S3, target=target)

    def emit_float_cmp_branch(self, op, a, b, desc, target):
        if desc == "J":
            cmpop = "cmp-long"
        elif desc == "F":
            cmpop = "cmpl-float" if op in (">", ">=", "==", "!=") else "cmpg-float"
        else:
            cmpop = "cmpl-double" if op in (">", ">=", "==", "!=") else "cmpg-double"
        tmp = self.alloc_t(1)
        self.emit(cmpop, tmp, a, b)
        cond = {"==": "eq", "!=": "ne", "<": "lt", ">": "gt", "<=": "le", ">=": "ge"}[op]
        self.emit_ifz(cond, tmp, target)

    def compile_cond(self, e, T, F):
        k = e.kind
        if k == "Binary":
            op = e.op
            if op == "&&":
                mid = self.label("and")
                self.compile_cond(e.l, mid, F)
                self.emit_label(mid)
                self.compile_cond(e.r, T, F)
                return
            if op == "||":
                mid = self.label("or")
                self.compile_cond(e.l, T, mid)
                self.emit_label(mid)
                self.compile_cond(e.r, T, F)
                return
            if op in ("==", "!=", "<", ">", "<=", ">="):
                mark = self.temp_top
                if op in ("==", "!="):
                    if self.is_null_literal(e.l):
                        r, d = self.compile_expr(e.r)
                        if is_ref(d) or d == "N":
                            self.emit_ifz("eq" if op == "==" else "ne", r, T)
                            self.emit_goto(F)
                            self.temp_top = mark
                            return
                    if self.is_null_literal(e.r):
                        l, d = self.compile_expr(e.l)
                        if is_ref(d) or d == "N":
                            self.emit_ifz("eq" if op == "==" else "ne", l, T)
                            self.emit_goto(F)
                            self.temp_top = mark
                            return
                lr, ld = self.compile_expr(e.l)
                rr, rd = self.compile_expr(e.r)
                condname = {"==": "eq", "!=": "ne", "<": "lt", ">": "gt", "<=": "le", ">=": "ge"}[op]
                ref_compare = (op in ("==", "!=")) and (is_ref(ld) or is_ref(rd) or ld == "N" or rd == "N")
                if ref_compare:
                    self.emit_if_cmp(condname, lr, rr, T, "Ljava/lang/Object;")
                    self.emit_goto(F)
                    self.temp_top = mark
                    return
                common = self.num_common(ld, rd)
                if common is None:
                    self.xor_fail("cannot compare %s %s %s" % (ld, op, rd), e.line)
                la = self.coerce(lr, ld, common)
                ra = self.coerce(rr, rd, common)
                if common in ("J", "F", "D"):
                    self.emit_float_cmp_branch(op, la, ra, common, T)
                else:
                    self.emit_if_cmp(condname, la, ra, T, "I")
                self.emit_goto(F)
                self.temp_top = mark
                return
        if k == "Unary" and e.op == "!":
            self.compile_cond(e.expr, F, T)
            return
        if k == "Literal" and e.lit == "boolean":
            self.emit_goto(T if e.value else F)
            return
        r, d = self.compile_expr(e)
        self.emit_ifz("ne", r, T)
        self.emit_goto(F)

    def materialize_cond(self, e):
        res = self.alloc_t(1)
        branch_base = self.temp_top
        Lt = self.label("true"); Lf = self.label("false"); Le = self.label("end")
        self.compile_cond(e, Lt, Lf)
        self.temp_top = branch_base
        self.emit_label(Lt)
        self.emit("const/16", res, 1)
        self.emit_goto(Le)
        self.emit_label(Lf)
        self.emit("const/16", res, 0)
        self.emit_label(Le)
        return (res, "Z")

    # ---------- lvalues / assignment ----------
    def lvalue_prepare(self, lv):
        k = lv.kind
        if k == "Name":
            v = self.lookup_var(lv.name)
            if v is not None:
                return {"kind": "local", "reg": v[0], "desc": v[1]}
            fr = self.resolve_cur_field(lv.name)
            if fr.static:
                return {"kind": "sfield", "fr": fr, "desc": fr.desc}
            if self.is_static: self.xor_fail("instance field in static context", lv.line)
            return {"kind": "ifield", "fr": fr, "obj": ("P", 0), "desc": fr.desc}
        if k == "FieldAccess":
            base = lv.base; fname = lv.name
            if base.kind == "Name":
                td = self.type_desc_or_none(base.name)
                if td is not None:
                    internal = desc_to_internal(td)
                    fr = self.comp.resolve_field(internal, fname, self.uc.internal)
                    if not fr.static: self.xor_fail("instance field via type", lv.line)
                    return {"kind": "sfield", "fr": fr, "desc": fr.desc}
            obj, bd = self.compile_expr(base)
            internal = desc_to_internal(bd)
            if internal is None: self.xor_fail("field assignment on non-object", lv.line)
            fr = self.comp.resolve_field(internal, fname, self.uc.internal)
            if fr.static:
                return {"kind": "sfield", "fr": fr, "desc": fr.desc}
            return {"kind": "ifield", "fr": fr, "obj": obj, "desc": fr.desc}
        if k == "ArrayAccess":
            arr, ad = self.compile_expr(lv.base)
            if ad[0] != "[": self.xor_fail("array access on non-array", lv.line)
            idx, idd = self.compile_expr(lv.index)
            idx = self.coerce(idx, idd, "I")
            return {"kind": "array", "arr": arr, "idx": idx, "desc": ad[1:]}
        self.xor_fail("invalid assignment target", getattr(lv, "line", None))

    def lvalue_read(self, info):
        k = info["kind"]
        if k == "local":
            return (info["reg"], info["desc"])
        if k == "sfield":
            return self.sfield_get(info["fr"])
        if k == "ifield":
            return self.field_get(info["obj"], info["fr"])
        if k == "array":
            return self.array_get(info["arr"], info["idx"], info["desc"])
        self.xor_fail("bad lvalue")

    def lvalue_write(self, info, reg):
        k = info["kind"]; d = info["desc"]
        if k == "local":
            self.move(info["reg"], reg, d)
        elif k == "sfield":
            self.sfield_set(info["fr"], reg)
        elif k == "ifield":
            self.field_set(info["obj"], reg, info["fr"])
        elif k == "array":
            self.array_set(info["arr"], info["idx"], reg, d)
        else:
            self.xor_fail("bad lvalue")

    def compile_assign(self, e):
        op = e.op
        info = self.lvalue_prepare(e.lhs)
        if op == "=":
            rr, rd = self.compile_expr(e.rhs, expected=info["desc"])
            rr = self.coerce(rr, rd, info["desc"])
            self.lvalue_write(info, rr)
            return (rr, info["desc"])
        oldr, oldd = self.lvalue_read(info)
        mark = self.temp_top
        copy = self.alloc_t(width(oldd))
        self.move(copy, oldr, oldd)
        rr, rd = self.compile_expr(e.rhs)
        res, resd = self.apply_binop(op[:-1], copy, oldd, rr, rd, e.line)
        res = self.coerce(res, resd, info["desc"])
        self.lvalue_write(info, res)
        return (res, info["desc"])

    def compile_incdec(self, e):
        info = self.lvalue_prepare(e.expr)
        oldr, oldd = self.lvalue_read(info)
        mark = self.temp_top
        oldcopy = self.alloc_t(width(oldd))
        self.move(oldcopy, oldr, oldd)
        one = self.ld_int(1)
        op = "+" if e.op == "++" else "-"
        newv, newd = self.apply_binop(op, oldcopy, oldd, one, "I", e.line)
        newv = self.coerce(newv, newd, info["desc"])
        self.lvalue_write(info, newv)
        if e.kind == "Postfix":
            return (oldcopy, info["desc"])
        return (newv, info["desc"])

    def compile_ternary(self, e):
        res = self.alloc_t(2)
        branch_base = self.temp_top
        Lt = self.label("ternT"); Lf = self.label("ternF"); Le = self.label("ternE")
        self.compile_cond(e.cond, Lt, Lf)
        self.temp_top = branch_base
        self.emit_label(Lt)
        rt, dt = self.compile_expr(e.a)
        self.move(res, rt, dt)
        self.temp_top = branch_base
        self.emit_goto(Le)
        self.emit_label(Lf)
        rf, df = self.compile_expr(e.b)
        common = dt
        if dt == "N": common = df
        elif df == "N":
            if not is_ref(dt): self.xor_fail("bad ternary null", e.line)
        elif dt != df:
            common = self.num_common(dt, df)
            if common is None:
                self.xor_fail("ternary branch type mismatch %s vs %s" % (dt, df), e.line)
            if common == df and dt != df:
                # need conversion of true branch; re-copy via conversion into res (res 2 slots)
                # true value is in res as dt; convert in place
                conv = self.coerce(res, dt, common)
                self.move(res, conv, common)
            rf = self.coerce(rf, df, common)
        if df != common:
            rf = self.coerce(rf, df, common)
        self.move(res, rf, common)
        self.emit_label(Le)
        return (res, common)

    # ---------- statements ----------
    def compile_block(self, block):
        self.push_scope()
        for s in block.stmts:
            self.compile_stmt(s)
        self.pop_scope()

    def compile_stmt(self, s):
        base = self.temp_top
        try:
            self._compile_stmt_inner(s)
        finally:
            self.temp_top = base

    def _compile_stmt_inner(self, s):
        k = s.kind
        if k == "Empty":
            return
        if k == "Block":
            self.compile_block(s); return
        if k == "VarDecl":
            for (type_str, name, init) in s.vars:
                td = self.resolve_type(type_str)
                reg = self.alloc_local(td)
                if init is not None:
                    if init.kind == "ArrayInit":
                        vr, vd = self.compile_array_init(td, init.elems)
                    else:
                        vr, vd = self.compile_expr(init, expected=td)
                    vr = self.coerce(vd and vr or vr, vd, td)
                    self.move(reg, vr, td)
                self.declare_local(name, td, reg)
            return
        if k == "ExprStmt":
            mark = self.temp_top
            e = s.expr
            # discard result of calls cleanly
            self.compile_expr(e, need_value=False)
            self.temp_top = mark
            return
        if k == "If":
            Lt = self.label("ifT"); Lf = self.label("ifF"); Le = self.label("ifE")
            self.compile_cond(s.cond, Lt, Lf)
            self.emit_label(Lt)
            self.compile_stmt(s.then)
            if s.els is not None:
                self.emit_goto(Le)
            self.emit_label(Lf)
            if s.els is not None:
                self.compile_stmt(s.els)
                self.emit_label(Le)
            return
        if k == "While":
            Lc = self.label("whileC"); Lb = self.label("whileB"); Le = self.label("whileE")
            self.emit_label(Lc)
            self.compile_cond(s.cond, Lb, Le)
            self.emit_label(Lb)
            self.break_stack.append(Le); self.continue_stack.append(Lc)
            self.compile_stmt(s.body)
            self.break_stack.pop(); self.continue_stack.pop()
            self.emit_goto(Lc)
            self.emit_label(Le)
            return
        if k == "For":
            self.push_scope()
            if s.init is not None:
                self.compile_stmt(s.init)
            Lc = self.label("forC"); Lb = self.label("forB"); Lu = self.label("forU"); Le = self.label("forE")
            self.emit_label(Lc)
            if s.cond is not None:
                self.compile_cond(s.cond, Lb, Le)
            else:
                self.emit_goto(Lb)
            self.emit_label(Lb)
            self.break_stack.append(Le); self.continue_stack.append(Lu)
            self.compile_stmt(s.body)
            self.break_stack.pop(); self.continue_stack.pop()
            self.emit_label(Lu)
            mark = self.temp_top
            for u in s.updates:
                self.compile_expr(u, need_value=False)
                self.temp_top = mark
            self.emit_goto(Lc)
            self.emit_label(Le)
            self.pop_scope()
            return
        if k == "Return":
            if s.expr is None:
                if self.um.ret != "V":
                    self.xor_fail("missing return value", s.line)
                self.emit("return-void")
                return
            if self.um.ret == "V":
                self.xor_fail("return value in void method", s.line)
            r, d = self.compile_expr(s.expr, expected=self.um.ret)
            r = self.coerce(r, d, self.um.ret)
            if self.um.ret in ("J", "D"): self.emit("return-wide", r)
            elif is_ref(self.um.ret): self.emit("return-object", r)
            else: self.emit("return", r)
            return
        if k == "Break":
            if not self.break_stack: self.xor_fail("break outside loop", s.line)
            self.emit_goto(self.break_stack[-1]); return
        if k == "Continue":
            if not self.continue_stack: self.xor_fail("continue outside loop", s.line)
            self.emit_goto(self.continue_stack[-1]); return
        if k == "Throw":
            r, d = self.compile_expr(s.expr)
            self.emit("throw", r); return
        if k == "CtorCall":
            if not self.is_ctor or self.ctor_called:
                self.xor_fail("misplaced constructor call", s.line)
            self.compile_ctor_call(s)
            return
        if k == "Try":
            Lstart = self.label("tryS"); Lend = self.label("tryE"); Lafter = self.label("tryA")
            self.emit_label(Lstart)
            self.compile_block(s.block)
            self.emit_label(Lend)
            self.emit_goto(Lafter)
            handlers = []
            for (ctype, cname, cblock) in s.catches:
                td = self.resolve_type(ctype)
                Lh = self.label("catch")
                self.emit_label(Lh)
                ereg = self.alloc_local(td)
                self.emit("move-exception", ereg)
                self.push_scope()
                self.declare_local(cname, td, ereg)
                for st in cblock.stmts:
                    self.compile_stmt(st)
                self.pop_scope()
                handlers.append((None if td == "Ljava/lang/Throwable;" else td, Lh))
            # catch-all ordering: Throwable must be last; if provided before others adjust by keeping AST order; caller responsibility
            self.emit_label(Lafter)
            self.tries.append(TryBlock(Lstart, Lend, handlers))
            return
        self.xor_fail("unsupported stmt kind " + k, getattr(s, "line", None))

    def compile_ctor_call(self, s):
        self.ctor_called = True
        target = s.target
        owner = self.uc.super_internal if target == "super" else self.uc.internal
        argpairs = [self.compile_expr(a) for a in s.args]
        argdescs = [d for (r, d) in argpairs]
        mr = self.comp.resolve_method(internal_to_desc(owner), "<init>", argdescs, self.uc.internal)
        triples = self.triple_direct(("P", 0), self.uc.desc, mr, argpairs)
        self.emit_invoke("direct", owner, "<init>", mr.desc, triples, "V", False)

    def compile_constructor_body(self):
        stmts = self.um.body.stmts if self.um.body is not None else []
        idx = 0
        delegating = False
        if stmts and stmts[0].kind == "CtorCall":
            delegating = stmts[0].target == "this"
            self.compile_ctor_call(stmts[0]); idx = 1
        else:
            # implicit super()
            owner = self.uc.super_internal
            mr = self.comp.resolve_method(internal_to_desc(owner), "<init>", [], self.uc.internal)
            triples = self.triple_direct(("P", 0), self.uc.desc, mr, [])
            self.emit_invoke("direct", owner, "<init>", mr.desc, triples, "V", False)
            self.ctor_called = True
        if not delegating:
            for f in self.uc.fields:
                if (not (f.access & ACC_STATIC)) and f.init is not None:
                    mark = self.temp_top
                    vr, vd = self.compile_expr(f.init, expected=f.desc)
                    vr = self.coerce(vr, vd, f.desc)
                    fr = FieldRef(self.uc.internal, f.name, f.desc, f.access, False, None, True)
                    self.field_set(("P", 0), vr, fr)
                    self.temp_top = mark
        for st in stmts[idx:]:
            self.compile_stmt(st)
        self.finish_void_fallthrough()

    def finish_void_fallthrough(self):
        need = True
        for it in reversed(self.items):
            if isinstance(it, Label):
                break
            if isinstance(it, SI):
                if it.name in ("return-void", "return", "return-wide", "return-object", "throw", "goto/32"):
                    need = False
                break
        if need:
            self.emit("return-void")

    # ---------- finalize ----------
    def finish(self):
        # If the method body ends with a label, append a safe default return so branches to that
        # label never fall off the end of the code (valid for the DEX verifier even if unreachable).
        if self.items and isinstance(self.items[-1], Label):
            rt = self.um.ret
            if rt == "V":
                self.emit("return-void")
            elif rt in ("J", "D"):
                self.emit("const-wide/16", S0, 0)
                self.emit("return-wide", S0)
            elif is_ref(rt):
                self.emit("const/16", S0, 0)
                self.emit("return-object", S0)
            else:
                self.emit("const/16", S0, 0)
                self.emit("return", S0)
        total = 6 + self.local_slots + self.max_temp + self.ins_size
        if total > 255:
            self.xor_fail("method %s.%s needs %d registers (>255); split it" % (self.uc.internal, self.um.name, total))
        if self.max_outs > 255:
            self.xor_fail("too many outgoing args in %s.%s" % (self.uc.internal, self.um.name))
        base_l = 6
        base_t = 6 + self.local_slots
        base_p = base_t + self.max_temp
        def map_reg(r):
            if not (isinstance(r, tuple) and len(r) == 2):
                self.xor_fail("bad register %r" % (r,))
            k, i = r
            if k == "S": return i
            if k == "L": return base_l + i
            if k == "T": return base_t + i
            if k == "P": return base_p + i
            self.xor_fail("bad register kind %r" % (r,))
        def map_arg(a):
            if isinstance(a, tuple) and len(a) == 2 and a[0] in ("L", "T", "P", "S"):
                v = map_reg(a)
                if v < 0 or v >= total:
                    self.xor_fail("register out of range %r -> %d (total %d)" % (a, v, total))
                return v
            return a
        items = []
        for it in self.items:
            if isinstance(it, Label):
                items.append(it); continue
            op, fmt = OP[it.name]
            args = []
            for a in it.args:
                if isinstance(a, tuple) and len(a) == 2 and a[0] in ("L", "T", "P", "S"):
                    args.append(map_reg(a))
                else:
                    args.append(a)
            # sanity: 4-bit register formats must only carry scratch regs (0..5)
            if fmt == "12x":
                if not (args[0] < 16 and args[1] < 16): self.xor_fail("12x reg >=16 in %s: %r" % (it.name, args))
            elif fmt == "22c":
                if not (args[0] < 16 and args[1] < 16): self.xor_fail("22c reg >=16 in %s: %r" % (it.name, args))
            elif fmt == "22t":
                if not (args[0] < 16 and args[1] < 16): self.xor_fail("22t reg >=16 in %s: %r" % (it.name, args))
            # 8-bit register formats must be <256 (total<=255 ensures)
            items.append(dexlib.Insn(op, fmt, args, it.name, it.target))
        code = Code(total, self.ins_size, self.max_outs, items, self.tries)
        return code

    def compile(self):
        if self.is_ctor:
            self.compile_constructor_body()
        else:
            self.compile_block(self.um.body)
            if self.um.ret == "V":
                self.finish_void_fallthrough()
        return self.finish()


# =====================================================================
# Driver
# =====================================================================
def compile_sources(units, out_dex=None, verbose=False):
    comp = Compiler(verbose=verbose)
    comp.register_units(units)
    dclasses = []
    for uc in comp.user_classes.values():
        dc = DexClass(uc.desc, uc.access, internal_to_desc(uc.super_internal),
                      [internal_to_desc(x) for x in uc.interfaces],
                      source_file=uc.uctx.filename.rsplit("/", 1)[-1] if uc.uctx.filename else None)
        for f in uc.fields:
            dc.add_field(f.access, f.name, f.desc)
        for um in uc.methods:
            if um.body is None:
                dc.add_method(um.access, um.name, um.desc, None)
                continue
            if verbose:
                print("  compiling %s.%s %s" % (uc.name, um.name, um.desc), flush=True)
            mc = MethodCompiler(comp, uc, um)
            try:
                code = mc.compile()
            except CompileError as ex:
                msg = "in %s.%s %s: %s" % (uc.internal.replace("/", "."), um.name, um.desc, ex)
                raise CompileError(msg, getattr(um, "line", None), None, uc.uctx.filename)
            dc.add_method(um.access, um.name, um.desc, code)
        dclasses.append(dc)
    writer = DexWriter(dclasses)
    code_map = []
    for dc in dclasses:
        for dm in dc.methods:
            if dm.code is not None:
                code_map.append((dc.desc, dm.name, dm.desc, dm.code))
    writer.codes = code_map
    dex = writer.build()
    if out_dex:
        with open(out_dex, "wb") as f:
            f.write(dex)
    return dex, writer, comp

def compile_files(paths, out_dex=None, verbose=False):
    units = []
    for p in paths:
        src = open(p, encoding="utf-8").read()
        units.append(parse_source(src, os.path.basename(p)))
    return compile_sources(units, out_dex, verbose)

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("-o", "--output", default="/tmp/classes.dex")
    ap.add_argument("-v", "--verbose", action="store_true")
    a = ap.parse_args()
    files = []
    for x in a.inputs:
        if os.path.isdir(x):
            files.extend(sorted(glob.glob(os.path.join(x, "**", "*.j"), recursive=True)))
        else:
            files.append(x)
    try:
        dex, w, comp = compile_files(files, a.output, a.verbose)
        print("OK %s: %d bytes, %d classes, %d methods, %d strings" % (a.output, len(dex), len(w.classes), len(w.methods), len(w.strings)))
    except CompileError as e:
        print("COMPILE ERROR:", e)
        sys.exit(1)
