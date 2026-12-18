"""APK assembly: resources.arsc, manifest AXML, adaptive icon XML, packaging and signing (pure Python)."""
import os, sys, struct, zlib, zipfile, io, hashlib
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pureapk.manifest import AxmlEncoder
from pureapk.resources import _build_string_pool

RES_STRING_POOL_TYPE = 0x0001
RES_TABLE_TYPE = 0x0002
RES_TABLE_PACKAGE_TYPE = 0x0200
RES_TABLE_TYPE_SPEC_TYPE = 0x0202
RES_TABLE_TYPE_TYPE = 0x0201
TYPE_STRING = 0x03
TYPE_REFERENCE = 0x01

def build_arsc(package_name, strings, mipmaps, drawables=None):
    """strings: list of (name, value); mipmaps: list of (name, apk_path); drawables: list of (name, apk_path). Returns arsc bytes."""
    # Global value string pool
    gstrings = []
    def gidx(s):
        if s not in gstrings: gstrings.append(s)
        return gstrings.index(s)
    types = [("string", [(n, TYPE_STRING, gidx(v)) for (n, v) in strings]),
             ("mipmap", [(n, TYPE_STRING, gidx(p)) for (n, p) in mipmaps])]
    if drawables:
        types.append(("drawable", [(n, TYPE_STRING, gidx(p)) for (n, p) in drawables]))
    global_pool = _build_string_pool(gstrings, utf8=True)
    type_names = [t[0] for t in types]
    type_pool = _build_string_pool(type_names, utf8=True)
    key_names = []
    for (_, entries) in types:
        for (n, _, _) in entries:
            if n not in key_names: key_names.append(n)
    key_pool = _build_string_pool(key_names, utf8=True)
    pkg_header_size = 288
    type_strings_off = pkg_header_size
    key_strings_off = type_strings_off + len(type_pool)
    body = bytearray()
    body.extend(type_pool)
    body.extend(key_pool)
    # Need offsets absolute within package chunk => chunk offsets for sub-chunks are relative to package start
    # But body will include typePool+keyPool; subchunks in body start after those
    for ti, (tname, entries) in enumerate(types):
        type_id = ti + 1
        entry_count = len(entries)
        ts_size = 16 + entry_count * 4
        type_spec = struct.pack("<HHIBBHI", RES_TABLE_TYPE_SPEC_TYPE, 16, ts_size, type_id, 0, 0, entry_count)
        type_spec += struct.pack("<%dI" % entry_count, *([0] * entry_count))
        body.extend(type_spec)
        # type chunk
        config = struct.pack("<I", 64) + b"\x00" * 60
        entries_start = 84 + entry_count * 4
        blob = bytearray()
        offs = []
        for (en, dt, dv) in entries:
            offs.append(len(blob))
            kidx = key_names.index(en)
            blob.extend(struct.pack("<HHI", 8, 0, kidx))
            blob.extend(struct.pack("<HBBI", 8, 0, dt, dv))
        tsize = entries_start + len(blob)
        thdr = struct.pack("<HHIBBHII", RES_TABLE_TYPE_TYPE, 84, tsize, type_id, 0, 0, entry_count, entries_start)
        type_chunk = thdr + config + struct.pack("<%dI" % entry_count, *offs) + bytes(blob)
        body.extend(type_chunk)
    pkg_size = pkg_header_size + len(body)
    pkg_name = package_name.encode("utf-16le").ljust(256, b"\x00")[:256]
    pkg_hdr = struct.pack("<HHII256sIIIII", RES_TABLE_PACKAGE_TYPE, pkg_header_size, pkg_size, 0x7F, pkg_name,
                          type_strings_off, len(type_names), key_strings_off, len(key_names), 0)
    assert len(pkg_hdr) == 288
    pkg_chunk = pkg_hdr + bytes(body)
    total = 12 + len(global_pool) + len(pkg_chunk)
    table_hdr = struct.pack("<HHII", RES_TABLE_TYPE, 12, total, 1)
    return table_hdr + global_pool + pkg_chunk

