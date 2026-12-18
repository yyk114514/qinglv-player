"""Port of key ART DexFileVerifier checks (header/map/ID ordering/class data/code items/MUTF-8)."""
import struct, sys, hashlib, zlib

class Fail(Exception): pass

class DexChecker:
    def __init__(self, d):
        self.d = d; self.errors = []
    def err(self, msg):
        self.errors.append(msg)
    def u16(self,o): return struct.unpack_from('<H', self.d, o)[0]
    def u32(self,o): return struct.unpack_from('<I', self.d, o)[0]
    def i32(self,o): return struct.unpack_from('<i', self.d, o)[0]
    def align4(self,o): return (o + 3) & ~3
    def uleb(self,o):
        v=0; sh=0; p=o
        while True:
            if p >= len(self.d): raise Fail('uleb out of bounds')
            b=self.d[p]; p+=1; v |= (b&0x7f)<<sh; sh+=7
            if not b&0x80: return v,p
            if sh > 35: raise Fail('uleb too long')
    def sleb(self,o):
        v=0; sh=0; p=o
        while True:
            if p >= len(self.d): raise Fail('sleb out of bounds')
            b=self.d[p]; p+=1; v |= (b&0x7f)<<sh; sh+=7
            if not b&0x80:
                if sh < 32 and (b & 0x40): v |= -(1<<sh)
                return v,p
            if sh > 35: raise Fail('sleb too long')
    def mutf8_decode(self, o):
        size, p = self.uleb(o)
        units = []
        avail = len(self.d) - p
        for i in range(size):
            if p >= len(self.d): raise Fail('string truncated')
            b = self.d[p]; p += 1
            top = b >> 4
            if top <= 7:
                if b == 0: raise Fail('zero byte in string data')
                units.append(b)
            elif top in (0x0c, 0x0d):
                b2 = self.d[p]; p += 1
                if (b2 & 0xc0) != 0x80: raise Fail('bad cont byte')
                val = ((b & 0x1f) << 6) | (b2 & 0x3f)
                if val != 0 and val < 0x80: raise Fail('overlong 2-byte')
                units.append(val)
            elif top == 0x0e:
                b2 = self.d[p]; b3 = self.d[p+1]; p += 2
                if (b2 & 0xc0) != 0x80 or (b3 & 0xc0) != 0x80: raise Fail('bad cont 3byte')
                val = ((b & 0x0f) << 12) | ((b2 & 0x3f) << 6) | (b3 & 0x3f)
                if val < 0x800: raise Fail('overlong 3-byte')
                units.append(val)
            else:
                raise Fail('illegal mutf8 start %02x' % b)
        if p >= len(self.d) or self.d[p] != 0: raise Fail('missing string terminator')
        p += 1
        return units, p
    def type_desc_ok(self, desc, allow_array=False, allow_void=False):
        if not desc: return False
        if desc == 'V': return allow_void
        if desc[0] in 'ZBSCIJFD': return len(desc) == 1
        if desc[0] == 'L':
            if not desc.endswith(';') or len(desc) < 3: return False
            inner = desc[1:-1]
            if not inner or inner[0] == '[': return False
            # disallow obvious invalid chars
            for c in inner:
                if c in '.;[' : return False
            return True
        if desc[0] == '[':
            if len(desc) < 2: return False
            return allow_array and self.type_desc_ok(desc[1:], allow_array=True, allow_void=False)
        return False
    def shorty_char(self, desc):
        return 'L' if desc[0] in 'L[' else desc[0]
    def run(self):
        d = self.d
        if len(d) < 112: raise Fail('truncated header')
        if d[:8] != b'dex\n035\x00': raise Fail('bad magic')
        (file_size,hsz,endian,link_sz,link_off,map_off,sids,soff,tids,toff,pids,poff,fids,foff,mids,moff,cds,cdoff,dsz,doff) = struct.unpack_from('<20I', d, 32)
        if file_size != len(d): self.err('file_size mismatch %d vs %d' % (file_size, len(d)))
        if hsz != 112: self.err('header_size %d' % hsz)
        if endian != 0x12345678: self.err('endian')
        if zlib.adler32(d[12:]) & 0xffffffff != self.u32(8): self.err('checksum')
        if hashlib.sha1(d[32:]).digest() != d[12:32]: self.err('sha1')
        def chk_region(off, cnt, esz, align, name):
            if cnt == 0: return
            if off % align: self.err('%s unaligned %d' % (name, off))
            if off < 112 or off + cnt*esz > len(d): self.err('%s out of bounds' % name)
        chk_region(soff,sids,4,4,'string_ids'); chk_region(toff,tids,4,4,'type_ids'); chk_region(poff,pids,12,4,'proto_ids')
        chk_region(foff,fids,8,4,'field_ids'); chk_region(moff,mids,8,4,'method_ids'); chk_region(cdoff,cds,32,4,'class_defs')
        if doff + dsz != len(d): self.err('data range %d+%d != %d' % (doff, dsz, len(d)))
        if (doff % 4) != 0: self.err('data_off not aligned')
        # map
        map_cnt = self.u32(map_off)
        map_items = []
        entries_ok = True
        for i in range(map_cnt):
            t, u, cnt, off = struct.unpack_from('<HHII', d, map_off+4+i*12)
            map_items.append((t,cnt,off))
        if map_items and map_items[0][0] != 0: self.err('map missing header')
        if not any(t==0x1000 for t,c,o in map_items): self.err('map missing maplist')
        last_off = -1
        for t,cnt,off in map_items:
            if off <= last_off: self.err('map out of order %x after %x type %x' % (off,last_off,t)); entries_ok=False
            last_off = off
        m = {t:(cnt,off) for t,cnt,off in map_items}
        def expect_section(t, hdr_count, hdr_off, name):
            if hdr_count == 0: return
            if t not in m: self.err('map missing '+name); return
            if m[t][0] != hdr_count or m[t][1] != hdr_off:
                self.err('map mismatch %s: map %s hdr %d/%d' % (name, m[t], hdr_count, hdr_off))
        # strings
        strings_utf16 = []
        string_offs = []
        for i in range(sids):
            off = self.u32(soff + 4*i); string_offs.append(off)
            try:
                units, endp = self.mutf8_decode(off)
                strings_utf16.append(units)
            except Fail as e:
                self.err('string %d @%d: %s' % (i, off, e)); strings_utf16.append([])
        for i in range(1, len(strings_utf16)):
            if strings_utf16[i-1] >= strings_utf16[i]:
                a = ''.join(chr(u) for u in strings_utf16[i-1][:30]); b = ''.join(chr(u) for u in strings_utf16[i][:30])
                self.err('string_ids out of order at %d: %r then %r' % (i, a, b))
        strings = [''.join(chr(u) for u in us) for us in strings_utf16]
        def s(i):
            if not (0 <= i < len(strings)): raise Fail('string idx %d' % i)
            return strings[i]
        # types
        types = []
        for i in range(tids):
            idx = self.u32(toff + 4*i)
            if idx >= len(strings): self.err('type %d bad string %d' % (i, idx)); types.append('')
            else: types.append(strings[idx])
        for i in range(1, tids):
            if self.u32(toff+4*(i-1)) >= self.u32(toff+4*i): self.err('type_ids out of order at %d' % i)
        for i,t in enumerate(types):
            if not self.type_desc_ok(t, allow_array=True, allow_void=True): self.err('bad type desc %d: %r' % (i,t))
        def t(i):
            if not (0 <= i < len(types)): raise Fail('type idx %d' % i)
            return types[i]
        # protos
        protos = []
        for i in range(pids):
            shorty_i, ret_i, params_off = struct.unpack_from('<III', d, poff + 12*i)
            params = []
            if params_off:
                psz = self.u32(params_off)
                for j in range(psz):
                    params.append(self.u16(params_off+4+2*j))
            shorty = s(shorty_i); ret = t(ret_i)
            exp = self.shorty_char(ret) + ''.join(self.shorty_char(t(p)) for p in params)
            if shorty != exp: self.err('proto %d shorty %r != %r' % (i, shorty, exp))
            if not self.type_desc_ok(ret, allow_array=True, allow_void=True): self.err('proto %d bad ret %r' % (i,ret))
            for p in params:
                if not self.type_desc_ok(t(p), allow_array=True, allow_void=False): self.err('proto %d bad param %r' % (i,t(p)))
            protos.append((ret_i, tuple(params)))
        # proto ordering per ART
        for i in range(1, pids):
            pr, pp = protos[i-1]; cr, cp = protos[i]
            if pr > cr: self.err('proto %d return out of order' % i)
            elif pr == cr:
                broke = False
                for a,b in zip(pp, cp):
                    if a < b: broke = True; break
                    if a > b: self.err('proto %d params out of order' % i); broke = True; break
                if not broke:
                    if len(cp) <= len(pp): self.err('proto %d prefix order bad' % i)
        # fields
        fields = []
        for i in range(fids):
            ci, ti, ni = struct.unpack_from('<HHI', d, foff + 8*i)
            fields.append((ci,ni,ti))
            if ci >= tids or ti >= tids or ni >= sids: self.err('field %d idx range' % i); continue
            if not t(ci).startswith('L'): self.err('field %d class desc %r' % (i,t(ci)))
            if t(ti) == 'V': self.err('field %d void type' % i)
            name = s(ni)
            if not name or name[0] in '<' or any(c in '. ;[/' for c in name): self.err('field %d bad name %r' % (i,name))
        for i in range(1, fids):
            p = fields[i-1]; c = fields[i]
            if (p[0],p[1],p[2]) >= (c[0],c[1],c[2]): self.err('field_ids out of order at %d' % i)
        # methods
        methods = []
        for i in range(mids):
            ci, pi, ni = struct.unpack_from('<HHI', d, moff + 8*i)
            methods.append((ci,ni,pi))
            if ci >= tids or pi >= pids or ni >= sids: self.err('method %d idx range' % i); continue
            if not (t(ci).startswith('L') or t(ci).startswith('[')): self.err('method %d class desc %r' % (i,t(ci)))
            name = s(ni)
            if name not in ('<init>', '<clinit>') and (not name or name[0] in '<' or any(c in '. ;[/' for c in name)): self.err('method %d bad name %r' % (i,name))
        for i in range(1, mids):
            p = methods[i-1]; c = methods[i]
            if (p[0],p[1],p[2]) >= (c[0],c[1],c[2]): self.err('method_ids out of order at %d' % i)
        # class defs
        class_defs = []
        for i in range(cds):
            vals = struct.unpack_from('<IIIIIIII', d, cdoff + 32*i)
            class_defs.append(vals)
        for i in range(1, cds):
            if class_defs[i-1][0] >= class_defs[i][0]: self.err('class_defs out of order at %d' % i)
        # data section item tracking
        section_starts = {}
        code_starts = {}
        class_data_starts = {}
        type_list_starts = set()
        # type lists
        if 0x1001 in m:
            cnt, off = m[0x1001]; p = off
            for i in range(cnt):
                ap = self.align4(p)
                if ap > p and any(self.d[q] != 0 for q in range(p, ap)): self.err('nonzero padding before type_list %d' % i)
                p = ap
                start = p; type_list_starts.add(start)
                sz = self.u32(p); p += 4
                for j in range(sz):
                    ti = self.u16(p); p += 2
                    if ti >= tids: self.err('type_list %d bad idx %d' % (i, ti))
            # no need to check tail padding to next section yet
        # string section item starts (for offset map)
        string_starts = set(string_offs)
        # code items
        if 0x2001 in m:
            cnt, off = m[0x2001]
            p = off
            if p != self.align4(p): self.err('code section unaligned')
            for i in range(cnt):
                ap = self.align4(p)
                if ap > p and any(self.d[q] != 0 for q in range(p, ap)): self.err('nonzero padding before code item %d' % i)
                p = ap
                start = p; code_starts[start] = i
                if start + 16 > len(d): self.err('code %d truncated header' % i); break
                regs, ins, outs, tries, dbg, insns_sz = struct.unpack_from('<HHHHII', d, start)
                if ins > regs: self.err('code %d ins_size %d > regs_size %d' % (i, ins, regs))
                q = start + 16
                insn_end = q + insns_sz*2
                if insn_end > len(d): self.err('code %d insns out of range' % i); break
                if tries:
                    if insns_sz % 2: 
                        if self.u16(insn_end) != 0: self.err('code %d nonzero insn padding' % i)
                        q = insn_end + 2
                    else: q = insn_end
                    try_start = q
                    handler_base = try_start + tries*8
                    hp = handler_base
                    handlers_sz, hp = self.uleb(hp)
                    handler_offs = []
                    for hi in range(handlers_sz):
                        hstart = hp
                        handler_offs.append(hstart - handler_base)
                        size, hp = self.sleb(hp)
                        catch_all = size <= 0
                        if catch_all: size = -size
                        for _ in range(size):
                            tidx, hp = self.uleb(hp); addr, hp = self.uleb(hp)
                            if tidx >= tids: self.err('code %d handler bad type' % i)
                            if addr >= insns_sz: self.err('code %d handler addr out of range' % i)
                        if catch_all:
                            addr, hp = self.uleb(hp)
                            if addr >= insns_sz: self.err('code %d catchall addr out of range' % i)
                    # tries
                    last_addr = 0
                    for ti in range(tries):
                        tstart, tcnt, hoff = struct.unpack_from('<IHH', d, try_start + ti*8)
                        if tstart < last_addr: self.err('code %d try out of order' % i)
                        if tstart >= insns_sz: self.err('code %d try start bad' % i)
                        if tstart + tcnt > insns_sz: self.err('code %d try count bad' % i)
                        if hoff not in handler_offs: self.err('code %d bogus handler_off %d (have %r)' % (i, hoff, handler_offs))
                        last_addr = tstart + tcnt
                    p = hp
                else:
                    p = insn_end
                off = p
            end_code = p
        # class data
        if 0x2000 in m:
            cnt, off = m[0x2000]; p = off
            for i in range(cnt):
                start = p; class_data_starts[start] = i
                ns, p = self.uleb(p); ni, p = self.uleb(p); nd, p = self.uleb(p); nv, p = self.uleb(p)
                idx = 0
                for _ in range(ns):
                    diff, p = self.uleb(p); af, p = self.uleb(p); idx += diff
                    if idx >= fids: self.err('class_data %d field idx %d' % (i, idx))
                    if not (af & 0x8): self.err('class_data %d static field not static' % i)
                idx = 0
                for _ in range(ni):
                    diff, p = self.uleb(p); af, p = self.uleb(p); idx += diff
                    if idx >= fids: self.err('class_data %d inst field idx %d' % (i, idx))
                    if af & 0x8: self.err('class_data %d instance field static' % i)
                dm = []
                idx = 0
                for _ in range(nd):
                    diff, p = self.uleb(p); af, p = self.uleb(p); co, p = self.uleb(p); idx += diff; dm.append(idx)
                    if idx >= mids: self.err('class_data %d direct method idx %d' % (i, idx))
                    if co and co not in code_starts: self.err('class_data %d direct method code_off %d not code start' % (i,co))
                vm = []
                idx = 0
                for _ in range(nv):
                    diff, p = self.uleb(p); af, p = self.uleb(p); co, p = self.uleb(p); idx += diff; vm.append(idx)
                    if idx >= mids: self.err('class_data %d virtual method idx %d' % (i, idx))
                    if co and co not in code_starts: self.err('class_data %d virtual method code_off %d not code start' % (i,co))
                if set(dm) & set(vm): self.err('class_data %d method in both direct and virtual' % i)
        # map sections offsets vs detected starts and padding between sections
        expected = {}
        if 0x1001 in m: expected[0x1001] = (len(type_list_starts), min(type_list_starts) if type_list_starts else 0)
        if 0x2002 in m: expected[0x2002] = (len(string_starts), min(string_starts) if string_starts else 0)
        if 0x2001 in m: expected[0x2001] = (len(code_starts), min(code_starts) if code_starts else 0)
        if 0x2000 in m: expected[0x2000] = (len(class_data_starts), min(class_data_starts) if class_data_starts else 0)
        for t, (cnt, off) in m.items():
            if t not in expected: continue
            ec, eo = expected[t]
            if ec != cnt or eo != off:
                self.err('map %x expects count/off %d/%d but found %d/%d' % (t, cnt, off, ec, eo))
        # padding between sections: all bytes not part of items/sections must be 0 or map/ids/header
        # check class defs references
        for i, (ci, acc, sup, ifoff, src, ann, cdata, sv) in enumerate(class_defs):
            if ci >= tids: self.err('class_def %d bad class idx' % i); continue
            cname = types[ci] if ci < len(types) else ''
            if acc & ~0xffff: self.err('class_def %d bad flags %x' % (i, acc))
            if acc & 0x200 and not (acc & 0x400): self.err('class_def %d interface not abstract' % i)
            if (acc & 0x400) and (acc & 0x10): self.err('class_def %d abstract+final' % i)
            if not cname.startswith('L'): self.err('class_def %d bad class desc %r' % (i,cname))
            if sup != 0xffffffff:
                if sup >= tids or not types[sup].startswith('L'): self.err('class_def %d bad super' % i)
            if ifoff and ifoff not in type_list_starts: self.err('class_def %d ifoff %d not type_list' % (i, ifoff))
            if cdata and cdata not in class_data_starts: self.err('class_def %d class_data_off %d not item start' % (i, cdata))
            if src != 0xffffffff and src >= sids: self.err('class_def %d source idx' % i)
            if ann or sv: self.err('class_def %d unexpected ann/sv' % i)
            if cdata:
                # verify class data fields/methods belong to this class
                p = cdata; ns,p=self.uleb(p); ni,p=self.uleb(p); nd,p=self.uleb(p); nv,p=self.uleb(p)
                idx=0
                for lst,n,sd in ((ns,1,0),(ni,1,0)):
                    pass
        # check encoded fields/methods classes and flags in class_data vs class_defs
        # map class_defs by class_data start
        cd_map = {v[6]: v for v in class_defs if v[6]}
        for start, idx in class_data_starts.items():
            if start not in cd_map: self.err('orphan class_data at %d' % start); continue
            ci, acc, sup, ifoff, src, ann, cdata, sv = cd_map[start]
            p = start; ns,p=self.uleb(p); ni,p=self.uleb(p); nd,p=self.uleb(p); nv,p=self.uleb(p)
            for n in (ns, ni):
                idx=0
                for _ in range(n):
                    diff,p=self.uleb(p); af,p=self.uleb(p); idx += diff
                    if idx < fids and fields[idx][0] != ci: self.err('class_data field %d belongs to other class' % idx)
                    if af & ~0x50df: self.err('field %d bad flags %x' % (idx, af))
                    if (af & 0x1) + ((af>>1)&1) + ((af>>2)&1) > 1: self.err('field %d multiple visibility' % idx)
            for is_direct, n in ((True, nd), (False, nv)):
                idx=0
                for _ in range(n):
                    diff,p=self.uleb(p); af,p=self.uleb(p); co,p=self.uleb(p); idx += diff
                    if idx >= mids: continue
                    mci,mni,mpi = methods[idx]; name = s(mni)
                    if mci != ci: self.err('class_data method %d belongs to other class' % idx)
                    if af & ~0x13dff: self.err('method %d bad flags %x' % (idx, af))
                    if (af & 0x1) + ((af>>1)&1) + ((af>>2)&1) > 1: self.err('method %d multiple visibility' % idx)
                    is_ctor = name in ('<init>','<clinit>')
                    if name == '<init>':
                        if not (af & 0x10000): self.err('method %d <init> missing ctor flag' % idx)
                        if af & 0x8: self.err('method %d <init> static' % idx)
                        if not is_direct: self.err('method %d <init> not direct' % idx)
                        if af & ~(0x10000|0x1|0x2|0x4|0x800|0x80|0x1000): self.err('method %d <init> bad flags %x' % (idx,af))
                        if not co: self.err('method %d <init> no code' % idx)
                        if protos[mpi][0] >= len(types) or types[protos[mpi][0]] != 'V': self.err('method %d <init> not void' % idx)
                    elif name == '<clinit>':
                        if not (af & 0x10008) == 0x10008: self.err('method %d <clinit> flags' % idx)
                        if not is_direct: self.err('method %d <clinit> not direct' % idx)
                    else:
                        if af & 0x10000: self.err('method %d non-ctor has ctor flag' % idx)
                        if bool(af & 0x8) != is_direct and not (af & 0x2): self.err('method %d direct classification mismatch' % idx)
                        if not co: self.err('method %d no code' % idx)
        # check code item's parent class etc via map count may suffice
        return self.errors

def check_path(path):
    if path.endswith('.apk') or path.endswith('.zip'):
        import zipfile
        data = zipfile.ZipFile(path).read('classes.dex')
    else:
        data = open(path,'rb').read()
    return DexChecker(data).run()

if __name__ == '__main__':
    for p in sys.argv[1:]:
        errs = check_path(p)
        print(p, 'errors:', len(errs))
        for e in errs[:40]: print(' ', e)
