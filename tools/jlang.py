"""Lexer + parser for the Java-like language used to build QingLv Player."""
import re, struct

KEYWORDS = set("""class interface extends implements package import public private protected static final abstract
void boolean byte short char int long float double if else while for do return break continue try catch finally
throw throws new this super null true false instanceof""".split())

class CompileError(Exception):
    def __init__(self, msg, line=None, col=None, src=None):
        loc = ""
        if line is not None:
            loc = "%s:%s:%s: " % (src or "?", line, col if col is not None else "?")
        super().__init__(loc + msg)

class Tok:
    __slots__ = ("kind", "val", "line", "col")
    def __init__(self, kind, val, line, col):
        self.kind = kind; self.val = val; self.line = line; self.col = col
    def __repr__(self):
        return "Tok(%s,%r,%d:%d)" % (self.kind, self.val, self.line, self.col)

OPS3 = ["<<=", ">>=", ">>>"]
OPS3_ALT = [">>>="]
OPS2 = ["==", "!=", "<=", ">=", "&&", "||", "++", "--", "+=", "-=", "*=", "/=", "%=", "&=", "|=", "^=", "<<", ">>", "->"]
OPS1 = "{}()[];,.?:+-*/%&|^!~<>="

def tokenize(src, filename="?"):
    toks = []
    i = 0; n = len(src); line = 1; col = 1
    def err(msg):
        raise CompileError(msg, line, col, filename)
    while i < n:
        c = src[i]
        if c in " \t\r\n":
            if c == "\n": line += 1; col = 1
            else: col += 1
            i += 1; continue
        if c == "/" and i + 1 < n and src[i+1] == "/":
            while i < n and src[i] != "\n": i += 1
            continue
        if c == "/" and i + 1 < n and src[i+1] == "*":
            i += 2
            while i + 1 < n and not (src[i] == "*" and src[i+1] == "/"):
                if src[i] == "\n": line += 1; col = 1
                i += 1
            if i + 1 >= n: err("unterminated comment")
            i += 2; continue
        start_line, start_col = line, col
        if c.isalpha() or c in "_$":
            j = i + 1
            while j < n and (src[j].isalnum() or src[j] in "_$"): j += 1
            word = src[i:j]
            toks.append(Tok("kw" if word in KEYWORDS else "ident", word, line, col))
            col += j - i; i = j; continue
        if c.isdigit() or (c == "." and i + 1 < n and src[i+1].isdigit()):
            j = i
            is_float = False
            if src.startswith(("0x", "0X"), i):
                j = i + 2
                while j < n and (src[j].isdigit() or src[j] in "abcdefABCDEF"): j += 1
                if j < n and src[j] in "lL": j += 1
                num = src[i:j]
                if num[-1] in "lL":
                    toks.append(Tok("long", int(num[:-1], 16), start_line, start_col))
                else:
                    toks.append(Tok("int", int(num, 16), start_line, start_col))
                col += j - i; i = j; continue
            while j < n and src[j].isdigit(): j += 1
            if j < n and src[j] == "." and not (j + 1 < n and src[j+1] == "."):
                is_float = True; j += 1
                while j < n and src[j].isdigit(): j += 1
            if j < n and src[j] in "eE":
                is_float = True; j += 1
                if j < n and src[j] in "+-": j += 1
                while j < n and src[j].isdigit(): j += 1
            if j < n and src[j] in "fFdD":
                is_float = True; j += 1
            elif j < n and src[j] in "lL":
                j += 1
            num = src[i:j]
            col += j - i; i = j
            if is_float:
                txt = num.rstrip("fFdD")
                val = float(txt)
                suf = num[-1].lower()
                if suf == "f":
                    toks.append(Tok("float", val, start_line, start_col))
                elif suf == "d":
                    toks.append(Tok("double", val, start_line, start_col))
                else:
                    toks.append(Tok("double", val, start_line, start_col))
            elif num[-1] in "lL":
                toks.append(Tok("long", int(num[:-1]), start_line, start_col))
            else:
                toks.append(Tok("int", int(num), start_line, start_col))
            continue
        if c == '"':
            j = i + 1; buf = []
            while j < n and src[j] != '"':
                ch = src[j]
                if ch == "\\":
                    j += 1
                    if j >= n: err("bad string escape")
                    e = src[j]
                    mapping = {"n": "\n", "t": "\t", "r": "\r", '"': '"', "'": "'", "\\": "\\", "0": "\0", "b": "\b", "f": "\f"}
                    if e in mapping:
                        buf.append(mapping[e]); j += 1
                    elif e == "u":
                        hexs = src[j+1:j+5]
                        if len(hexs) < 4: err("bad unicode escape")
                        buf.append(chr(int(hexs, 16))); j += 5
                    else:
                        err("unknown escape \\" + e)
                else:
                    if ch == "\n": err("newline in string")
                    buf.append(ch); j += 1
            if j >= n: err("unterminated string")
            j += 1
            toks.append(Tok("str", "".join(buf), start_line, start_col))
            col += j - i; i = j; continue
        if c == "'":
            j = i + 1
            if j < n and src[j] == "\\":
                j += 1
                e = src[j]
                mapping = {"n": "\n", "t": "\t", "r": "\r", "'": "'", '"': '"', "\\": "\\", "0": "\0"}
                if e in mapping:
                    val = mapping[e]; j += 1
                elif e == "u":
                    val = chr(int(src[j+1:j+5], 16)); j += 5
                else:
                    err("unknown char escape")
            else:
                val = src[j]; j += 1
            if j >= n or src[j] != "'": err("bad char literal")
            j += 1
            toks.append(Tok("char", val, start_line, start_col))
            col += j - i; i = j; continue
        matched = None
        for op in [">>>=", ">>>", "<<=", ">>="] + OPS2 + list(OPS1):
            if src.startswith(op, i):
                matched = op; break
        if matched:
            toks.append(Tok("op", matched, line, col))
            i += len(matched); col += len(matched); continue
        err("unexpected character %r" % c)
    toks.append(Tok("eof", None, line, col))
    return toks