ANDROID_NS = "http://schemas.android.com/apk/res/android"
def manifest_xml(pkg, version_code, version_name, min_sdk, target_sdk, app_label_ref, icon_ref, round_icon_ref, activity_class, permissions, config_changes=0xFA0, extra_app_attrs=""):
    perms = []
    for p in permissions:
        if isinstance(p, tuple):
            perms.append('    <uses-permission android:name="%s" android:maxSdkVersion="%d" />' % (p[0], p[1]))
        else:
            perms.append('    <uses-permission android:name="%s" />' % p)
    app_name_attr = ('    android:name="%s"\n' % app_class) if app_class else ''
    service_xml = ''
    if service_class:
        service_xml = ('    <service\n        android:name="%s"\n        android:exported="false"\n        android:foregroundServiceType="2" />\n' % service_class)
    xml = f'''<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="{ANDROID_NS}"
    package="{pkg}"
    android:versionCode="{version_code}"
    android:versionName="{version_name}">
  <uses-sdk android:minSdkVersion="{min_sdk}" android:targetSdkVersion="{target_sdk}" />
{chr(10).join(perms)}
  <application
    android:label="@0x{app_label_ref:08x}"
    android:icon="@0x{icon_ref:08x}"
    android:roundIcon="@0x{round_icon_ref:08x}"
    android:allowBackup="false"
    android:supportsRtl="true"
    android:usesCleartextTraffic="false"
    android:hardwareAccelerated="true"{extra_app_attrs}>
    <activity
        android:name="{activity_class}"
        android:exported="true"
        android:configChanges="0x{config_changes:x}"
        android:launchMode="1">
      <intent-filter>
        <action android:name="android.intent.action.MAIN" />
        <category android:name="android.intent.category.LAUNCHER" />
      </intent-filter>
    </activity>
  </application>
</manifest>
'''
    return AxmlEncoder.encode(xml)

def adaptive_icon_xml(bg_res_id, fg_res_id):
    xml = f'''<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="{ANDROID_NS}">
  <background android:drawable="@0x{bg_res_id:08x}" />
  <foreground android:drawable="@0x{fg_res_id:08x}" />
</adaptive-icon>
'''
    return AxmlEncoder.encode(xml)

def build_apk(out_path, entries, sign=True):
    """entries: list of (name, bytes, compress_bool). Uses pureapk APKBuilder + signer."""
    from pureapk.builder import APKBuilder, align_zip_entry
    b = APKBuilder(io.BytesIO(), uncompressed_exts=(".arsc", ".png", ".so", ".m4a", ".mp3", ".ogg", ".wav", ".mp4"))
    for (name, data, compress) in entries:
        b.add_bytes(name, data, compress=compress)
    b.build()
    raw = b._output_path.getvalue() if hasattr(b._output_path, "getvalue") else None
    # _output_path is BytesIO? APKBuilder wraps output_path only when sign; just build manually
    return None

def pack_and_sign(out_path, entries, key_alias="release", sign=True, alignment=4, keystore_path=None):
    """entries: list of (arcname, bytes, compress: bool)."""
    import io as _io
    from pureapk.builder import align_zip_entry
    from pureapk.signature import APKSigner
    buf = _io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for (name, data, compress) in entries:
            info = zipfile.ZipInfo(name)
            info.compress_type = zipfile.ZIP_DEFLATED if compress else zipfile.ZIP_STORED
            info.external_attr = 0o644 << 16
            if not compress:
                info.extra = align_zip_entry(zf.fp.tell(), name, info.extra, alignment)
            zf.writestr(info, data)
    raw = buf.getvalue()
    if sign:
        raw = APKSigner.sign_apk_bytes(raw, key_alias=key_alias, alignment=alignment, keystore_path=keystore_path)
    with open(out_path, "wb") as f:
        f.write(raw)
    return len(raw)

