// Independent verification of APK Signature Scheme v2 (RSA-SHA256) + v1 files.
const fs = require('fs');
const crypto = require('crypto');
const p = process.argv[2];
const data = fs.readFileSync(p);
const eocd = data.lastIndexOf(Buffer.from([0x50,0x4b,0x05,0x06]));
if (eocd < 0) throw new Error('no EOCD');
const cdOff = data.readUInt32LE(eocd + 16);
const cdSize = data.readUInt32LE(eocd + 12);
const magic = Buffer.from('APK Sig Block 42');
const magicPos = data.lastIndexOf(magic, eocd);
if (magicPos < 0) throw new Error('no signing block magic');
const u64 = (b, o) => Number(b.readBigUInt64LE(o));
const blockSize = u64(data, magicPos - 8);
const blockStart = magicPos + 16 - blockSize - 8;
const sizeTop = u64(data, blockStart);
console.log('signing block', blockStart, 'size', sizeTop, blockSize, 'cdOff', cdOff, 'match', blockSize === sizeTop, blockStart === cdOff - 0 ? 'startsAtCD?' : '');
// parse pairs
let pos = blockStart + 8;
const pairs = {};
while (pos < magicPos - 8) {
  const len = u64(data, pos); const id = data.readUInt32LE(pos + 8);
  pairs[id.toString(16)] = data.slice(pos + 12, pos + 8 + len);
  pos += 8 + len;
}
console.log('pairs', Object.keys(pairs));
const v2 = pairs['7109871a'];
if (!v2) throw new Error('no v2 block');
function lp(buf, off) { const len = buf.readUInt32LE(off); return [buf.slice(off + 4, off + 4 + len), off + 4 + len]; }
let signers, off = 0;
[signers, off] = lp(v2, off);
let signer; [signer, off] = lp(signers, 0);
let so = 0, signedData, sigs, pubkey;
[signedData, so] = lp(signer, so);
[sigs, so] = lp(signer, so);
[pubkey, so] = lp(signer, so);
console.log('signedData', signedData.length, 'sigs', sigs.length, 'pubkey', pubkey.length);
let sdOff = 0, digests, certs, attrs;
[digests, sdOff] = lp(signedData, sdOff);
[certs, sdOff] = lp(signedData, sdOff);
[attrs, sdOff] = lp(signedData, sdOff);
let dOff = 0, dRec; [dRec, dOff] = lp(digests, 0);
const algId = dRec.readUInt32LE(0);
let storedDigest; [storedDigest, ] = lp(dRec, 4);
console.log('digest alg', algId.toString(16), 'stored', storedDigest.toString('hex'));
let cOff = 0, cert; [cert, cOff] = lp(certs, 0);
console.log('cert sha256', crypto.createHash('sha256').update(cert).digest('hex'));
// signature check
let sgOff = 0, sRec; [sRec, sgOff] = lp(sigs, 0);
const sigAlg = sRec.readUInt32LE(0);
let sig; [sig, ] = lp(sRec, 4);
const key = crypto.createPublicKey({key: pubkey, format: 'der', type: 'spki'});
const okSig = crypto.verify('RSA-SHA256', signedData, key, sig);
console.log('sig alg', sigAlg.toString(16), 'RSA-SHA256 verify:', okSig);
// digest verify
const eocdMod = Buffer.from(data.slice(eocd));
eocdMod.writeUInt32LE(blockStart, 16);
const part1 = data.slice(0, blockStart);
const part2 = data.slice(cdOff, eocd);
const part3 = eocdMod;
const chunks = [];
for (const part of [part1, part2, part3]) {
  for (let i = 0; i < part.length; i += 1048576) {
    const ch = part.slice(i, i + 1048576);
    const h = crypto.createHash('sha256');
    h.update(Buffer.from([0xa5])); const l = Buffer.alloc(4); l.writeUInt32LE(ch.length); h.update(l); h.update(ch);
    chunks.push(h.digest());
  }
}
const top = crypto.createHash('sha256'); top.update(Buffer.from([0x5a])); const cl = Buffer.alloc(4); cl.writeUInt32LE(chunks.length); top.update(cl);
for (const c of chunks) top.update(c);
const calc = top.digest();
console.log('digest match:', calc.equals(storedDigest));
// cert pubkey consistency
const x509 = new crypto.X509Certificate(cert);
console.log('x509 subject:', x509.subject.replace(/\n/g, ' '), 'valid to', x509.validTo, 'self-signed:', x509.verify(x509.publicKey));
const certPub = x509.publicKey.export({type:'spki', format:'der'});
console.log('cert pubkey matches v2 pubkey:', Buffer.compare(certPub, pubkey) === 0);
