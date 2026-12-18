"""Signatures for Java standard library classes (absent from Robolectric android-all jar)."""
import android_db

PUB = 0x1; PRIV = 0x2; PROT = 0x4; STAT = 0x8; FIN = 0x10; ABS = 0x400; IFACE = 0x200

_STUBS = {}
def C(name, super=None, ifaces=(), methods=(), fields=(), access=PUB):
    _STUBS[name] = {"super": super, "ifaces": list(ifaces), "methods": list(methods), "fields": list(fields), "access": access | (IFACE if ifaces is not None and _is_iface(name) else 0)}

_IFACES = set()
def IF(name, supers=(), methods=(), fields=()):
    _IFACES.add(name)
    _STUBS[name] = {"super": "java/lang/Object", "ifaces": list(supers), "methods": list(methods), "fields": list(fields), "access": PUB | IFACE | ABS}

def _is_iface(name):
    return name in _IFACES

# helper flags
M = lambda name, desc, flags=PUB: (name, desc, flags)
MS = lambda name, desc, flags=PUB|STAT: (name, desc, flags)
F = lambda name, desc, flags=PUB: (name, desc, flags)
FS = lambda name, desc, flags=PUB|STAT|FIN: (name, desc, flags)

# ---------------- java.lang ----------------
C("java/lang/Object", None, (), [
    M("<init>", "()V"), M("equals", "(Ljava/lang/Object;)Z"), M("hashCode", "()I"),
    M("toString", "()Ljava/lang/String;"), M("getClass", "()Ljava/lang/Class;"),
])
C("java/lang/Class", "java/lang/Object", (), [
    M("getName", "()Ljava/lang/String;"), M("getSimpleName", "()Ljava/lang/String;"),
    M("isInstance", "(Ljava/lang/Object;)Z"), M("cast", "(Ljava/lang/Object;)Ljava/lang/Object;"),
    MS("forName", "(Ljava/lang/String;)Ljava/lang/Class;"),
])
IF("java/lang/CharSequence", (), [
    M("length", "()I", PUB|ABS), M("charAt", "(I)C", PUB|ABS),
    M("subSequence", "(II)Ljava/lang/CharSequence;", PUB|ABS), M("toString", "()Ljava/lang/String;", PUB|ABS),
])
C("java/lang/String", "java/lang/Object", ("java/lang/CharSequence",), [
    M("<init>", "()V"), M("<init>", "(Ljava/lang/String;)V"), M("<init>", "([C)V"), M("<init>", "([B)V"),
    M("<init>", "([BLjava/lang/String;)V"), M("<init>", "([BIILjava/lang/String;)V"), M("<init>", "([BII)V"),
    M("<init>", "([BLjava/nio/charset/Charset;)V"), M("<init>", "(Ljava/lang/StringBuilder;)V"),
    M("length", "()I"), M("isEmpty", "()Z"), M("charAt", "(I)C"),
    M("substring", "(I)Ljava/lang/String;"), M("substring", "(II)Ljava/lang/String;"),
    M("indexOf", "(I)I"), M("indexOf", "(Ljava/lang/String;)I"), M("indexOf", "(II)I"), M("indexOf", "(Ljava/lang/String;I)I"),
    M("lastIndexOf", "(I)I"), M("lastIndexOf", "(Ljava/lang/String;)I"), M("lastIndexOf", "(Ljava/lang/String;I)I"),
    M("startsWith", "(Ljava/lang/String;)Z"), M("startsWith", "(Ljava/lang/String;I)Z"),
    M("endsWith", "(Ljava/lang/String;)Z"), M("contains", "(Ljava/lang/CharSequence;)Z"),
    M("equals", "(Ljava/lang/Object;)Z"), M("equalsIgnoreCase", "(Ljava/lang/String;)Z"),
    M("compareTo", "(Ljava/lang/String;)I"), M("compareToIgnoreCase", "(Ljava/lang/String;)I"),
    M("toLowerCase", "()Ljava/lang/String;"), M("toLowerCase", "(Ljava/util/Locale;)Ljava/lang/String;"),
    M("toUpperCase", "()Ljava/lang/String;"), M("toUpperCase", "(Ljava/util/Locale;)Ljava/lang/String;"),
    M("trim", "()Ljava/lang/String;"), M("strip", "()Ljava/lang/String;"),
    M("replace", "(Ljava/lang/CharSequence;Ljava/lang/CharSequence;)Ljava/lang/String;"),
    M("replace", "(CC)Ljava/lang/String;"), M("replaceAll", "(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;"),
    M("replaceFirst", "(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;"),
    M("split", "(Ljava/lang/String;)[Ljava/lang/String;"), M("split", "(Ljava/lang/String;I)[Ljava/lang/String;"),
    M("getBytes", "()[B"), M("getBytes", "(Ljava/lang/String;)[B"), M("getBytes", "(Ljava/nio/charset/Charset;)[B"),
    MS("valueOf", "(Ljava/lang/Object;)Ljava/lang/String;"), MS("valueOf", "([C)Ljava/lang/String;"),
    MS("valueOf", "(Z)Ljava/lang/String;"), MS("valueOf", "(C)Ljava/lang/String;"), MS("valueOf", "(I)Ljava/lang/String;"),
    MS("valueOf", "(J)Ljava/lang/String;"), MS("valueOf", "(F)Ljava/lang/String;"), MS("valueOf", "(D)Ljava/lang/String;"),
    MS("format", "(Ljava/lang/String;[Ljava/lang/Object;)Ljava/lang/String;"),
    MS("format", "(Ljava/util/Locale;Ljava/lang/String;[Ljava/lang/Object;)Ljava/lang/String;"),
    M("concat", "(Ljava/lang/String;)Ljava/lang/String;"), M("matches", "(Ljava/lang/String;)Z"),
    M("toCharArray", "()[C"), M("intern", "()Ljava/lang/String;"), M("codePointAt", "(I)I"),
    M("subSequence", "(II)Ljava/lang/CharSequence;"), M("toString", "()Ljava/lang/String;"),
    M("hashCode", "()I"),
], [FS("CASE_INSENSITIVE_ORDER", "Ljava/util/Comparator;")])
C("java/lang/StringBuilder", "java/lang/Object", ("java/lang/CharSequence",), [
    M("<init>", "()V"), M("<init>", "(I)V"), M("<init>", "(Ljava/lang/String;)V"), M("<init>", "(Ljava/lang/CharSequence;)V"),
    M("append", "(Ljava/lang/String;)Ljava/lang/StringBuilder;"), M("append", "(Ljava/lang/Object;)Ljava/lang/StringBuilder;"),
    M("append", "(I)Ljava/lang/StringBuilder;"), M("append", "(J)Ljava/lang/StringBuilder;"),
    M("append", "(F)Ljava/lang/StringBuilder;"), M("append", "(D)Ljava/lang/StringBuilder;"),
    M("append", "(C)Ljava/lang/StringBuilder;"), M("append", "(Z)Ljava/lang/StringBuilder;"),
    M("append", "(Ljava/lang/CharSequence;)Ljava/lang/StringBuilder;"),
    M("toString", "()Ljava/lang/String;"), M("length", "()I"), M("setLength", "(I)V"),
    M("delete", "(II)Ljava/lang/StringBuilder;"), M("deleteCharAt", "(I)Ljava/lang/StringBuilder;"),
    M("insert", "(ILjava/lang/String;)Ljava/lang/StringBuilder;"), M("reverse", "()Ljava/lang/StringBuilder;"),
    M("charAt", "(I)C"), M("indexOf", "(Ljava/lang/String;)I"), M("lastIndexOf", "(Ljava/lang/String;)I"),
])
C("java/lang/Integer", "java/lang/Object", (), [
    M("<init>", "(I)V"), M("<init>", "(Ljava/lang/String;)V"), M("intValue", "()I"),
    MS("parseInt", "(Ljava/lang/String;)I"), MS("parseInt", "(Ljava/lang/String;I)I"),
    MS("valueOf", "(I)Ljava/lang/Integer;"), MS("valueOf", "(Ljava/lang/String;)Ljava/lang/Integer;"),
    MS("valueOf", "(Ljava/lang/String;I)Ljava/lang/Integer;"),
    MS("toString", "(I)Ljava/lang/String;"), MS("toHexString", "(I)Ljava/lang/String;"),
    MS("compare", "(II)I"), MS("bitCount", "(I)I"), MS("max", "(II)I"), MS("min", "(II)I"),
    MS("hashCode", "(I)I"),
    M("toString", "()Ljava/lang/String;"), M("equals", "(Ljava/lang/Object;)Z"), M("hashCode", "()I"),
], [FS("MAX_VALUE", "I"), FS("MIN_VALUE", "I")])
C("java/lang/Long", "java/lang/Object", (), [
    M("<init>", "(J)V"), M("<init>", "(Ljava/lang/String;)V"), M("longValue", "()J"),
    MS("parseLong", "(Ljava/lang/String;)J"), MS("valueOf", "(J)Ljava/lang/Long;"), MS("valueOf", "(Ljava/lang/String;)Ljava/lang/Long;"),
    MS("toString", "(J)Ljava/lang/String;"), MS("compare", "(JJ)I"),
    M("toString", "()Ljava/lang/String;"), M("equals", "(Ljava/lang/Object;)Z"), M("hashCode", "()I"),
], [FS("MAX_VALUE", "J"), FS("MIN_VALUE", "J")])
C("java/lang/Float", "java/lang/Object", (), [
    M("<init>", "(F)V"), M("<init>", "(Ljava/lang/String;)V"), M("floatValue", "()F"),
    MS("parseFloat", "(Ljava/lang/String;)F"), MS("valueOf", "(F)Ljava/lang/Float;"), MS("valueOf", "(Ljava/lang/String;)Ljava/lang/Float;"),
    MS("isNaN", "(F)Z"), MS("isInfinite", "(F)Z"), MS("toString", "(F)Ljava/lang/String;"), MS("compare", "(FF)I"),
    M("toString", "()Ljava/lang/String;"), M("equals", "(Ljava/lang/Object;)Z"),
], [FS("MAX_VALUE", "F"), FS("MIN_VALUE", "F"), FS("NaN", "F")])
C("java/lang/Double", "java/lang/Object", (), [
    M("<init>", "(D)V"), M("<init>", "(Ljava/lang/String;)V"), M("doubleValue", "()D"),
    MS("parseDouble", "(Ljava/lang/String;)D"), MS("valueOf", "(D)Ljava/lang/Double;"), MS("valueOf", "(Ljava/lang/String;)Ljava/lang/Double;"),
    MS("isNaN", "(D)Z"), MS("isInfinite", "(D)Z"), MS("toString", "(D)Ljava/lang/String;"), MS("compare", "(DD)I"),
    M("toString", "()Ljava/lang/String;"), M("equals", "(Ljava/lang/Object;)Z"),
], [FS("MAX_VALUE", "D"), FS("MIN_VALUE", "D"), FS("NaN", "D")])
C("java/lang/Boolean", "java/lang/Object", (), [
    M("<init>", "(Z)V"), M("<init>", "(Ljava/lang/String;)V"), M("booleanValue", "()Z"),
    MS("valueOf", "(Z)Ljava/lang/Boolean;"), MS("valueOf", "(Ljava/lang/String;)Ljava/lang/Boolean;"),
    MS("parseBoolean", "(Ljava/lang/String;)Z"), MS("toString", "(Z)Ljava/lang/String;"),
    M("toString", "()Ljava/lang/String;"), M("equals", "(Ljava/lang/Object;)Z"),
], [FS("TRUE", "Ljava/lang/Boolean;"), FS("FALSE", "Ljava/lang/Boolean;")])
C("java/lang/Character", "java/lang/Object", (), [
    M("<init>", "(C)V"), M("charValue", "()C"),
    MS("isDigit", "(C)Z"), MS("isLetter", "(C)Z"), MS("isLetterOrDigit", "(C)Z"), MS("isWhitespace", "(C)Z"),
    MS("isUpperCase", "(C)Z"), MS("isLowerCase", "(C)Z"), MS("isSpaceChar", "(C)Z"),
    MS("toLowerCase", "(C)C"), MS("toUpperCase", "(C)C"), MS("digit", "(CI)I"), MS("getNumericValue", "(C)I"),
    MS("valueOf", "(C)Ljava/lang/Character;"), MS("toString", "(C)Ljava/lang/String;"),
    M("toString", "()Ljava/lang/String;"), M("equals", "(Ljava/lang/Object;)Z"),
], [FS("MAX_VALUE", "C"), FS("MIN_VALUE", "C")])
C("java/lang/Math", "java/lang/Object", (), [
    MS("max", "(II)I"), MS("min", "(II)I"), MS("abs", "(I)I"), MS("abs", "(J)J"), MS("abs", "(F)F"), MS("abs", "(D)D"),
    MS("max", "(JJ)J"), MS("min", "(JJ)J"), MS("max", "(FF)F"), MS("min", "(FF)F"), MS("max", "(DD)D"), MS("min", "(DD)D"),
    MS("round", "(F)I"), MS("round", "(D)J"), MS("floor", "(D)D"), MS("ceil", "(D)D"), MS("sqrt", "(D)D"),
    MS("pow", "(DD)D"), MS("sin", "(D)D"), MS("cos", "(D)D"), MS("atan2", "(DD)D"), MS("toRadians", "(D)D"),
    MS("random", "()D"), MS("log", "(D)D"), MS("exp", "(D)D"),
], [FS("PI", "D"), FS("E", "D")])
C("java/lang/System", "java/lang/Object", (), [
    MS("currentTimeMillis", "()J"), MS("nanoTime", "()J"), MS("arraycopy", "(Ljava/lang/Object;ILjava/lang/Object;II)V"),
    MS("getProperty", "(Ljava/lang/String;)Ljava/lang/String;"), MS("lineSeparator", "()Ljava/lang/String;"),
    MS("exit", "(I)V"), MS("gc", "()V"),
])
C("java/lang/Thread", "java/lang/Object", ("java/lang/Runnable",), [
    M("<init>", "()V"), M("<init>", "(Ljava/lang/Runnable;)V"), M("<init>", "(Ljava/lang/Runnable;Ljava/lang/String;)V"),
    M("start", "()V"), M("run", "()V"), MS("sleep", "(J)V"), MS("yield", "()V"),
    MS("currentThread", "()Ljava/lang/Thread;"), M("getName", "()Ljava/lang/String;"),
    M("setName", "(Ljava/lang/String;)V"), M("interrupt", "()V"), M("isInterrupted", "()Z"),
    M("join", "()V"), M("join", "(J)V"), M("setDaemon", "(Z)V"), M("getId", "()J"),
    MS("setDefaultUncaughtExceptionHandler", "(Ljava/lang/Thread$UncaughtExceptionHandler;)V"),
    MS("getDefaultUncaughtExceptionHandler", "()Ljava/lang/Thread$UncaughtExceptionHandler;"),
])
IF("java/lang/Thread$UncaughtExceptionHandler", (), [M("uncaughtException", "(Ljava/lang/Thread;Ljava/lang/Throwable;)V", PUB|ABS)])
IF("java/lang/Runnable", (), [M("run", "()V", PUB|ABS)])
IF("java/lang/Comparable", (), [M("compareTo", "(Ljava/lang/Object;)I", PUB|ABS)])
IF("java/lang/Iterable", (), [M("iterator", "()Ljava/util/Iterator;", PUB|ABS)])
C("java/lang/Throwable", "java/lang/Object", (), [
    M("<init>", "()V"), M("<init>", "(Ljava/lang/String;)V"), M("<init>", "(Ljava/lang/Throwable;)V"),
    M("getMessage", "()Ljava/lang/String;"), M("toString", "()Ljava/lang/String;"),
    M("printStackTrace", "()V"), M("getStackTrace", "()[Ljava/lang/StackTraceElement;"),
    M("getCause", "()Ljava/lang/Throwable;"),
])
C("java/lang/Exception", "java/lang/Throwable", (), [M("<init>", "()V"), M("<init>", "(Ljava/lang/String;)V"), M("<init>", "(Ljava/lang/Throwable;)V")])
C("java/lang/RuntimeException", "java/lang/Exception", (), [M("<init>", "()V"), M("<init>", "(Ljava/lang/String;)V"), M("<init>", "(Ljava/lang/Throwable;)V")])
C("java/lang/IllegalArgumentException", "java/lang/RuntimeException", (), [M("<init>", "()V"), M("<init>", "(Ljava/lang/String;)V")])
C("java/lang/IllegalStateException", "java/lang/RuntimeException", (), [M("<init>", "()V"), M("<init>", "(Ljava/lang/String;)V")])
C("java/lang/NullPointerException", "java/lang/RuntimeException", (), [M("<init>", "()V"), M("<init>", "(Ljava/lang/String;)V")])
C("java/lang/IndexOutOfBoundsException", "java/lang/RuntimeException", (), [M("<init>", "()V"), M("<init>", "(Ljava/lang/String;)V")])
C("java/lang/UnsupportedOperationException", "java/lang/RuntimeException", (), [M("<init>", "()V"), M("<init>", "(Ljava/lang/String;)V")])
C("java/lang/NumberFormatException", "java/lang/IllegalArgumentException", (), [M("<init>", "()V"), M("<init>", "(Ljava/lang/String;)V")])
C("java/lang/Error", "java/lang/Throwable", (), [M("<init>", "()V"), M("<init>", "(Ljava/lang/String;)V")])
C("java/lang/StackTraceElement", "java/lang/Object", (), [M("toString", "()Ljava/lang/String;")])
C("java/lang/Appendable", "java/lang/Object", (), [])
C("java/lang/Cloneable", "java/lang/Object", (), [])
C("java/io/Serializable", "java/lang/Object", (), [])
C("java/lang/reflect/Method", "java/lang/Object", (), [M("invoke", "(Ljava/lang/Object;[Ljava/lang/Object;)Ljava/lang/Object;"), M("setAccessible", "(Z)V"), M("getName", "()Ljava/lang/String;")])
C("java/lang/reflect/Field", "java/lang/Object", (), [M("get", "(Ljava/lang/Object;)Ljava/lang/Object;"), M("getInt", "(Ljava/lang/Object;)I"), M("getName", "()Ljava/lang/String;"), M("setAccessible", "(Z)V")])

