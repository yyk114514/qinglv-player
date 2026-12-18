"""Approximate ART-style register type verifier for our generated Dalvik subset."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dexlib, android_db, java_stubs

class TV:
    def __init__(self, comp):
        self.comp = comp
        self.cache = {}
    def desc_type(self, d):
        if d == "V": return "V"
        if d in "ZBSCI": return "I"
        if d == "F": return "F"
        if d in "JD": return "W"
        if d.startswith("L") or d.startswith("["): return "R:" + d
        return "X"
    def type_desc(self, t):
        if t in ("I", "K", "N"): return "I"  # not exact
        if t == "F": return "F"
        if t == "W": return "J"
        if t.startswith("R:"): return t[2:]
        return "Ljava/lang/Object;"
    def is_ref(self, t): return t.startswith("R:") or t == "N"
    def is_assignable(self, td, target):
        if td == "N": return target.startswith(("L", "["))
        if not td.startswith("R:"): return False
        d = td[2:]
        if d == target: return True
        try:
            return self.comp.is_assignable(d, target)
        except Exception:
            return target == "Ljava/lang/Object;"
    def merge_ref(self, a, b):
        da, db = a[2:], b[2:]
        if da == db: return a
        if da.startswith("[") or db.startswith("["):
            return "R:Ljava/lang/Object;"
        ia = da[1:-1] if da.startswith("L") and da.endswith(";") else da
        ib = db[1:-1] if db.startswith("L") and db.endswith(";") else db
        # find common superclass
        anc = self.ancestors(ia)
        curb = ib
        guard = 0
        while curb is not None and guard < 64:
            guard += 1
            if curb in anc: return "R:L" + curb + ";"
            try: m = self.comp.meta(curb)
            except Exception: break
            curb = m.super_internal
        return "R:Ljava/lang/Object;"
    def ancestors(self, internal):
        out = set(); q = [internal]
        while q:
            c = q.pop()
            if c in out: continue
            out.add(c)
            try: m = self.comp.meta(c)
            except Exception: continue
            if m.super_internal: q.append(m.super_internal)
            q.extend(m.interfaces)
        return out
    def merge(self, a, b):
        if a == b: return a
        if a == "U": return b
        if b == "U": return a
        if a == "X" or b == "X": return "X"
        if a == "N":
            return b if (b.startswith("R:") or b in ("I", "F")) else ("X" if b == "W" else b)
        if b == "N":
            return a if (a.startswith("R:") or a in ("I", "F")) else ("X" if a == "W" else a)
        if a == "K":
            if b in ("I", "F"): return b
            return "X"
        if b == "K":
            if a in ("I", "F"): return a
            return "X"
        if a.startswith("R:") and b.startswith("R:"):
            return self.merge_ref(a, b)
        return "X"
    def merge_states(self, s1, s2):
        out = []; changed = False
        for x, y in zip(s1, s2):
            m = self.merge(x, y)
            out.append(m)
            if m != x: changed = True
        return tuple(out), changed

def verify_code_types(code, method_key, comp, tv, verbose=False):
    errs = []
    # method_key: (class_desc, name, desc)
    cd, mn, md = method_key
    # layout
    addr = 0; insns = []
    for it in code.items:
        if isinstance(it, dexlib.Label): continue
        insns.append((addr, it)); addr += it.size()
    by_addr = {a: it for a, it in insns}
    addrs = [a for a, _ in insns]
    next_addr = {}
    for i, (a, it) in enumerate(insns):
        next_addr[a] = insns[i + 1][0] if i + 1 < len(insns) else None
    end = addr
    labels = code.labels
    # try ranges
    try_ranges = []
    for tb in code.tries:
        s = labels[tb.start]; e = labels[tb.end]
        hs = [labels[hl] for (_, hl) in tb.handlers]
        try_ranges.append((s, e, hs))
    # entry state
    n = code.registers_size
    st = ["U"] * n
    is_static = method_key[3] if len(method_key) > 3 else None
    params, ret = dexlib.split_method_desc(md)
    # determine static by name? Use method metadata from comp meta (own classes)
    ci = comp.meta(cd[1:-1])
    acc_list = [a for (d, a) in ci.methods.get(mn, []) if d == md]
    static = bool(acc_list and (acc_list[0] & 0x8)) or mn == "<clinit>"
    # parameters occupy last ins_size regs
    ins = code.ins_size
    base = n - ins
    idx = base
    if not static:
        st[idx] = "R:" + cd; idx += 1
    for p in params:
        t = tv.desc_type(p)
        if t == "W":
            st[idx] = "W"; st[idx + 1] = "W"; idx += 2
        else:
            st[idx] = t; idx += 1
    if idx != n:
        errs.append("ins_size mismatch for %s.%s%s" % (cd, mn, md)); return errs
    entry = tuple(st)
    states = {0: entry}
    result_types = {}
    work = [0]
    in_work = set([0])
    def merge_into(a, state):
        if a is None or a not in by_addr: return
        if a in states:
            m, ch = tv.merge_states(states[a], state)
            if ch:
                states[a] = m
                if a not in in_work:
                    work.append(a); in_work.add(a)
        else:
            states[a] = state
            if a not in in_work:
                work.append(a); in_work.add(a)
    def fail(a, msg):
        errs.append("%s.%s%s @%d: %s" % (cd.split('/')[-1], mn, md, a, msg))
    steps = 0
    while work:
        a = work.pop(0); in_work.discard(a)
        steps += 1
        if steps > 20000:
            errs.append("verification step limit %s.%s%s" % (cd, mn, md)); break
        if a not in by_addr: continue
        it = by_addr[a]
        s = list(states[a])
        nm = it.name; fmt = it.fmt; args = it.args
        # helper access
        def rd(r, what=""):
            if not (0 <= r < n):
                fail(a, "reg out of range %d" % r); return "X"
            t = s[r]
            if t == "U": fail(a, "%s reads undefined v%d (%s %r)" % (what, r, nm, args)); return "X"
            if t == "X": fail(a, "%s reads conflict v%d (%s %r)" % (what, r, nm, args)); return "X"
            return t
        def wr(r, t):
            if not (0 <= r < n): fail(a, "reg out of range %d" % r); return
            if t == "W":
                s[r] = "W"; s[r + 1] = "W"
            else:
                s[r] = t
        def expect(t, kind, r, what=""):
            # kind: 'I','F','W','ref',desc (allow R:desc notation)
            if kind.startswith("R:"): kind = kind[2:]
            ok = False
            if kind == "ref": ok = tv.is_ref(t)
            elif kind in ("I", "F"):
                ok = (t == kind or t == "K" or t == "N")
            elif kind == "W": ok = (t == "W")
            elif kind.startswith("L") or kind.startswith("["):
                ok = tv.is_assignable(t, kind)
            elif kind == "any32": ok = (t in ("I", "F", "K", "N") or t.startswith("R:"))
            if not ok:
                fail(a, "%s type mismatch for v%d (%s): got %s expected %s [%s %r]" % (what, r, nm, t, kind, nm, args))
        nxt = next_addr[a]
        succ = []
        # transfer
        if nm == "nop":
            succ = [nxt]
        elif nm in ("move/from16", "move"):
            t = rd(args[1]); wr(args[0], t); succ = [nxt]
        elif nm in ("move-object/from16", "move-object"):
            t = rd(args[1]); expect(t, "ref", args[1], "move-object src"); wr(args[0], t); succ = [nxt]
        elif nm in ("move-wide/from16", "move-wide"):
            t = rd(args[1]); expect(t, "W", args[1], "move-wide src"); wr(args[0], "W"); succ = [nxt]
        elif nm == "move-result":
            if a not in result_types: fail(a, "no pending result for move-result")
            else: wr(args[0], result_types[a])
            succ = [nxt]
        elif nm == "move-result-object":
            if a not in result_types: fail(a, "no pending result for move-result-object")
            else:
                rt = result_types[a]
                if not tv.is_ref(rt): fail(a, "move-result-object but invoke returned %s" % rt)
                wr(args[0], rt)
            succ = [nxt]
        elif nm == "move-result-wide":
            if a not in result_types: fail(a, "no pending result for move-result-wide")
            else: wr(args[0], "W")
            succ = [nxt]
        elif nm == "move-exception":
            wr(args[0], "R:Ljava/lang/Throwable;"); succ = [nxt]
        elif nm in ("const/16", "const", "const/high16", "const/4"):
            v = args[1]
            bits = v & 0xFFFFFFFF
            wr(args[0], "N" if bits == 0 else "K"); succ = [nxt]
        elif nm in ("const-wide/16", "const-wide/32", "const-wide"):
            wr(args[0], "W"); succ = [nxt]
        elif nm == "const-string":
            wr(args[0], "R:Ljava/lang/String;"); succ = [nxt]
        elif nm == "const-class":
            wr(args[0], "R:Ljava/lang/Class;"); succ = [nxt]
        elif nm.startswith("return") or nm == "throw":
            if nm == "return-void":
                if ret != "V": fail(a, "return-void in non-void")
            elif nm == "return":
                t = rd(args[0]); expect(t, tv.desc_type(ret) if tv.desc_type(ret) in ("I", "F") else "I", args[0], "return")
            elif nm == "return-wide":
                t = rd(args[0]); expect(t, "W", args[0], "return-wide")
                if ret not in ("J", "D"): fail(a, "return-wide for ret " + ret)
            elif nm == "return-object":
                t = rd(args[0]); expect(t, "ref", args[0], "return-object")
                if not (ret.startswith("L") or ret.startswith("[")): fail(a, "return-object for ret " + ret)
                elif not tv.is_assignable(t, ret): fail(a, "return-object type %s not assignable to %s" % (t, ret))
            elif nm == "throw":
                t = rd(args[0]); expect(t, "ref", args[0], "throw")
            succ = []
        elif nm == "goto/32" or nm == "goto/16" or nm == "goto":
            succ = [labels[it.target]]
        elif nm in ("if-eq", "if-ne", "if-lt", "if-ge", "if-gt", "if-le"):
            A, B = args[0], args[1]
            ta, tb = rd(A), rd(B)
            if nm in ("if-lt", "if-ge", "if-gt", "if-le"):
                expect(ta, "I", A, "if"); expect(tb, "I", B, "if")
            else:
                if not ((ta in ("I", "K", "N", "F") and tb in ("I", "K", "N", "F")) or (tv.is_ref(ta) and tv.is_ref(tb))):
                    fail(a, "if-eq/ne incompatible types %s %s" % (ta, tb))
            succ = [labels[it.target], nxt]
        elif nm in ("if-eqz", "if-nez", "if-ltz", "if-gez", "if-gtz", "if-lez"):
            A = args[0]; ta = rd(A)
            if nm in ("if-ltz", "if-gez", "if-gtz", "if-lez"):
                expect(ta, "I", A, "ifz")
            else:
                if ta == "W" or ta == "X": fail(a, "if-eqz/nez on %s" % ta)
            succ = [labels[it.target], nxt]
        elif nm in ("iget", "iget-wide", "iget-object", "iget-boolean", "iget-byte", "iget-char", "iget-short"):
            d, objr, ref = args[0], args[1], args[2]
            owner, fname, fdesc = ref[1], ref[2], ref[3]
            expect(rd(objr), owner, objr, "iget obj")
            wr(d, tv.desc_type(fdesc)); succ = [nxt]
        elif nm in ("iput", "iput-wide", "iput-object", "iput-boolean", "iput-byte", "iput-char", "iput-short"):
            valr, objr, ref = args[0], args[1], args[2]
            owner, fname, fdesc = ref[1], ref[2], ref[3]
            expect(rd(valr), tv.desc_type(fdesc), valr, "iput val")
            expect(rd(objr), owner, objr, "iput obj")
            succ = [nxt]
        elif nm in ("sget", "sget-wide", "sget-object", "sget-boolean", "sget-byte", "sget-char", "sget-short"):
            d, ref = args[0], args[1]
            wr(d, tv.desc_type(ref[3])); succ = [nxt]
        elif nm in ("sput", "sput-wide", "sput-object", "sput-boolean", "sput-byte", "sput-char", "sput-short"):
            valr, ref = args[0], args[1]
            expect(rd(valr), tv.desc_type(ref[3]), valr, "sput val"); succ = [nxt]
        elif nm in ("aget", "aget-wide", "aget-object", "aget-boolean", "aget-byte", "aget-char", "aget-short"):
            d, arr, idxr = args[0], args[1], args[2]
            ta = rd(arr); expect(rd(idxr), "I", idxr, "aget idx")
            if not (ta.startswith("R:[") or ta == "N"): fail(a, "aget on non-array type %s" % ta); elem = "I"
            elif ta == "N": elem = "I"
            else:
                ad = ta[2:]  # array desc after R:
                elem = tv.desc_type(ad[1:]) if len(ad) > 1 else "I"
            if nm == "aget-object": wr(d, elem if elem.startswith("R:") or elem == "N" else "R:Ljava/lang/Object;")
            elif nm == "aget-wide": wr(d, "W")
            else: wr(d, elem if elem in ("I", "F") else "I")
            succ = [nxt]
        elif nm in ("aput", "aput-wide", "aput-object", "aput-boolean", "aput-byte", "aput-char", "aput-short"):
            valr, arr, idxr = args[0], args[1], args[2]
            ta = rd(arr); expect(rd(idxr), "I", idxr, "aput idx")
            vt = rd(valr)
            if not (ta.startswith("R:[") or ta == "N"): fail(a, "aput on non-array type %s" % ta); succ = [nxt]
            else:
                if ta == "N": elem = "I"
                else:
                    ad = ta[2:]; elem = tv.desc_type(ad[1:]) if len(ad) > 1 else "I"
                if nm == "aput-object": expect(vt, elem[2:] if elem.startswith("R:") else "ref", valr, "aput-object")
                elif nm == "aput-wide": expect(vt, "W", valr, "aput-wide")
                else: expect(vt, elem if elem in ("I", "F") else "I", valr, "aput")
                succ = [nxt]
        elif nm == "array-length":
            d, arr = args[0], args[1]
            ta = rd(arr)
            if not (ta.startswith("R:[") or ta == "N"): fail(a, "array-length on %s" % ta)
            wr(d, "I"); succ = [nxt]
        elif nm == "new-array":
            d, sz, ref = args[0], args[1], args[2]
            expect(rd(sz), "I", sz, "new-array size")
            wr(d, "R:" + ref[1]); succ = [nxt]
        elif nm == "new-instance":
            wr(args[0], "R:" + args[1][1]); succ = [nxt]
        elif nm == "instance-of":
            d, objr, ref = args[0], args[1], args[2]
            if not tv.is_ref(rd(objr)): fail(a, "instance-of on %s" % rd(objr))
            wr(d, "I"); succ = [nxt]
        elif nm == "check-cast":
            r, ref = args[0], args[1]
            t = rd(r)
            if not tv.is_ref(t): fail(a, "check-cast on %s" % t)
            wr(r, "R:" + ref[1]); succ = [nxt]
        elif nm in ("invoke-virtual/range", "invoke-super/range", "invoke-direct/range", "invoke-static/range", "invoke-interface/range"):
            start, count, ref = args
            owner, name, mdesc = ref[1], ref[2], ref[3]
            is_static_call = nm.startswith("invoke-static") or (nm == "invoke-super/range" and False)
            # use actual method staticness for invokes? instruction kind determines args: static has no receiver
            mparams, mret = dexlib.split_method_desc(mdesc)
            k = start
            if not nm.startswith("invoke-static"):
                if not (0 <= k < n): fail(a, "invoke receiver out of range")
                else:
                    rt = rd(k, "invoke receiver")
                    if not tv.is_ref(rt): fail(a, "invoke receiver not ref: %s (%s->%s)" % (rt, owner, name))
                    if nm in ("invoke-virtual/range", "invoke-interface/range", "invoke-super/range") and owner.startswith("L") and not tv.is_assignable(rt, owner):
                        fail(a, "invoke receiver %s not assignable to owner %s (%s)" % (rt, owner, name))
                k += 1
            okargs = True
            for p in mparams:
                pt = tv.desc_type(p)
                if k >= n: fail(a, "invoke args past regs"); okargs = False; break
                t = rd(k, "invoke arg %s.%s" % (owner, name))
                if pt == "W":
                    expect(t, "W", k, "invoke wide arg %s.%s" % (owner, name)); k += 2
                elif pt == "F":
                    expect(t, "F", k, "invoke float arg %s.%s" % (owner, name)); k += 1
                elif pt == "I":
                    expect(t, "I", k, "invoke int arg %s.%s" % (owner, name)); k += 1
                else:
                    expect(t, pt, k, "invoke ref arg %s.%s" % (owner, name)); k += 1
            if k - start != count:
                fail(a, "invoke count mismatch computed %d insn %d" % (k - start, count))
            if nxt is not None:
                result_types[nxt] = tv.desc_type(mret)
            succ = [nxt]
        elif nm in ("add-int", "sub-int", "mul-int", "div-int", "rem-int", "and-int", "or-int", "xor-int", "shl-int", "shr-int", "ushr-int"):
            d, x, y = args
            expect(rd(x), "I", x, "binop"); expect(rd(y), "I", y, "binop"); wr(d, "I"); succ = [nxt]
        elif nm in ("add-long", "sub-long", "mul-long", "div-long", "rem-long", "and-long", "or-long", "xor-long", "add-double", "sub-double", "mul-double", "div-double", "rem-double"):
            d, x, y = args
            expect(rd(x), "W", x, "wide binop"); expect(rd(y), "W", y, "wide binop"); wr(d, "W"); succ = [nxt]
        elif nm in ("shl-long", "shr-long", "ushr-long"):
            d, x, y = args
            expect(rd(x), "W", x, "shift-long"); expect(rd(y), "I", y, "shift-long"); wr(d, "W"); succ = [nxt]
        elif nm in ("add-float", "sub-float", "mul-float", "div-float", "rem-float"):
            d, x, y = args
            expect(rd(x), "F", x, "float binop"); expect(rd(y), "F", y, "float binop"); wr(d, "F"); succ = [nxt]
        elif nm in ("cmpl-float", "cmpg-float"):
            d, x, y = args
            expect(rd(x), "F", x, "cmp-float"); expect(rd(y), "F", y, "cmp-float"); wr(d, "I"); succ = [nxt]
        elif nm in ("cmpl-double", "cmpg-double"):
            d, x, y = args
            expect(rd(x), "W", x, "cmp-double"); expect(rd(y), "W", y, "cmp-double"); wr(d, "I"); succ = [nxt]
        elif nm == "cmp-long":
            d, x, y = args
            expect(rd(x), "W", x, "cmp-long"); expect(rd(y), "W", y, "cmp-long"); wr(d, "I"); succ = [nxt]
        elif nm in ("neg-int", "not-int"):
            expect(rd(args[1]), "I", args[1], nm); wr(args[0], "I"); succ = [nxt]
        elif nm in ("neg-long", "not-long"):
            expect(rd(args[1]), "W", args[1], nm); wr(args[0], "W"); succ = [nxt]
        elif nm == "neg-float":
            expect(rd(args[1]), "F", args[1], nm); wr(args[0], "F"); succ = [nxt]
        elif nm == "neg-double":
            expect(rd(args[1]), "W", args[1], nm); wr(args[0], "W"); succ = [nxt]
        elif nm in ("int-to-long", "int-to-double"):
            expect(rd(args[1]), "I", args[1], nm); wr(args[0], "W"); succ = [nxt]
        elif nm == "int-to-float":
            expect(rd(args[1]), "I", args[1], nm); wr(args[0], "F"); succ = [nxt]
        elif nm == "float-to-int":
            expect(rd(args[1]), "F", args[1], nm); wr(args[0], "I"); succ = [nxt]
        elif nm in ("int-to-byte", "int-to-char", "int-to-short"):
            expect(rd(args[1]), "I", args[1], nm); wr(args[0], "I"); succ = [nxt]
        elif nm in ("long-to-int", "double-to-int"):
            expect(rd(args[1]), "W", args[1], nm); wr(args[0], "I"); succ = [nxt]
        elif nm in ("long-to-float", "double-to-float"):
            expect(rd(args[1]), "W", args[1], nm); wr(args[0], "F"); succ = [nxt]
        elif nm in ("float-to-long", "float-to-double"):
            expect(rd(args[1]), "F", args[1], nm); wr(args[0], "W"); succ = [nxt]
        elif nm in ("long-to-double", "double-to-long"):
            expect(rd(args[1]), "W", args[1], nm); wr(args[0], "W"); succ = [nxt]
        elif nm == "float-to-double":
            expect(rd(args[1]), "F", args[1], nm); wr(args[0], "W"); succ = [nxt]
        else:
            fail(a, "unsupported opcode in type verifier: " + nm)
            succ = [nxt]
        # propagate normal successors
        state_t = tuple(s)
        if liveness_ok(nm):
            for x in succ:
                merge_into(x, state_t)
        # exception edges (approximate: any instruction in a try range may throw; use pre-state)
        for (ts, te, hs) in try_ranges:
            if ts <= a < te:
                # For invoke/others, handler line = pre-instruction state (with overwritten regs? use current state conservative)
                for h in hs:
                    merge_into(h, state_t)
    return errs

def liveness_ok(nm):
    return True

def verify_writer_types(writer, comp):
    tv = TV(comp)
    all_errs = []
    for (cd, mn, md, code) in getattr(writer, "codes", []):
        errs = verify_code_types(code, (cd, mn, md), comp, tv)
        if errs:
            all_errs.extend(errs[:8])
    return all_errs
