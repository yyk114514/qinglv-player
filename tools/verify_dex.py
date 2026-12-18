"""Static structural verifier for compiled MethodCompiler Code objects."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dexlib

FOURBIT = {"12x": (0, 1), "22c": (0, 1), "22t": (0, 1), "22s": (0, 1)}
EIGHTBIT = {"11x": (0,), "21c": (0,), "21s": (0,), "21h": (0,), "21t": (0,), "22x": (0,), "23x": (0, 1, 2),
            "31i": (0,), "31c": (0,), "51l": (0,), "35c": ()}
TERMINATORS = ("return-void", "return", "return-wide", "return-object", "throw", "goto/32", "goto/16", "goto")

def verify_code(code, label):
    errs = []
    labels = code.labels
    # layout: address -> insn
    addr = 0
    insns = []  # (addr, insn)
    for it in code.items:
        if isinstance(it, dexlib.Label):
            continue
        insns.append((addr, it))
        addr += it.size()
    end = addr
    if end != code.insns_size:
        errs.append("insns_size mismatch")
    by_addr = {a: it for a, it in insns}
    addrs = set(by_addr.keys())
    # register/format checks
    for a, it in insns:
        fmt = it.fmt
        regs = code.registers_size
        if fmt in FOURBIT:
            for i in FOURBIT[fmt]:
                if not (0 <= it.args[i] < 16):
                    errs.append("4-bit reg out of range at %d: %s %r" % (a, it.name, it.args))
        if fmt in EIGHTBIT:
            for i in EIGHTBIT[fmt]:
                if not (0 <= it.args[i] < 256):
                    errs.append("8-bit reg out of range at %d: %s %r" % (a, it.name, it.args))
        # all register-like args within registers_size
        if fmt in ("11x", "21c", "21s", "21h", "21t", "31i", "31c", "51l"):
            if not (0 <= it.args[0] < regs): errs.append("reg >= regs at %d %s" % (a, it.name))
        elif fmt == "22x":
            if not (0 <= it.args[0] < regs and 0 <= it.args[1] < regs): errs.append("reg >= regs at %d %s" % (a, it.name))
        elif fmt == "23x":
            if not all(0 <= x < regs for x in it.args): errs.append("reg >= regs at %d %s" % (a, it.name))
        elif fmt in ("12x", "22c", "22t", "22s"):
            if not all(0 <= x < regs for x in it.args[:2]): errs.append("reg >= regs at %d %s" % (a, it.name))
        elif fmt == "3rc":
            start, count, ref = it.args
            if start < 0 or start + count > regs:
                errs.append("invoke-range range out of bounds at %d: start=%d count=%d regs=%d (%s)" % (a, start, count, regs, ref))
            if count > code.outs_size:
                errs.append("invoke-range count %d > outs_size %d at %d" % (count, code.outs_size, a))
        elif fmt == "35c":
            if len(it.args[0]) > 5: errs.append("35c too many args")
        # branches
        if it.target is not None:
            if it.target not in labels:
                errs.append("target label missing at %d" % a); continue
            t = labels[it.target]
            if t not in addrs:
                errs.append("branch target not an instruction boundary at %d: %s -> %d" % (a, it.name, t))
            if fmt in ("22t", "21t"):
                off = t - a
                if off < -32768 or off > 32767:
                    errs.append("16-bit branch offset overflow at %d (%s): %d" % (a, it.name, off))
        # wide register pair bounds
        regs = code.registers_size
        def chk_pair(r, what):
            if not (0 <= r and r + 2 <= regs):
                errs.append("wide pair out of bounds at %d %s (%s reg %d, regs %d)" % (a, it.name, what, r, regs))
        nm = it.name
        if nm in ("move-wide/from16", "move-wide/16"):
            chk_pair(it.args[0], "dest"); chk_pair(it.args[1], "src")
        elif nm in ("move-result-wide", "return-wide", "const-wide/16", "const-wide/32", "const-wide", "sget-wide"):
            chk_pair(it.args[0], "dst")
        elif nm == "sput-wide":
            chk_pair(it.args[0], "val")
        elif nm in ("cmp-long",):
            chk_pair(it.args[1], "src1"); chk_pair(it.args[2], "src2")
        elif nm in ("aget-wide",):
            chk_pair(it.args[0], "dst")
        elif nm in ("aput-wide",):
            chk_pair(it.args[0], "val")
        elif nm in ("iget-wide",):
            chk_pair(it.args[0], "dst")
        elif nm in ("iput-wide",):
            chk_pair(it.args[0], "val")
        elif nm in ("add-long", "sub-long", "mul-long", "div-long", "rem-long", "and-long", "or-long", "xor-long",
                    "add-double", "sub-double", "mul-double", "div-double", "rem-double"):
            chk_pair(it.args[0], "dst"); chk_pair(it.args[1], "a"); chk_pair(it.args[2], "b")
        elif nm in ("shl-long", "shr-long", "ushr-long"):
            chk_pair(it.args[0], "dst"); chk_pair(it.args[1], "a")
        elif nm in ("neg-long", "neg-double", "not-long", "long-to-double", "double-to-long"):
            chk_pair(it.args[0], "dst"); chk_pair(it.args[1], "src")
        elif nm in ("int-to-long", "int-to-double", "float-to-long", "float-to-double"):
            chk_pair(it.args[0], "dst")
        elif nm in ("long-to-int", "double-to-int", "long-to-float", "double-to-float"):
            chk_pair(it.args[1], "src")
        elif nm in ("float-to-int", "int-to-float", "float-to-float"):
            pass
        # move-result must directly follow invoke
        if it.name in ("move-result", "move-result-wide", "move-result-object"):
            prev = None
            for pa, pit in insns:
                if pa == a: break
                prev = pit
            if prev is None or not (prev.name.startswith("invoke-")):
                errs.append("move-result without preceding invoke at %d" % a)
    # fallthrough check (all instructions)
    for a, it in insns:
        nxt = a + it.size()
        if it.name in TERMINATORS: continue
        # conditional branch / if-* falls through
        if nxt >= end and nxt not in addrs:
            errs.append("instruction falls off end at %d: %s" % (a, it.name))
    # try/catch
    handler_addrs = set()
    for tb in code.tries:
        s = labels.get(tb.start); e = labels.get(tb.end)
        if s is None or e is None or s not in addrs or (e != end and e not in addrs) or s >= e:
            errs.append("bad try range %r..%r" % (s, e))
        for (td, hl) in tb.handlers:
            ha = labels.get(hl)
            if ha is None or ha not in addrs:
                errs.append("bad handler addr %r" % (ha,))
            else:
                handler_addrs.add(ha)
                if by_addr[ha].name != "move-exception":
                    errs.append("handler at %d does not start with move-exception (%s)" % (ha, by_addr[ha].name))
    for a, it in insns:
        if it.name == "move-exception" and a not in handler_addrs:
            errs.append("move-exception outside handler at %d" % a)
    return errs

def verify_compiled(writer, comp):
    all_errs = []
    # find Code objects by re-walking DexClass built? Use comp.user_classes methods? Code not attached there.
    return all_errs

def verify_invokes(writer):
    import dexlib
    errs = []
    # map method index -> (desc, is_static?) ; determine static from opcode at call site
    for (cd, mn, md, code) in getattr(writer, "codes", []):
        prev_invoke = None
        for it in code.items:
            if isinstance(it, dexlib.Label):
                continue
            if it.name in ("move-result", "move-result-wide", "move-result-object"):
                if prev_invoke is None:
                    errs.append("%s.%s%s: move-result without invoke" % (cd, mn, md))
                else:
                    ret = prev_invoke
                    if it.name == "move-result-wide" and ret not in ("J", "D"):
                        errs.append("%s.%s: move-result-wide for ret %s" % (cd, mn, ret))
                    if it.name == "move-result-object" and not dexlib.type_is_ref(ret):
                        errs.append("%s.%s: move-result-object for ret %s" % (cd, mn, ret))
                    if it.name == "move-result" and (dexlib.type_is_ref(ret) or ret in ("J", "D", "V")):
                        errs.append("%s.%s: plain move-result for ret %s" % (cd, mn, ret))
                prev_invoke = None
                continue
            if it.name.startswith("invoke-"):
                start, count, ref = it.args
                cls, name, desc = ref[1], ref[2], ref[3]
                params, ret = dexlib.split_method_desc(desc)
                words = sum(2 if p in ("J", "D") else 1 for p in params)
                if not it.name.startswith("invoke-static"):
                    words += 1
                if count != words:
                    errs.append("%s.%s: invoke %s %s.%s%s count=%d expected=%d" % (cd, mn, it.name, cls, name, desc, count, words))
                prev_invoke = ret
            else:
                prev_invoke = None
    return errs