# ---------------- java.util ----------------
IF("java/util/Iterator", (), [M("hasNext", "()Z", PUB|ABS), M("next", "()Ljava/lang/Object;", PUB|ABS), M("remove", "()V", PUB|ABS)])
IF("java/util/Comparator", (), [M("compare", "(Ljava/lang/Object;Ljava/lang/Object;)I", PUB|ABS)])
IF("java/util/Collection", ("java/lang/Iterable",), [
    M("size", "()I", PUB|ABS), M("isEmpty", "()Z", PUB|ABS), M("contains", "(Ljava/lang/Object;)Z", PUB|ABS),
    M("add", "(Ljava/lang/Object;)Z", PUB|ABS), M("remove", "(Ljava/lang/Object;)Z", PUB|ABS),
    M("addAll", "(Ljava/util/Collection;)Z", PUB|ABS), M("clear", "()V", PUB|ABS),
    M("toArray", "()[Ljava/lang/Object;", PUB|ABS), M("iterator", "()Ljava/util/Iterator;", PUB|ABS),
])
IF("java/util/List", ("java/util/Collection",), [
    M("get", "(I)Ljava/lang/Object;", PUB|ABS), M("set", "(ILjava/lang/Object;)Ljava/lang/Object;", PUB|ABS),
    M("add", "(ILjava/lang/Object;)V", PUB|ABS), M("remove", "(I)Ljava/lang/Object;", PUB|ABS),
    M("indexOf", "(Ljava/lang/Object;)I", PUB|ABS), M("lastIndexOf", "(Ljava/lang/Object;)I", PUB|ABS),
    M("subList", "(II)Ljava/util/List;", PUB|ABS), M("sort", "(Ljava/util/Comparator;)V", PUB|ABS),
    M("size", "()I", PUB|ABS), M("isEmpty", "()Z", PUB|ABS), M("add", "(Ljava/lang/Object;)Z", PUB|ABS),
    M("addAll", "(Ljava/util/Collection;)Z", PUB|ABS), M("clear", "()V", PUB|ABS), M("contains", "(Ljava/lang/Object;)Z", PUB|ABS),
])
IF("java/util/Map", (), [
    M("put", "(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;", PUB|ABS),
    M("get", "(Ljava/lang/Object;)Ljava/lang/Object;", PUB|ABS),
    M("containsKey", "(Ljava/lang/Object;)Z", PUB|ABS), M("remove", "(Ljava/lang/Object;)Ljava/lang/Object;", PUB|ABS),
    M("keySet", "()Ljava/util/Set;", PUB|ABS), M("values", "()Ljava/util/Collection;", PUB|ABS),
    M("entrySet", "()Ljava/util/Set;", PUB|ABS), M("size", "()I", PUB|ABS), M("isEmpty", "()Z", PUB|ABS), M("clear", "()V", PUB|ABS),
])
IF("java/util/Map$Entry", (), [
    M("getKey", "()Ljava/lang/Object;", PUB|ABS), M("getValue", "()Ljava/lang/Object;", PUB|ABS), M("setValue", "(Ljava/lang/Object;)Ljava/lang/Object;", PUB|ABS),
])
IF("java/util/Set", ("java/util/Collection",), [
    M("size", "()I", PUB|ABS), M("isEmpty", "()Z", PUB|ABS), M("contains", "(Ljava/lang/Object;)Z", PUB|ABS),
    M("add", "(Ljava/lang/Object;)Z", PUB|ABS), M("remove", "(Ljava/lang/Object;)Z", PUB|ABS), M("iterator", "()Ljava/util/Iterator;", PUB|ABS), M("clear", "()V", PUB|ABS),
])
C("java/util/ArrayList", "java/lang/Object", ("java/util/List",), [
    M("<init>", "()V"), M("<init>", "(I)V"), M("<init>", "(Ljava/util/Collection;)V"),
    M("size", "()I"), M("isEmpty", "()Z"), M("add", "(Ljava/lang/Object;)Z"), M("add", "(ILjava/lang/Object;)V"),
    M("get", "(I)Ljava/lang/Object;"), M("set", "(ILjava/lang/Object;)Ljava/lang/Object;"),
    M("remove", "(I)Ljava/lang/Object;"), M("remove", "(Ljava/lang/Object;)Z"), M("clear", "()V"),
    M("contains", "(Ljava/lang/Object;)Z"), M("indexOf", "(Ljava/lang/Object;)I"),
    M("addAll", "(Ljava/util/Collection;)Z"), M("iterator", "()Ljava/util/Iterator;"),
    M("toArray", "()[Ljava/lang/Object;"), M("sort", "(Ljava/util/Comparator;)V"), M("subList", "(II)Ljava/util/List;"),
    M("toString", "()Ljava/lang/String;"),
])
C("java/util/HashMap", "java/lang/Object", ("java/util/Map",), [
    M("<init>", "()V"), M("<init>", "(I)V"), M("<init>", "(Ljava/util/Map;)V"),
    M("put", "(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;"), M("get", "(Ljava/lang/Object;)Ljava/lang/Object;"),
    M("containsKey", "(Ljava/lang/Object;)Z"), M("remove", "(Ljava/lang/Object;)Ljava/lang/Object;"),
    M("keySet", "()Ljava/util/Set;"), M("values", "()Ljava/util/Collection;"), M("entrySet", "()Ljava/util/Set;"),
    M("size", "()I"), M("isEmpty", "()Z"), M("clear", "()V"),
])
C("java/util/LinkedHashMap", "java/util/HashMap", ("java/util/Map",), [M("<init>", "()V"), M("<init>", "(I)V")])
C("java/util/Hashtable", "java/lang/Object", ("java/util/Map",), [
    M("<init>", "()V"), M("<init>", "(I)V"),
    M("put", "(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;"), M("get", "(Ljava/lang/Object;)Ljava/lang/Object;"),
    M("containsKey", "(Ljava/lang/Object;)Z"), M("contains", "(Ljava/lang/Object;)Z"),
    M("remove", "(Ljava/lang/Object;)Ljava/lang/Object;"), M("size", "()I"), M("isEmpty", "()Z"), M("clear", "()V"),
])
C("java/util/Vector", "java/lang/Object", ("java/util/List",), [
    M("<init>", "()V"), M("<init>", "(I)V"),
    M("add", "(Ljava/lang/Object;)Z"), M("add", "(ILjava/lang/Object;)V"), M("get", "(I)Ljava/lang/Object;"),
    M("remove", "(I)Ljava/lang/Object;"), M("remove", "(Ljava/lang/Object;)Z"), M("contains", "(Ljava/lang/Object;)Z"),
    M("size", "()I"), M("isEmpty", "()Z"), M("clear", "()V"),
])
C("java/util/concurrent/LinkedBlockingQueue", "java/lang/Object", (), [
    M("<init>", "()V"), M("<init>", "(I)V"),
    M("offer", "(Ljava/lang/Object;)Z"), M("put", "(Ljava/lang/Object;)V"),
    M("take", "()Ljava/lang/Object;"), M("poll", "()Ljava/lang/Object;"), M("isEmpty", "()Z"), M("size", "()I"),
])
C("java/util/Collections", "java/lang/Object", (), [
    MS("sort", "(Ljava/util/List;)V"), MS("sort", "(Ljava/util/List;Ljava/util/Comparator;)V"),
    MS("reverse", "(Ljava/util/List;)V"), MS("emptyList", "()Ljava/util/List;"),
    MS("singletonList", "(Ljava/lang/Object;)Ljava/util/List;"), MS("unmodifiableList", "(Ljava/util/List;)Ljava/util/List;"),
    MS("addAll", "(Ljava/util/Collection;[Ljava/lang/Object;)Z"), MS("shuffle", "(Ljava/util/List;)V"),
    MS("max", "(Ljava/util/Collection;)Ljava/lang/Object;"), MS("min", "(Ljava/util/Collection;)Ljava/lang/Object;"),
    MS("frequency", "(Ljava/util/Collection;Ljava/lang/Object;)I"),
])
C("java/util/Arrays", "java/lang/Object", (), [
    MS("sort", "([I)V"), MS("sort", "([Ljava/lang/Object;)V"), MS("sort", "([Ljava/lang/Object;Ljava/util/Comparator;)V"),
    MS("toString", "([I)Ljava/lang/String;"), MS("toString", "([Ljava/lang/Object;)Ljava/lang/String;"),
    MS("asList", "([Ljava/lang/Object;)Ljava/util/List;"), MS("copyOf", "([II)[I"),
    MS("copyOf", "([Ljava/lang/Object;I)[Ljava/lang/Object;"), MS("fill", "([II)V"),
    MS("fill", "([Ljava/lang/Object;Ljava/lang/Object;)V"), MS("equals", "([I[I)Z"),
])
C("java/util/Locale", "java/lang/Object", (), [
    M("<init>", "(Ljava/lang/String;)V"), M("<init>", "(Ljava/lang/String;Ljava/lang/String;)V"),
    MS("getDefault", "()Ljava/util/Locale;"), M("getLanguage", "()Ljava/lang/String;"), M("getCountry", "()Ljava/lang/String;"),
    M("toString", "()Ljava/lang/String;"),
], [FS("CHINA", "Ljava/util/Locale;"), FS("US", "Ljava/util/Locale;"), FS("ENGLISH", "Ljava/util/Locale;"),
    FS("CHINESE", "Ljava/util/Locale;"), FS("ROOT", "Ljava/util/Locale;"), FS("SIMPLIFIED_CHINESE", "Ljava/util/Locale;")])