if __name__ == "__main__":
    # self-test: build a minimal signed APK using given dex
    dex_path = sys.argv[1] if len(sys.argv) > 1 else "/tmp/jtest/classes.dex"
    out = sys.argv[2] if len(sys.argv) > 2 else "/tmp/minimal.apk"
    strings = [("app_name", "轻律")]
    mipmaps = [("ic_launcher", "res/mipmap/ic_launcher.xml"), ("ic_launcher_round", "res/mipmap/ic_launcher_round.xml"),
               ("ic_launcher_bg", "res/mipmap/ic_launcher_bg.png"), ("ic_launcher_fg", "res/mipmap/ic_launcher_fg.png")]
    arsc = build_arsc("com.qinglv.player", strings, mipmaps)
    # dummy 1x1 PNGs for test
    png = bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c63606060f80f0001050001a5f645400000000049454e44ae426082")
    icon_xml = adaptive_icon_xml(0x7f020002, 0x7f020003)
    mf = manifest_xml("com.qinglv.player", 1, "1.0.0", 26, 36, 0x7f010000, 0x7f020000, 0x7f020001, "com.test.Main",
                      ["android.permission.INTERNET", "android.permission.READ_MEDIA_AUDIO", ("android.permission.READ_EXTERNAL_STORAGE", 32)])
    entries = [
        ("AndroidManifest.xml", mf, True),
        ("resources.arsc", arsc, False),
        ("classes.dex", open(dex_path, "rb").read(), True),
        ("res/mipmap/ic_launcher.xml", icon_xml, True),
        ("res/mipmap/ic_launcher_round.xml", icon_xml, True),
        ("res/mipmap/ic_launcher_bg.png", png, False),
        ("res/mipmap/ic_launcher_fg.png", png, False),
    ]
    n = pack_and_sign(out, entries)
    print("wrote", out, n, "bytes")


def manifest_xml_full(pkg, version_code, version_name, min_sdk, target_sdk, app_label, icon_ref, round_icon_ref, launcher_class, main_class, app_class, permissions, config_changes=0xDA0, service_class=None):
    perms = []
    for p in permissions:
        if isinstance(p, tuple):
            perms.append('    <uses-permission android:name="%s" android:maxSdkVersion="%d" />' % (p[0], p[1]))
        else:
            perms.append('    <uses-permission android:name="%s" />' % p)
    app_name_attr = ('    android:name="%s"\n' % app_class) if app_class else ''
    service_xml = ''
    if service_class:
        service_xml = ('    <service\n        android:name="%s"\n        android:exported="false"\n        android:foregroundServiceType="2" />\n' % service_class)
    xml = f'''<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="{ANDROID_NS}"
    package="{pkg}"
    android:versionCode="{version_code}"
    android:versionName="{version_name}">
  <uses-sdk android:minSdkVersion="{min_sdk}" android:targetSdkVersion="{target_sdk}" />
{chr(10).join(perms)}
  <application
{app_name_attr}    android:label="{app_label}"
    android:theme="@0x0103012c"
    android:icon="@0x{icon_ref:08x}"
    android:roundIcon="@0x{round_icon_ref:08x}"
    android:allowBackup="false"
    android:supportsRtl="true"
    android:usesCleartextTraffic="false"
    android:hardwareAccelerated="true">
    <activity
        android:name="{launcher_class}"
        android:exported="true"
        android:configChanges="0x{config_changes:x}"
        android:launchMode="1">
      <intent-filter>
        <action android:name="android.intent.action.MAIN" />
        <category android:name="android.intent.category.LAUNCHER" />
      </intent-filter>
    </activity>
    <activity
        android:name="{main_class}"
        android:exported="true"
        android:configChanges="0x{config_changes:x}"
        android:launchMode="1" />
{service_xml}  </application>
</manifest>
'''
    return AxmlEncoder.encode(xml)
