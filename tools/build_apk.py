#!/usr/bin/env python3
"""Build QingLv Player APK: compile J-Lang -> DEX, generate resources/manifest, package & sign."""
import os, sys, glob, json, hashlib, time
TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
import jlang, jlc, verify_dex, apkbuild

VARIANTS = {
    "auto": {"pkg": "com.qinglv.player", "label": "轻律", "code": 17, "name": "1.0.14",
             "out": "QingLv-1.0.14.apk", "dark_only": False},
    "dark": {"pkg": "com.qinglv.player.dark", "label": "轻律·深色", "code": 17, "name": "1.0.14-dark",
             "out": "QingLv-1.0.14-dark.apk", "dark_only": True},
}
VARIANT_KEY = "auto"
for a in sys.argv[1:]:
    if a in VARIANTS:
        VARIANT_KEY = a
if os.environ.get("QINGLV_VARIANT") in VARIANTS:
    VARIANT_KEY = os.environ.get("QINGLV_VARIANT")
V = VARIANTS[VARIANT_KEY]
APP_NAME = V["label"]
PKG = V["pkg"]
VERSION_CODE = V["code"]
VERSION_NAME = V["name"]
ACTIVITY = "com.qinglv.player.MainActivity"

def write_variant_source():
    src = os.path.join(ROOT, "src", "Variant.j")
    txt = ("package com.qinglv.player;\n\n"
           "/** Build-time variant configuration; rewritten by tools/build_apk.py for each variant. */\n"
           "public class Variant {\n"
           "    public static final String PKG = \"%s\";\n"
           "    public static final String APP_NAME = \"%s\";\n"
           "    public static final boolean DARK_ONLY = %s;\n"
           "}\n") % (PKG, APP_NAME, ("true" if V["dark_only"] else "false"))
    open(src, "w", encoding="utf-8").write(txt)

def collect_assets():
    assets_dir = os.path.join(ROOT, "assets")
    out = []
    for root, dirs, files in os.walk(assets_dir):
        for fn in sorted(files):
            full = os.path.join(root, fn)
            rel = os.path.relpath(full, assets_dir).replace(os.sep, "/")
            if rel.startswith("_"): continue
            data = open(full, "rb").read()
            compress = not rel.endswith(".m4a")
            out.append(("assets/" + rel, data, compress))
    return out