C("java/util/Date", "java/lang/Object", (), [
    M("<init>", "()V"), M("<init>", "(J)V"), M("getTime", "()J"), M("setTime", "(J)V"), M("before", "(Ljava/util/Date;)Z"), M("after", "(Ljava/util/Date;)Z"),
])
C("java/util/TimeZone", "java/lang/Object", (), [
    MS("getTimeZone", "(Ljava/lang/String;)Ljava/util/TimeZone;"), MS("getDefault", "()Ljava/util/TimeZone;"),
    M("getID", "()Ljava/lang/String;"), M("getOffset", "(IIIIII)I"),
], [FS("GMT", "Ljava/util/TimeZone;")])
C("java/util/Random", "java/lang/Object", (), [M("<init>", "()V"), M("<init>", "(J)V"), M("nextInt", "()I"), M("nextInt", "(I)I"), M("nextFloat", "()F"), M("nextDouble", "()D"), M("nextBoolean", "()Z")])

# ---------------- java.io / net / text / regex ----------------
C("java/io/File", "java/lang/Object", (), [
    M("<init>", "(Ljava/lang/String;)V"), M("<init>", "(Ljava/io/File;Ljava/lang/String;)V"), M("<init>", "(Ljava/lang/String;Ljava/lang/String;)V"),
    M("exists", "()Z"), M("length", "()J"), M("getName", "()Ljava/lang/String;"), M("getAbsolutePath", "()Ljava/lang/String;"),
    M("getPath", "()Ljava/lang/String;"), M("delete", "()Z"), M("mkdirs", "()Z"), M("mkdir", "()Z"),
    M("listFiles", "()[Ljava/io/File;"), M("list", "()[Ljava/lang/String;"), M("isDirectory", "()Z"), M("isFile", "()Z"),
    M("getParent", "()Ljava/lang/String;"), M("getParentFile", "()Ljava/io/File;"), M("toString", "()Ljava/lang/String;"),
    M("lastModified", "()J"), M("canRead", "()Z"), M("renameTo", "(Ljava/io/File;)Z"), M("createNewFile", "()Z"),
])
C("java/io/InputStream", "java/lang/Object", (), [
    M("read", "()I"), M("read", "([B)I"), M("read", "([BII)I"), M("close", "()V"), M("available", "()I"), M("skip", "(J)J"),
])
C("java/io/OutputStream", "java/lang/Object", (), [
    M("write", "(I)V"), M("write", "([B)V"), M("write", "([BII)V"), M("flush", "()V"), M("close", "()V"),
])
C("java/io/FileInputStream", "java/io/InputStream", (), [M("<init>", "(Ljava/io/File;)V"), M("<init>", "(Ljava/lang/String;)V")])
C("java/io/FileOutputStream", "java/io/OutputStream", (), [M("<init>", "(Ljava/io/File;)V"), M("<init>", "(Ljava/lang/String;)V"), M("<init>", "(Ljava/io/File;Z)V")])
C("java/io/ByteArrayOutputStream", "java/io/OutputStream", (), [
    M("<init>", "()V"), M("toByteArray", "()[B"), M("toString", "(Ljava/lang/String;)Ljava/lang/String;"), M("size", "()I"), M("reset", "()V"),
])
C("java/io/ByteArrayInputStream", "java/io/InputStream", (), [M("<init>", "([B)V"), M("<init>", "([BII)V")])
C("java/io/Reader", "java/lang/Object", (), [M("read", "()I"), M("read", "([C)I"), M("close", "()V")])
C("java/io/InputStreamReader", "java/io/Reader", (), [M("<init>", "(Ljava/io/InputStream;)V"), M("<init>", "(Ljava/io/InputStream;Ljava/lang/String;)V"), M("<init>", "(Ljava/io/InputStream;Ljava/nio/charset/Charset;)V")])
C("java/io/BufferedReader", "java/io/Reader", (), [M("<init>", "(Ljava/io/Reader;)V"), M("<init>", "(Ljava/io/Reader;I)V"), M("readLine", "()Ljava/lang/String;"), M("close", "()V")])
C("java/io/Writer", "java/lang/Object", (), [M("write", "(Ljava/lang/String;)V"), M("append", "(Ljava/lang/CharSequence;)Ljava/io/Writer;"), M("flush", "()V"), M("close", "()V")])
C("java/io/StringWriter", "java/io/Writer", (), [M("<init>", "()V"), M("toString", "()Ljava/lang/String;")])
C("java/net/URL", "java/lang/Object", (), [M("<init>", "(Ljava/lang/String;)V"), M("openConnection", "()Ljava/net/URLConnection;"), M("openStream", "()Ljava/io/InputStream;"), M("toString", "()Ljava/lang/String;")])
C("java/net/URLConnection", "java/lang/Object", (), [
    M("setConnectTimeout", "(I)V"), M("setReadTimeout", "(I)V"), M("setRequestProperty", "(Ljava/lang/String;Ljava/lang/String;)V"),
    M("setDoOutput", "(Z)V"), M("setDoInput", "(Z)V"), M("getInputStream", "()Ljava/io/InputStream;"),
    M("getOutputStream", "()Ljava/io/OutputStream;"), M("connect", "()V"), M("disconnect", "()V"),
    M("getContentLength", "()I"), M("getContentLengthLong", "()J"), M("getHeaderField", "(Ljava/lang/String;)Ljava/lang/String;"),
])
C("java/net/HttpURLConnection", "java/net/URLConnection", (), [
    M("setRequestMethod", "(Ljava/lang/String;)V"), M("setInstanceFollowRedirects", "(Z)V"),
    M("getResponseCode", "()I"), M("getErrorStream", "()Ljava/io/InputStream;"), M("getResponseMessage", "()Ljava/lang/String;"),
    M("getInputStream", "()Ljava/io/InputStream;"), M("getOutputStream", "()Ljava/io/OutputStream;"), M("disconnect", "()V"),
], [FS("HTTP_OK", "I"), FS("HTTP_NOT_FOUND", "I")])
C("java/net/URLEncoder", "java/lang/Object", (), [MS("encode", "(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;"), MS("encode", "(Ljava/lang/String;Ljava/nio/charset/Charset;)Ljava/lang/String;")])
C("java/net/URLDecoder", "java/lang/Object", (), [MS("decode", "(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;"), MS("decode", "(Ljava/lang/String;Ljava/nio/charset/Charset;)Ljava/lang/String;")])
C("java/text/SimpleDateFormat", "java/lang/Object", (), [
    M("<init>", "(Ljava/lang/String;)V"), M("<init>", "(Ljava/lang/String;Ljava/util/Locale;)V"),
    M("format", "(Ljava/util/Date;)Ljava/lang/String;"), M("parse", "(Ljava/lang/String;)Ljava/util/Date;"), M("setTimeZone", "(Ljava/util/TimeZone;)V"),
])
C("java/util/regex/Pattern", "java/lang/Object", (), [
    MS("compile", "(Ljava/lang/String;)Ljava/util/regex/Pattern;"), MS("compile", "(Ljava/lang/String;I)Ljava/util/regex/Pattern;"),
    M("matcher", "(Ljava/lang/CharSequence;)Ljava/util/regex/Matcher;"), M("split", "(Ljava/lang/CharSequence;)[Ljava/lang/String;"),
    MS("quote", "(Ljava/lang/String;)Ljava/lang/String;"),
])
C("java/util/regex/Matcher", "java/lang/Object", (), [
    M("find", "()Z"), M("find", "(I)Z"), M("matches", "()Z"), M("group", "()Ljava/lang/String;"), M("group", "(I)Ljava/lang/String;"),
    M("groupCount", "()I"), M("start", "()I"), M("end", "()I"), M("replaceAll", "(Ljava/lang/String;)Ljava/lang/String;"), M("reset", "()Ljava/util/regex/Matcher;"),
])
C("java/nio/charset/Charset", "java/lang/Object", (), [MS("forName", "(Ljava/lang/String;)Ljava/nio/charset/Charset;"), M("name", "()Ljava/lang/String;"), M("toString", "()Ljava/lang/String;")])
C("java/nio/charset/StandardCharsets", "java/lang/Object", (), [], [FS("UTF_8", "Ljava/nio/charset/Charset;"), FS("ISO_8859_1", "Ljava/nio/charset/Charset;"), FS("US_ASCII", "Ljava/nio/charset/Charset;")])

# ---------------- build ClassInfo objects ----------------
class _ClassInfo(android_db.ClassInfo):
    pass

def make_class_info(internal):
    d = _STUBS[internal]
    ci = android_db.ClassInfo()
    ci.internal = internal
    ci.name = internal.replace("/", ".")
    ci.super_name = d["super"]
    ci.interfaces = d["ifaces"]
    ci.access = d["access"]
    ci.is_interface = bool(d["access"] & IFACE)
    ci.source_file = internal.rsplit("/", 1)[-1] + ".java"
    ci.fields = {n: (desc, acc) for (n, desc, acc) in d["fields"]}
    ci.methods = {}
    for (n, desc, acc) in d["methods"]:
        ci.methods.setdefault(n, []).append((desc, acc))
    return ci