# ---------------- AST ----------------
class Node:
    def __init__(self, kind, **kw):
        self.kind = kind
        self.__dict__.update(kw)
        self.line = kw.get("line")
    def __repr__(self):
        return "%s(%s)" % (self.kind, {k: v for k, v in self.__dict__.items() if k not in ("kind", "line")})

class Param:
    def __init__(self, type_str, name):
        self.type = type_str; self.name = name
    def __repr__(self): return "%s %s" % (self.type, self.name)

class FieldDecl:
    def __init__(self, mods, type_str, name, init):
        self.mods = mods; self.type = type_str; self.name = name; self.init = init

class MethodDecl:
    def __init__(self, mods, ret_type, name, params, body, is_ctor=False, line=None):
        self.mods = mods; self.ret_type = ret_type; self.name = name; self.params = params; self.body = body; self.is_ctor = is_ctor; self.line = line

class ClassDecl:
    def __init__(self, name, mods, super_name, interfaces, fields, methods, ctors, line=None):
        self.name = name; self.mods = mods; self.super_name = super_name; self.interfaces = interfaces
        self.fields = fields; self.methods = methods; self.ctors = ctors; self.line = line

PRIMITIVES = ("void", "boolean", "byte", "short", "char", "int", "long", "float", "double")

class Parser:
    def __init__(self, toks, filename="?"):
        self.toks = toks; self.pos = 0; self.filename = filename
    def peek(self, k=0):
        return self.toks[min(self.pos + k, len(self.toks) - 1)]
    def at(self, val, k=0):
        t = self.peek(k)
        return t.kind in ("op", "kw") and t.val == val
    def at_ident(self, k=0):
        return self.peek(k).kind == "ident"
    def next(self):
        t = self.toks[self.pos]; self.pos += 1; return t
    def accept(self, val):
        if self.at(val):
            self.pos += 1; return True
        return False
    def expect(self, val):
        t = self.peek()
        if not (t.kind in ("op", "kw") and t.val == val):
            self.err("expected %r, got %r" % (val, t.val))
        self.pos += 1; return t
    def expect_ident(self):
        t = self.peek()
        if t.kind != "ident":
            self.err("expected identifier, got %r" % (t.val,))
        self.pos += 1; return t.val
    def err(self, msg):
        t = self.peek()
        raise CompileError(msg, t.line, t.col, self.filename)
    def mark(self):
        return self.pos

    def parse_unit(self):
        package = ""
        imports = []
        while self.at("package") or self.at("import"):
            if self.accept("package"):
                package = self.parse_dotted_name()
                self.expect(";")
            elif self.accept("import"):
                name = self.parse_dotted_name()
                if self.accept(".") and self.accept("*"):
                    name += ".*"
                self.expect(";")
                imports.append(name)
        classes = []
        while self.peek().kind != "eof":
            if self.accept(";"): continue
            classes.append(self.parse_class())
        return Node("Unit", package=package, imports=imports, classes=classes, filename=self.filename)

    def parse_dotted_name(self):
        parts = [self.expect_ident()]
        while self.at(".") and self.peek(1).kind == "ident":
            self.pos += 1
            parts.append(self.expect_ident())
        return ".".join(parts)

    def parse_mods(self):
        mods = []
        while self.peek().kind == "kw" and self.peek().val in ("public", "private", "protected", "static", "final", "abstract"):
            mods.append(self.next().val)
        return mods

    def parse_base_type(self, allow_void=False):
        t = self.peek()
        if t.kind == "kw" and t.val in PRIMITIVES:
            if t.val == "void" and not allow_void:
                self.err("void not allowed here")
            self.pos += 1
            return t.val
        elif t.kind == "ident":
            return self.parse_dotted_name()
        else:
            self.err("expected type, got %r" % (t.val,))

    def parse_type(self, allow_void=False):
        base = self.parse_base_type(allow_void)
        dims = 0
        while self.at("["):
            self.pos += 1
            self.expect("]")
            dims += 1
        return base + "[]" * dims

    def parse_class(self):
        line = self.peek().line
        mods = self.parse_mods()
        self.expect("class")
        name = self.expect_ident()
        super_name = None; interfaces = []
        if self.accept("extends"):
            super_name = self.parse_type()
        if self.accept("implements"):
            interfaces.append(self.parse_type())
            while self.accept(","):
                interfaces.append(self.parse_type())
        self.expect("{")
        fields = []; methods = []; ctors = []
        while not self.at("}"):
            if self.accept(";"): continue
            mline = self.peek().line
            mmods = self.parse_mods()
            # constructor: ident == class name followed by '('
            if self.peek().kind == "ident" and self.peek().val == name and self.at("(", 1):
                self.pos += 1
                params = self.parse_params()
                self.skip_throws()
                body = self.parse_block()
                ctors.append(MethodDecl(mmods, None, "<init>", params, body, True, mline))
                continue
            # method or field
            mtype = self.parse_type(allow_void=True)
            mname = self.expect_ident()
            if self.at("("):
                params = self.parse_params()
                self.skip_throws()
                if self.accept(";"):
                    body = None
                else:
                    body = self.parse_block()
                methods.append(MethodDecl(mmods, mtype, mname, params, body, False, mline))
            else:
                while True:
                    ft = mtype
                    while self.at("[") and self.at("]", 1):
                        self.pos += 2; ft += "[]"
                    finit = None
                    if self.accept("="):
                        finit = self.parse_var_init(ft)
                    fields.append(FieldDecl(mmods, ft, mname, finit))
                    if not self.accept(","):
                        break
                    mname = self.expect_ident()
                self.expect(";")
        self.expect("}")
        return ClassDecl(name, mods, super_name, interfaces, fields, methods, ctors, line)

    def parse_array_dims_after_name(self):
        # unused stub
        return 0

    def skip_throws(self):
        if self.accept("throws"):
            self.parse_type()
            while self.accept(","):
                self.parse_type()

    def parse_params(self):
        self.expect("(")
        params = []
        if not self.at(")"):
            while True:
                if self.accept("final"): pass
                pt = self.parse_type()
                pn = self.expect_ident()
                dims = 0
                while self.at("[") and self.at("]", 1):
                    self.pos += 2; dims += 1
                params.append(Param(pt + "[]" * dims, pn))
                if not self.accept(","): break
        self.expect(")")
        return params

    def parse_block(self):
        self.expect("{")
        stmts = []
        while not self.at("}"):
            if self.peek().kind == "eof": self.err("unexpected eof in block")
            stmts.append(self.parse_stmt())
        self.expect("}")
        return Node("Block", stmts=stmts)

    # ---- statements ----
    def parse_stmt(self):
        t = self.peek()
        line = t.line
        if self.at("{"): return self.parse_block()
        if self.accept(";"): return Node("Empty")
        if self.accept("if"):
            self.expect("("); cond = self.parse_expr(); self.expect(")")
            then = self.parse_stmt()
            els = None
            if self.accept("else"): els = self.parse_stmt()
            return Node("If", cond=cond, then=then, els=els, line=line)
        if self.accept("while"):
            self.expect("("); cond = self.parse_expr(); self.expect(")")
            body = self.parse_stmt()
            return Node("While", cond=cond, body=body, line=line)
        if self.accept("for"):
            self.expect("(")
            init = None
            if not self.at(";"):
                if self.looks_like_var_decl():
                    init = self.parse_var_decl(expect_semi=False)
                else:
                    init = Node("ExprStmt", expr=self.parse_expr())
                    while self.accept(","):
                        # multiple init exprs not needed; wrap unsupported
                        pass
            self.expect(";")
            cond = None if self.at(";") else self.parse_expr()
            self.expect(";")
            updates = []
            if not self.at(")"):
                updates.append(self.parse_expr())
                while self.accept(","): updates.append(self.parse_expr())
            self.expect(")")
            body = self.parse_stmt()
            return Node("For", init=init, cond=cond, updates=updates, body=body, line=line)
        if self.accept("return"):
            if self.accept(";"):
                return Node("Return", expr=None, line=line)
            e = self.parse_expr(); self.expect(";")
            return Node("Return", expr=e, line=line)
        if self.accept("break"):
            self.expect(";"); return Node("Break", line=line)
        if self.accept("continue"):
            self.expect(";"); return Node("Continue", line=line)
        if self.accept("throw"):
            e = self.parse_expr(); self.expect(";")
            return Node("Throw", expr=e, line=line)
        if self.accept("try"):
            tb = self.parse_block()
            catches = []
            while self.accept("catch"):
                self.expect("(")
                ct = self.parse_type()
                cn = self.expect_ident()
                self.expect(")")
                cb = self.parse_block()
                catches.append((ct, cn, cb))
            if not catches: self.err("try without catch")
            return Node("Try", block=tb, catches=catches, line=line)
        if (self.at("super") or self.at("this")) and self.at("(", 1):
            kind = self.next().val
            args = self.parse_args()
            self.expect(";")
            return Node("CtorCall", target=kind, args=args, line=line)
        if self.looks_like_var_decl():
            return self.parse_var_decl(expect_semi=True)
        e = self.parse_expr()
        self.expect(";")
        return Node("ExprStmt", expr=e, line=line)

    def looks_like_var_decl(self):
        save = self.pos
        try:
            if self.accept("final"): pass
            t = self.peek()
            if t.kind == "kw" and t.val in PRIMITIVES and t.val != "void":
                self.pos += 1
            elif t.kind == "ident":
                self.parse_dotted_name()
            else:
                return False
            while self.at("[") and self.at("]", 1):
                self.pos += 2
            if self.peek().kind != "ident":
                return False
            self.pos += 1
            # next should be = ; , or [
            if self.at("=") or self.at(";") or self.at(","):
                return True
            if self.at("[") and self.at("]", 1):
                return True
            return False
        except CompileError:
            return False
        finally:
            self.pos = save

    def parse_var_decl(self, expect_semi=True):
        self.accept("final")
        line = self.peek().line
        t = self.peek()
        if t.kind == "kw" and t.val in PRIMITIVES:
            self.pos += 1; base = t.val
        else:
            base = self.parse_dotted_name()
        dims = 0
        while self.at("[") and self.at("]", 1):
            self.pos += 2; dims += 1
        vars_ = []
        while True:
            name = self.expect_ident()
            ndims = dims
            while self.at("[") and self.at("]", 1):
                self.pos += 2; ndims += 1
            type_str = base + "[]" * ndims
            init = None
            if self.accept("="):
                init = self.parse_var_init(type_str)
            vars_.append((type_str, name, init))
            if not self.accept(","): break
        if expect_semi: self.expect(";")
        return Node("VarDecl", vars=vars_, line=line)

    def parse_var_init(self, type_str):
        if self.at("{"):
            # array initializer
            self.expect("{")
            elems = []
            if not self.at("}"):
                while True:
                    elems.append(self.parse_var_init(type_str[:-2] if type_str.endswith("[]") else type_str))
                    if not self.accept(","): break
            self.expect("}")
            return Node("ArrayInit", elems=elems, type=type_str)
        return self.parse_expr()

    # ---- expressions ----
    def parse_args(self):
        self.expect("(")
        args = []
        if not self.at(")"):
            while True:
                args.append(self.parse_expr())
                if not self.accept(","): break
        self.expect(")")
        return args

    def parse_expr(self):
        return self.parse_assign()

    def parse_assign(self):
        left = self.parse_ternary()
        if self.peek().kind == "op" and self.peek().val in ("=", "+=", "-=", "*=", "/=", "%=", "&=", "|=", "^=", "<<=", ">>=", ">>>="):
            op = self.next().val
            right = self.parse_assign()
            return Node("Assign", op=op, lhs=left, rhs=right, line=left.line)
        return left

    def parse_ternary(self):
        cond = self.parse_or()
        if self.accept("?"):
            a = self.parse_expr(); self.expect(":"); b = self.parse_ternary()
            return Node("Ternary", cond=cond, a=a, b=b, line=cond.line)
        return cond

    def parse_or(self):
        left = self.parse_and()
        while self.accept("||"):
            right = self.parse_and()
            left = Node("Binary", op="||", l=left, r=right, line=left.line)
        return left

    def parse_and(self):
        left = self.parse_bitor()
        while self.accept("&&"):
            right = self.parse_bitor()
            left = Node("Binary", op="&&", l=left, r=right, line=left.line)
        return left

    def parse_bitor(self):
        left = self.parse_bitxor()
        while self.peek().kind == "op" and self.peek().val == "|":
            op = self.next().val
            right = self.parse_bitxor()
            left = Node("Binary", op=op, l=left, r=right, line=left.line)
        return left

    def parse_bitxor(self):
        left = self.parse_bitand()
        while self.peek().kind == "op" and self.peek().val == "^":
            op = self.next().val
            right = self.parse_bitand()
            left = Node("Binary", op=op, l=left, r=right, line=left.line)
        return left

    def parse_bitand(self):
        left = self.parse_equality()
        while self.peek().kind == "op" and self.peek().val == "&":
            op = self.next().val
            right = self.parse_equality()
            left = Node("Binary", op=op, l=left, r=right, line=left.line)
        return left

    def parse_equality(self):
        left = self.parse_relational()
        while self.peek().kind == "op" and self.peek().val in ("==", "!="):
            op = self.next().val
            right = self.parse_relational()
            left = Node("Binary", op=op, l=left, r=right, line=left.line)
        return left

    def parse_relational(self):
        left = self.parse_shift()
        while True:
            if self.peek().kind == "op" and self.peek().val in ("<", ">", "<=", ">="):
                op = self.next().val
                right = self.parse_shift()
                left = Node("Binary", op=op, l=left, r=right, line=left.line)
            elif self.accept("instanceof"):
                t = self.parse_type()
                left = Node("InstanceOf", expr=left, type=t, line=left.line)
            else:
                break
        return left

    def parse_shift(self):
        left = self.parse_additive()
        while self.peek().kind == "op" and self.peek().val in ("<<", ">>", ">>>"):
            op = self.next().val
            right = self.parse_additive()
            left = Node("Binary", op=op, l=left, r=right, line=left.line)
        return left

    def parse_additive(self):
        left = self.parse_multiplicative()
        while self.peek().kind == "op" and self.peek().val in ("+", "-"):
            op = self.next().val
            right = self.parse_multiplicative()
            left = Node("Binary", op=op, l=left, r=right, line=left.line)
        return left

    def parse_multiplicative(self):
        left = self.parse_unary()
        while self.peek().kind == "op" and self.peek().val in ("*", "/", "%"):
            op = self.next().val
            right = self.parse_unary()
            left = Node("Binary", op=op, l=left, r=right, line=left.line)
        return left

    def is_cast_ahead(self):
        # at '('
        save = self.pos
        try:
            self.pos += 1
            t = self.peek()
            is_prim = False
            if t.kind == "kw" and t.val in PRIMITIVES and t.val != "void":
                self.pos += 1; is_prim = True
            elif t.kind == "ident" and t.val[:1].isupper():
                # type name; support dotted and [] only if followed by )
                self.parse_dotted_name()
            else:
                return False
            while self.at("[") and self.at("]", 1):
                self.pos += 2
            if not self.at(")"): return False
            self.pos += 1
            nt = self.peek()
            if nt.kind in ("ident", "str", "int", "long", "float", "double", "char"): return True
            if nt.kind == "kw" and nt.val in ("this", "super", "new", "true", "false", "null"): return True
            if nt.kind == "op" and nt.val in ("(", "!", "~"): return True
            return False
        except CompileError:
            return False
        finally:
            self.pos = save

    def parse_unary(self):
        t = self.peek()
        line = t.line
        if t.kind == "op" and t.val in ("!", "~", "+", "-", "++", "--"):
            op = self.next().val
            e = self.parse_unary()
            if op in ("++", "--"):
                return Node("Prefix", op=op, expr=e, line=line)
            return Node("Unary", op=op, expr=e, line=line)
        if self.at("(") and self.is_cast_ahead():
            self.next()
            ct = self.parse_type()
            self.expect(")")
            e = self.parse_unary()
            return Node("Cast", type=ct, expr=e, line=line)
        return self.parse_postfix()

    def parse_postfix(self):
        e = self.parse_primary()
        while True:
            if self.at("."):
                self.pos += 1
                name = self.expect_ident()
                if self.at("("):
                    args = self.parse_args()
                    e = Node("Call", target=e, name=name, args=args, line=e.line)
                else:
                    e = Node("FieldAccess", base=e, name=name, line=e.line)
            elif self.at("["):
                self.pos += 1
                idx = self.parse_expr()
                self.expect("]")
                e = Node("ArrayAccess", base=e, index=idx, line=e.line)
            elif self.peek().kind == "op" and self.peek().val in ("++", "--"):
                op = self.next().val
                e = Node("Postfix", op=op, expr=e, line=e.line)
            elif self.at("(") and e.kind == "Name":
                # bare call
                args = self.parse_args()
                e = Node("Call", target=None, name=e.name, args=args, line=e.line)
            else:
                break
        return e

    def parse_primary(self):
        t = self.peek()
        line = t.line
        if t.kind == "int":
            self.pos += 1; return Node("Literal", value=t.val, lit="int", line=line)
        if t.kind == "long":
            self.pos += 1; return Node("Literal", value=t.val, lit="long", line=line)
        if t.kind == "float":
            self.pos += 1; return Node("Literal", value=t.val, lit="float", line=line)
        if t.kind == "double":
            self.pos += 1; return Node("Literal", value=t.val, lit="double", line=line)
        if t.kind == "str":
            self.pos += 1; return Node("Literal", value=t.val, lit="string", line=line)
        if t.kind == "char":
            self.pos += 1; return Node("Literal", value=ord(t.val), lit="char", line=line)
        if self.at("true"):
            self.pos += 1; return Node("Literal", value=1, lit="boolean", line=line)
        if self.at("false"):
            self.pos += 1; return Node("Literal", value=0, lit="boolean", line=line)
        if self.at("null"):
            self.pos += 1; return Node("Literal", value=None, lit="null", line=line)
        if self.at("this"):
            self.pos += 1; return Node("This", line=line)
        if self.at("super"):
            self.pos += 1; return Node("Super", line=line)
        if self.at("new"):
            self.pos += 1
            ty = self.parse_base_type()
            if self.at("["):
                # new Type[size] or new Type[]{...}
                dims = 0
                self.pos += 1
                if self.accept("]"):
                    # empty dims -> array initializer expected
                    while self.at("[") and self.at("]", 1):
                        self.pos += 2
                    self.expect("{")
                    elems = []
                    if not self.at("}"):
                        while True:
                            elems.append(self.parse_var_init(ty))
                            if not self.accept(","): break
                    self.expect("}")
                    return Node("NewArray", type=ty, size=None, elems=elems, line=line)
                size = self.parse_expr()
                self.expect("]")
                while self.at("[") and self.at("]", 1):
                    self.pos += 2
                return Node("NewArray", type=ty, size=size, elems=None, line=line)
            args = self.parse_args()
            return Node("New", type=ty, args=args, line=line)
        if self.at("("):
            self.pos += 1
            e = self.parse_expr()
            self.expect(")")
            return e
        if t.kind == "ident":
            self.pos += 1
            return Node("Name", name=t.val, line=line)
        self.err("unexpected token %r in expression" % (t.val,))

def parse_source(src, filename="?"):
    return Parser(tokenize(src, filename), filename).parse_unit()

if __name__ == "__main__":
    import sys
    u = parse_source(open(sys.argv[1]).read(), sys.argv[1])
    for c in u.classes:
        print("class", c.name, "fields", [(f.type, f.name) for f in c.fields], "methods", [(m.ret_type, m.name, m.params) for m in c.methods], "ctors", len(c.ctors))