def main():
    t0 = time.time()
    out_path = os.path.join(ROOT, "dist", V["out"])
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    write_variant_source()
    print("Building variant: %s (pkg=%s, label=%s, version=%s (%d), dark_only=%s)" % (
        VARIANT_KEY, PKG, APP_NAME, VERSION_NAME, VERSION_CODE, V["dark_only"]))
    # 1. compile sources
    src_files = sorted(glob.glob(os.path.join(ROOT, "src", "*.j")))
    units = []
    for p in src_files:
        units.append(jlang.parse_source(open(p, encoding="utf-8").read(), os.path.basename(p)))
    dex_bytes, writer, comp = jlc.compile_sources(units, verbose=False)
    # 2. structural verification
    errs_total = 0
    for (cd, mn, md, code) in getattr(writer, "codes", []):
        errs = verify_dex.verify_code(code, cd + "." + mn + md)
        if errs:
            errs_total += len(errs)
            for e in errs[:5]:
                print("DEX VERIFY ERROR", cd, mn, e)
    for e in verify_dex.verify_invokes(writer):
        errs_total += 1
        print("DEX INVOKE ERROR", e)
    if errs_total:
        raise SystemExit("DEX verification failed: %d errors" % errs_total)
    print("DEX compiled & verified: %d bytes, %d classes, %d methods (%d with code), %d strings" % (
        len(dex_bytes), len(writer.classes), len(writer.methods), len(writer.codes), len(writer.strings)))
    # 3. resources
    strings = [("app_name", APP_NAME)]
    mipmaps = [("ic_launcher", "res/mipmap/ic_launcher.xml"),
               ("ic_launcher_round", "res/mipmap/ic_launcher_round.xml"),
               ("ic_launcher_bg", "res/mipmap/ic_launcher_bg.png"),
               ("ic_launcher_fg", "res/mipmap/ic_launcher_fg.png"),
               ("ic_stat_music", "res/mipmap/ic_stat_music.png"),
               ("ic_action_play", "res/mipmap/ic_action_play.png"),
               ("ic_action_pause", "res/mipmap/ic_action_pause.png"),
               ("ic_action_next", "res/mipmap/ic_action_next.png"),
               ("ic_action_prev", "res/mipmap/ic_action_prev.png")]
    arsc = apkbuild.build_arsc(PKG, strings, mipmaps)
    manifest = apkbuild.manifest_xml_full(PKG, VERSION_CODE, VERSION_NAME, 26, 36, APP_NAME, 0x7f020000, 0x7f020001,
                                         "com.qinglv.player.BootActivity", "com.qinglv.player.MainActivity", "",
                                         ["android.permission.INTERNET", "android.permission.READ_MEDIA_AUDIO", ("android.permission.READ_EXTERNAL_STORAGE", 32),
                                          "android.permission.FOREGROUND_SERVICE", "android.permission.FOREGROUND_SERVICE_MEDIA_PLAYBACK",
                                          "android.permission.POST_NOTIFICATIONS", "android.permission.WAKE_LOCK"],
                                         config_changes=0xDB0, service_class="com.qinglv.player.PlaybackService")
    icon_xml = apkbuild.adaptive_icon_xml(0x7f020002, 0x7f020003)
    entries = [
        ("AndroidManifest.xml", manifest, True),
        ("resources.arsc", arsc, False),
        ("classes.dex", dex_bytes, True),
        ("res/mipmap/ic_launcher.xml", icon_xml, True),
        ("res/mipmap/ic_launcher_round.xml", icon_xml, True),
        ("res/mipmap/ic_launcher_bg.png", open(os.path.join(ROOT, "res", "mipmap", "ic_launcher_bg.png"), "rb").read(), True),
        ("res/mipmap/ic_launcher_fg.png", open(os.path.join(ROOT, "res", "mipmap", "ic_launcher_fg.png"), "rb").read(), True),
        ("res/mipmap/ic_stat_music.png", open(os.path.join(ROOT, "assets", "icons", "music_note.png"), "rb").read(), True),
        ("res/mipmap/ic_action_play.png", open(os.path.join(ROOT, "assets", "icons", "play_arrow.png"), "rb").read(), True),
        ("res/mipmap/ic_action_pause.png", open(os.path.join(ROOT, "assets", "icons", "pause.png"), "rb").read(), True),
        ("res/mipmap/ic_action_next.png", open(os.path.join(ROOT, "assets", "icons", "skip_next.png"), "rb").read(), True),
        ("res/mipmap/ic_action_prev.png", open(os.path.join(ROOT, "assets", "icons", "skip_previous.png"), "rb").read(), True),
    ]
    entries.extend(collect_assets())
    key_path = os.path.join(ROOT, "build", "qinglv-release-key.json")
    if os.path.exists(key_path):
        size = apkbuild.pack_and_sign(out_path, entries, key_alias="release", sign=True, alignment=4, keystore_path=key_path)
    else:
        print("NOTE: build/qinglv-release-key.json not found; signing with the built-in debug key (test builds only).")
        size = apkbuild.pack_and_sign(out_path, entries, key_alias="androiddebugkey", sign=True, alignment=4, keystore_path=None)
    print("APK built: %s (%d bytes, %.2f MB) in %.1fs" % (out_path, size, size / 1048576.0, time.time() - t0))
    meta = {"apk": out_path, "size": size, "sha256": hashlib.sha256(open(out_path, "rb").read()).hexdigest(),
            "dex_bytes": len(dex_bytes), "classes": len(writer.classes), "methods": len(writer.methods),
            "strings": len(writer.strings)}
    meta["variant"] = VARIANT_KEY
    meta["package"] = PKG
    meta["version_name"] = VERSION_NAME
    meta["version_code"] = VERSION_CODE
    os.makedirs(os.path.join(ROOT, "build"), exist_ok=True)
    open(os.path.join(ROOT, "build", "build_meta.json"), "w").write(json.dumps(meta, ensure_ascii=False, indent=2))
    open(os.path.join(ROOT, "build", "build_meta_%s.json" % VARIANT_KEY), "w").write(json.dumps(meta, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
