// node_modules/fflate/esm/browser.js
var u8 = Uint8Array;
var u16 = Uint16Array;
var i32 = Int32Array;
var fleb = new u8([
  0,
  0,
  0,
  0,
  0,
  0,
  0,
  0,
  1,
  1,
  1,
  1,
  2,
  2,
  2,
  2,
  3,
  3,
  3,
  3,
  4,
  4,
  4,
  4,
  5,
  5,
  5,
  5,
  0,
  /* unused */
  0,
  0,
  /* impossible */
  0
]);
var fdeb = new u8([
  0,
  0,
  0,
  0,
  1,
  1,
  2,
  2,
  3,
  3,
  4,
  4,
  5,
  5,
  6,
  6,
  7,
  7,
  8,
  8,
  9,
  9,
  10,
  10,
  11,
  11,
  12,
  12,
  13,
  13,
  /* unused */
  0,
  0
]);
var clim = new u8([16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15]);
var freb = function(eb, start) {
  var b = new u16(31);
  for (var i2 = 0; i2 < 31; ++i2) {
    b[i2] = start += 1 << eb[i2 - 1];
  }
  var r = new i32(b[30]);
  for (var i2 = 1; i2 < 30; ++i2) {
    for (var j = b[i2]; j < b[i2 + 1]; ++j) {
      r[j] = j - b[i2] << 5 | i2;
    }
  }
  return { b, r };
};
var _a = freb(fleb, 2);
var fl = _a.b;
var revfl = _a.r;
fl[28] = 258, revfl[258] = 28;
var _b = freb(fdeb, 0);
var fd = _b.b;
var revfd = _b.r;
var rev = new u16(32768);
for (i = 0; i < 32768; ++i) {
  x = (i & 43690) >> 1 | (i & 21845) << 1;
  x = (x & 52428) >> 2 | (x & 13107) << 2;
  x = (x & 61680) >> 4 | (x & 3855) << 4;
  rev[i] = ((x & 65280) >> 8 | (x & 255) << 8) >> 1;
}
var x;
var i;
var hMap = (function(cd, mb, r) {
  var s = cd.length;
  var i2 = 0;
  var l = new u16(mb);
  for (; i2 < s; ++i2) {
    if (cd[i2])
      ++l[cd[i2] - 1];
  }
  var le = new u16(mb);
  for (i2 = 1; i2 < mb; ++i2) {
    le[i2] = le[i2 - 1] + l[i2 - 1] << 1;
  }
  var co;
  if (r) {
    co = new u16(1 << mb);
    var rvb = 15 - mb;
    for (i2 = 0; i2 < s; ++i2) {
      if (cd[i2]) {
        var sv = i2 << 4 | cd[i2];
        var r_1 = mb - cd[i2];
        var v = le[cd[i2] - 1]++ << r_1;
        for (var m = v | (1 << r_1) - 1; v <= m; ++v) {
          co[rev[v] >> rvb] = sv;
        }
      }
    }
  } else {
    co = new u16(s);
    for (i2 = 0; i2 < s; ++i2) {
      if (cd[i2]) {
        co[i2] = rev[le[cd[i2] - 1]++] >> 15 - cd[i2];
      }
    }
  }
  return co;
});
var flt = new u8(288);
for (i = 0; i < 144; ++i)
  flt[i] = 8;
var i;
for (i = 144; i < 256; ++i)
  flt[i] = 9;
var i;
for (i = 256; i < 280; ++i)
  flt[i] = 7;
var i;
for (i = 280; i < 288; ++i)
  flt[i] = 8;
var i;
var fdt = new u8(32);
for (i = 0; i < 32; ++i)
  fdt[i] = 5;
var i;
var flrm = /* @__PURE__ */ hMap(flt, 9, 1);
var fdrm = /* @__PURE__ */ hMap(fdt, 5, 1);
var max = function(a) {
  var m = a[0];
  for (var i2 = 1; i2 < a.length; ++i2) {
    if (a[i2] > m)
      m = a[i2];
  }
  return m;
};
var bits = function(d, p, m) {
  var o = p / 8 | 0;
  return (d[o] | d[o + 1] << 8) >> (p & 7) & m;
};
var bits16 = function(d, p) {
  var o = p / 8 | 0;
  return (d[o] | d[o + 1] << 8 | d[o + 2] << 16) >> (p & 7);
};
var shft = function(p) {
  return (p + 7) / 8 | 0;
};
var slc = function(v, s, e) {
  if (s == null || s < 0)
    s = 0;
  if (e == null || e > v.length)
    e = v.length;
  return new u8(v.subarray(s, e));
};
var ec = [
  "unexpected EOF",
  "invalid block type",
  "invalid length/literal",
  "invalid distance",
  "stream finished",
  "no stream handler",
  ,
  // determined by compression function
  "no callback",
  "invalid UTF-8 data",
  "invalid extra field",
  "date not in range 1980-2099",
  "filename too long",
  "stream finishing",
  "invalid zip data",
  // determined by unknown compression method
  "comment too long"
];
var err = function(ind, msg, nt) {
  var e = new Error(msg || ec[ind]);
  e.code = ind;
  if (Error.captureStackTrace)
    Error.captureStackTrace(e, err);
  if (!nt)
    throw e;
  return e;
};
var inflt = function(dat, st, buf, dict) {
  var sl = dat.length, dl = dict ? dict.length : 0, tbts = sl * 8;
  var noBuf = !buf, fst = st.i;
  var resize = noBuf || fst != 2;
  var final = st.f || 0, pos = st.p || 0, bt = st.b || 0, lm = st.l, dm = st.d, lbt = st.m, dbt = st.n;
  if (!sl || final && !lm)
    return noBuf ? new u8(0) : buf.subarray(0, st.b || 0);
  if (noBuf)
    buf = new u8(sl * 3);
  var cbuf = function(l2) {
    var bl = buf.length;
    if (l2 > bl) {
      var nbuf = new u8(Math.max(bl * 2, l2));
      nbuf.set(buf);
      buf = nbuf;
    }
  };
  do {
    if (!lm) {
      final = bits(dat, pos, 1);
      var type = bits(dat, pos + 1, 3);
      pos += 3;
      if (!type) {
        var s = shft(pos) + 4, l = dat[s - 4] | dat[s - 3] << 8, t = s + l;
        if (t > sl) {
          if (fst)
            err(0);
          break;
        }
        if (resize)
          cbuf(bt + l);
        buf.set(dat.subarray(s, Math.min(t, s + buf.length - bt)), bt);
        st.b = bt += l, st.p = pos = t * 8, st.f = final;
        continue;
      } else if (type == 1)
        lm = flrm, dm = fdrm, lbt = 9, dbt = 5;
      else if (type == 2) {
        var hLit = bits(dat, pos, 31) + 257, hcLen = bits(dat, pos + 10, 15) + 4;
        var tl = hLit + bits(dat, pos + 5, 31) + 1;
        pos += 14;
        var ldt = new u8(tl);
        var clt = new u8(19);
        for (var i2 = 0; i2 < hcLen; ++i2) {
          clt[clim[i2]] = bits(dat, pos + i2 * 3, 7);
        }
        pos += hcLen * 3;
        var clb = max(clt), clbmsk = (1 << clb) - 1;
        var clm = hMap(clt, clb, 1);
        for (var i2 = 0; i2 < tl; ) {
          var r = clm[bits(dat, pos, clbmsk)];
          pos += r & 15;
          var s = r >> 4;
          if (s < 16) {
            ldt[i2++] = s;
          } else {
            var c = 0, n = 0;
            if (s == 16)
              n = 3 + bits(dat, pos, 3), pos += 2, c = ldt[i2 - 1];
            else if (s == 17)
              n = 3 + bits(dat, pos, 7), pos += 3;
            else if (s == 18)
              n = 11 + bits(dat, pos, 127), pos += 7;
            while (n--)
              ldt[i2++] = c;
          }
        }
        var lt = ldt.subarray(0, hLit), dt = ldt.subarray(hLit);
        lbt = max(lt);
        dbt = max(dt);
        lm = hMap(lt, lbt, 1);
        dm = hMap(dt, dbt, 1);
      } else
        err(1);
      if (pos > tbts) {
        if (fst)
          err(0);
        break;
      }
    }
    if (resize)
      cbuf(bt + 131072);
    var lms = (1 << lbt) - 1, dms = (1 << dbt) - 1;
    var lpos = pos;
    for (; ; lpos = pos) {
      var c = lm[bits16(dat, pos) & lms], sym = c >> 4;
      pos += c & 15;
      if (pos > tbts) {
        if (fst)
          err(0);
        break;
      }
      if (!c)
        err(2);
      if (sym < 256)
        buf[bt++] = sym;
      else if (sym == 256) {
        lpos = pos, lm = null;
        break;
      } else {
        var add = sym - 254;
        if (sym > 264) {
          var i2 = sym - 257, b = fleb[i2];
          add = bits(dat, pos, (1 << b) - 1) + fl[i2];
          pos += b;
        }
        var d = dm[bits16(dat, pos) & dms], dsym = d >> 4;
        if (!d)
          err(3);
        pos += d & 15;
        var dt = fd[dsym];
        if (dsym > 3) {
          var b = fdeb[dsym];
          dt += bits16(dat, pos) & (1 << b) - 1, pos += b;
        }
        if (pos > tbts) {
          if (fst)
            err(0);
          break;
        }
        if (resize)
          cbuf(bt + 131072);
        var end = bt + add;
        if (bt < dt) {
          var shift = dl - dt, dend = Math.min(dt, end);
          if (shift + bt < 0)
            err(3);
          for (; bt < dend; ++bt)
            buf[bt] = dict[shift + bt];
        }
        for (; bt < end; ++bt)
          buf[bt] = buf[bt - dt];
      }
    }
    st.l = lm, st.p = lpos, st.b = bt, st.f = final;
    if (lm)
      final = 1, st.m = lbt, st.d = dm, st.n = dbt;
  } while (!final && (resize || bt < buf.length));
  return bt != buf.length && noBuf ? slc(buf, 0, bt) : buf.subarray(0, bt);
};
var et = /* @__PURE__ */ new u8(0);
var b2 = function(d, b) {
  return d[b] | d[b + 1] << 8;
};
var b4 = function(d, b) {
  return (d[b] | d[b + 1] << 8 | d[b + 2] << 16 | d[b + 3] << 24) >>> 0;
};
var b8 = function(d, b) {
  return b4(d, b) + b4(d, b + 4) * 4294967296;
};
function inflateSync(data, opts) {
  return inflt(data, { i: 2 }, opts && opts.out, opts && opts.dictionary);
}
var td = typeof TextDecoder != "undefined" && /* @__PURE__ */ new TextDecoder();
var tds = 0;
try {
  td.decode(et, { stream: true });
  tds = 1;
} catch (e) {
}
var dutf8 = function(d) {
  for (var r = "", i2 = 0; ; ) {
    var c = d[i2++];
    var eb = (c > 127) + (c > 223) + (c > 239);
    if (i2 + eb > d.length)
      return { s: r, r: slc(d, i2 - 1) };
    if (!eb)
      r += String.fromCharCode(c);
    else if (eb == 3) {
      c = ((c & 15) << 18 | (d[i2++] & 63) << 12 | (d[i2++] & 63) << 6 | d[i2++] & 63) - 65536, r += String.fromCharCode(55296 | c >> 10, 56320 | c & 1023);
    } else if (eb & 1)
      r += String.fromCharCode((c & 31) << 6 | d[i2++] & 63);
    else
      r += String.fromCharCode((c & 15) << 12 | (d[i2++] & 63) << 6 | d[i2++] & 63);
  }
};
function strFromU8(dat, latin1) {
  if (latin1) {
    var r = "";
    for (var i2 = 0; i2 < dat.length; i2 += 16384)
      r += String.fromCharCode.apply(null, dat.subarray(i2, i2 + 16384));
    return r;
  } else if (td) {
    return td.decode(dat);
  } else {
    var _a2 = dutf8(dat), s = _a2.s, r = _a2.r;
    if (r.length)
      err(8);
    return s;
  }
}
var slzh = function(d, b) {
  return b + 30 + b2(d, b + 26) + b2(d, b + 28);
};
var dzs = function(d, u, c) {
  return u ? strFromU8(d) : c ? c(d) : strFromU8(d, true);
};
var rzd = function(e) {
  return new Date((e >> 25) + 1980, (e >> 21 & 15) - 1, e >> 16 & 31, e >> 11 & 31, e >> 5 & 63, (e & 31) << 1);
};
var zh = function(d, b, c) {
  var fnl = b2(d, b + 28), efl = b2(d, b + 30), fn = dzs(d.subarray(b + 46, b + 46 + fnl), b2(d, b + 8) & 2048, c), es = b + 46 + fnl;
  var _a2 = z64hs(d, es, efl, b4(d, b + 20), b4(d, b + 24), b4(d, b + 42)), sc = _a2[0], su = _a2[1], off = _a2[2];
  return [b2(d, b + 10), rzd(b4(d, b + 12)), sc, su, fn, es + efl + b2(d, b + 32), b4(d, b + 38), off];
};
var z64hs = function(d, b, l, sc, su, off) {
  var nsc = sc == 4294967295, nsu = su == 4294967295, noff = off == 4294967295, e = b + l;
  var nf = nsc + nsu + noff;
  if (nf) {
    for (; b + 4 < e; b += 4 + b2(d, b + 2)) {
      if (b2(d, b) == 1) {
        return [
          nsc ? b8(d, b + 4 + 8 * nsu) : sc,
          nsu ? b8(d, b + 4) : su,
          noff ? b8(d, b + 4 + 8 * (nsu + nsc)) : off,
          1
        ];
      }
    }
  }
  return [sc, su, off, 0];
};
function unzipSync(data, opts) {
  var files = /* @__PURE__ */ Object.create(null);
  var l = data.length;
  var e = l - 22;
  for (; b4(data, e) != 101010256; --e) {
    if (e < 0 || l - e > 65558)
      err(13);
  }
  ;
  var c = b2(data, e + 8);
  var o = b4(data, e + 16);
  if (b4(data, e - 20) == 117853008) {
    var ze = b8(data, e - 12);
    if (b4(data, ze) == 101075792) {
      c = b4(data, ze + 32);
      o = b8(data, ze + 48);
    }
  }
  if (!c)
    return files;
  var fltr = opts && opts.filter;
  var fnd = opts && opts.filenameDecoder;
  for (var i2 = 0; i2 < c; ++i2) {
    var _a2 = zh(data, o, fnd), c_1 = _a2[0], mtm = _a2[1], sc = _a2[2], su = _a2[3], fn = _a2[4], no = _a2[5], ea = _a2[6], off = _a2[7], b = slzh(data, off);
    o = no;
    if (o > l || b + sc > l || c_1 == 8 && su > sc * 1032)
      err(13);
    if (!fltr || fltr({
      name: fn,
      compression: c_1,
      mtime: mtm,
      attrs: ea,
      size: sc,
      originalSize: su
    })) {
      if (!c_1)
        files[fn] = slc(data, b, b + sc);
      else if (c_1 == 8)
        files[fn] = inflateSync(data.subarray(b, b + sc), { out: new u8(su) });
      else
        err(14, "unknown compression type " + c_1);
    }
  }
  return files;
}

// src/distance.mjs
function damerauLevenshtein(a, b) {
  const m = a.length;
  const n = b.length;
  if (m === 0) return n;
  if (n === 0) return m;
  if (a === b) return 0;
  const maxDist = m + n;
  const cols = n + 2;
  const d = new Int32Array((m + 2) * cols);
  d[0] = maxDist;
  for (let i2 = 0; i2 <= m; i2++) {
    d[(i2 + 1) * cols] = maxDist;
    d[(i2 + 1) * cols + 1] = i2;
  }
  for (let j = 0; j <= n; j++) {
    d[j + 1] = maxDist;
    d[cols + j + 1] = j;
  }
  const da = /* @__PURE__ */ new Map();
  for (let i2 = 1; i2 <= m; i2++) {
    let db = 0;
    const chA = a[i2 - 1];
    for (let j = 1; j <= n; j++) {
      const chB = b[j - 1];
      const i1 = da.get(chB) ?? 0;
      const j1 = db;
      let cost = 1;
      if (chA === chB) {
        cost = 0;
        db = j;
      }
      const sub = d[i2 * cols + j] + cost;
      const ins = d[(i2 + 1) * cols + j] + 1;
      const del = d[i2 * cols + j + 1] + 1;
      const trans = d[i1 * cols + j1] + (i2 - i1 - 1) + 1 + (j - j1 - 1);
      let best = sub < ins ? sub : ins;
      if (del < best) best = del;
      if (trans < best) best = trans;
      d[(i2 + 1) * cols + j + 1] = best;
    }
    da.set(chA, i2);
  }
  return d[(m + 1) * cols + n + 1];
}
var QWERTY_ROWS = [
  "qwertyuiop",
  "asdfghjkl",
  "zxcvbnm"
];
var KEY_COORDS = /* @__PURE__ */ new Map();
for (let r = 0; r < QWERTY_ROWS.length; r++) {
  const offset = r === 1 ? 0.25 : r === 2 ? 0.75 : 0;
  for (let c = 0; c < QWERTY_ROWS[r].length; c++) {
    KEY_COORDS.set(QWERTY_ROWS[r][c], [r, c + offset]);
  }
}
function areAdjacentKeys(ch1, ch2) {
  if (!ch1 || !ch2 || ch1 === ch2) return false;
  const p1 = KEY_COORDS.get(ch1.toLowerCase());
  const p2 = KEY_COORDS.get(ch2.toLowerCase());
  if (!p1 || !p2) return false;
  const dr = p1[0] - p2[0];
  const dc = p1[1] - p2[1];
  return dr * dr + dc * dc <= 1.65;
}
var VOWELS = /* @__PURE__ */ new Set(["a", "e", "i", "o", "u"]);
function isVowelSwap(ch1, ch2) {
  return VOWELS.has(ch1) && VOWELS.has(ch2) && ch1 !== ch2;
}
function phoneticSkeleton(word) {
  let s = String(word ?? "").toLowerCase();
  if (!s) return "";
  s = s.replace(/ph/g, "f").replace(/ck/g, "k").replace(/qu/g, "kw").replace(/c(?=[eiy])/g, "s").replace(/c/g, "k").replace(/ght/g, "t").replace(/kn|^gn|^wr/g, (m) => m[1]).replace(/([a-z])\1+/g, "$1");
  const first = s[0];
  const rest = s.slice(1).replace(/[aeiouy]+/g, "");
  return first + rest;
}
function analyzeEdit(raw, cand) {
  if (raw === cand) {
    return { dist: 0, kind: "exact", keyAdj: false, vowelSwap: false, sameFirst: true, sameSkeleton: true };
  }
  const lr = raw.length;
  const lc = cand.length;
  const sameFirst = lr > 0 && lc > 0 && raw[0] === cand[0];
  const sameSkeleton = phoneticSkeleton(raw) === phoneticSkeleton(cand);
  if (lr === lc) {
    let diff1 = -1;
    let diff2 = -1;
    let diffs = 0;
    for (let i2 = 0; i2 < lr; i2++) {
      if (raw[i2] !== cand[i2]) {
        diffs++;
        if (diffs === 1) diff1 = i2;
        else if (diffs === 2) diff2 = i2;
        else break;
      }
    }
    if (diffs === 1) {
      const c1 = raw[diff1];
      const c2 = cand[diff1];
      return {
        dist: 1,
        kind: "sub",
        keyAdj: areAdjacentKeys(c1, c2),
        vowelSwap: isVowelSwap(c1, c2),
        sameFirst,
        sameSkeleton
      };
    }
    if (diffs === 2 && diff2 === diff1 + 1 && raw[diff1] === cand[diff2] && raw[diff2] === cand[diff1]) {
      return { dist: 1, kind: "transpose", keyAdj: false, vowelSwap: false, sameFirst, sameSkeleton };
    }
  } else if (lr + 1 === lc) {
    let i2 = 0;
    let j = 0;
    let skippedIdx = -1;
    let ok = true;
    while (i2 < lr && j < lc) {
      if (raw[i2] === cand[j]) {
        i2++;
        j++;
      } else if (skippedIdx === -1) {
        skippedIdx = j;
        j++;
      } else {
        ok = false;
        break;
      }
    }
    if (ok) {
      if (skippedIdx === -1) skippedIdx = lc - 1;
      const ch = cand[skippedIdx];
      const undoubled = skippedIdx > 0 && cand[skippedIdx - 1] === ch || skippedIdx + 1 < lc && cand[skippedIdx + 1] === ch;
      return {
        dist: 1,
        kind: undoubled ? "undoubled" : "ins",
        keyAdj: false,
        vowelSwap: false,
        sameFirst,
        sameSkeleton
      };
    }
  } else if (lr === lc + 1) {
    let i2 = 0;
    let j = 0;
    let skippedIdx = -1;
    let ok = true;
    while (i2 < lr && j < lc) {
      if (raw[i2] === cand[j]) {
        i2++;
        j++;
      } else if (skippedIdx === -1) {
        skippedIdx = i2;
        i2++;
      } else {
        ok = false;
        break;
      }
    }
    if (ok) {
      if (skippedIdx === -1) skippedIdx = lr - 1;
      const ch = raw[skippedIdx];
      const isDoubled = skippedIdx > 0 && raw[skippedIdx - 1] === ch || skippedIdx + 1 < lr && raw[skippedIdx + 1] === ch;
      return {
        dist: 1,
        kind: isDoubled ? "doubled" : "del",
        keyAdj: false,
        vowelSwap: false,
        sameFirst,
        sameSkeleton
      };
    }
  }
  const dist = damerauLevenshtein(raw, cand);
  if (dist === 2) return { dist: 2, kind: "dist2", keyAdj: false, vowelSwap: false, sameFirst, sameSkeleton };
  return { dist, kind: "far", keyAdj: false, vowelSwap: false, sameFirst, sameSkeleton };
}
var PRODUCTIVE_PREFIXES = [
  "re",
  "un",
  "de",
  "non",
  "over",
  "under",
  "sub",
  "mis",
  "out",
  "co",
  "anti",
  "multi",
  "auto",
  "inter",
  "intra",
  "pre",
  "post",
  "counter",
  "cross",
  "super",
  "hyper",
  "ultra",
  "micro",
  "macro",
  "mid",
  "up",
  "down",
  "by"
];
var PRODUCTIVE_SUFFIXES = [
  "less",
  "ness",
  "able",
  "ible",
  "ful",
  "ish",
  "like",
  "wise",
  "up",
  "out",
  "off",
  "back",
  "down",
  "over",
  "shot",
  "field",
  "side",
  "wide",
  "bound"
];
var NON_COMPOUND_STEMS = /* @__PURE__ */ new Set([
  "the",
  "and",
  "for",
  "are",
  "but",
  "not",
  "you",
  "all",
  "any",
  "can",
  "had",
  "her",
  "was",
  "one",
  "our",
  "with",
  "from",
  "into",
  "onto",
  "upon",
  "what",
  "that",
  "this",
  "they",
  "them",
  "then",
  "than",
  "were",
  "have",
  "been",
  "will",
  "your",
  "some",
  "very",
  "when",
  "here",
  "there",
  "where",
  "which",
  "their",
  "about"
]);
function isProductiveMorphology(lowerWord, hasBaseWord) {
  if (!lowerWord || lowerWord.length < 6 || !/^[a-z]+$/.test(lowerWord)) return false;
  if (/([a-z])\1\1/.test(lowerWord)) return false;
  for (let i2 = 0; i2 + 1 < lowerWord.length; i2++) {
    if (lowerWord[i2] === lowerWord[i2 + 1]) {
      const undoubled = lowerWord.slice(0, i2) + lowerWord.slice(i2 + 1);
      if (hasBaseWord(undoubled)) return false;
    }
  }
  for (const pref of PRODUCTIVE_PREFIXES) {
    if (lowerWord.startsWith(pref)) {
      const stem = lowerWord.slice(pref.length);
      const minStem = pref === "de" || pref === "co" || pref === "up" || pref === "by" ? 5 : 4;
      if (stem.length >= minStem && !NON_COMPOUND_STEMS.has(stem) && hasBaseWord(stem)) return true;
      if (stem.length >= 5 && stem.endsWith("s") && !stem.endsWith("ss") && !NON_COMPOUND_STEMS.has(stem.slice(0, -1)) && hasBaseWord(stem.slice(0, -1))) return true;
    }
  }
  const DERIVATIONAL_SUFFIXES = /* @__PURE__ */ new Set(["less", "ness", "able", "ible", "ful", "ish", "like", "wise"]);
  for (const suf of PRODUCTIVE_SUFFIXES) {
    if (lowerWord.endsWith(suf)) {
      const stem = lowerWord.slice(0, -suf.length);
      const minStem = DERIVATIONAL_SUFFIXES.has(suf) ? 3 : 4;
      if (stem.length >= minStem && !NON_COMPOUND_STEMS.has(stem) && hasBaseWord(stem)) return true;
      if ((suf === "less" || suf === "ness" || suf === "ful") && stem.length >= 4 && stem.endsWith("i") && hasBaseWord(stem.slice(0, -1) + "y")) return true;
    }
  }
  return false;
}

// src/vocab-core.mjs
var PURE_WORD_RE = /^(?=.*[a-z])[a-z0-9]+(?:['-][a-z0-9]+)*$/;
var VALID_SHORT_ENGLISH_WORDS = /* @__PURE__ */ new Set([
  "a",
  "i",
  "am",
  "an",
  "as",
  "at",
  "be",
  "by",
  "do",
  "go",
  "he",
  "hi",
  "if",
  "in",
  "is",
  "it",
  "me",
  "my",
  "no",
  "of",
  "oh",
  "ok",
  "on",
  "or",
  "so",
  "to",
  "up",
  "us",
  "we",
  "px",
  "pt",
  "cm",
  "mm",
  "em",
  "id"
]);
var ATTESTED_INFORMAL_WORDS = /* @__PURE__ */ new Set([
  "thx",
  "nvm",
  "pls",
  "plz",
  "ty",
  "tbh",
  "fyi",
  "imo",
  "imho",
  "ok",
  "okay",
  "yep",
  "nope",
  "yup",
  "yall",
  "mr",
  "mrs",
  "ms",
  "dr",
  "st",
  "jr",
  "sr",
  "prof",
  "inc",
  "co",
  "corp",
  "ltd",
  "vs",
  "etc",
  "deco",
  "para",
  "calibri",
  "arial",
  "helvetica",
  "verdana",
  "tahoma",
  "georgia",
  "roboto",
  "monospace",
  "serif",
  "sans",
  "svg",
  "png",
  "jpg",
  "jpeg",
  "pdf",
  "csv",
  "json",
  "xml",
  "html",
  "css",
  "api",
  "url",
  "id",
  "ids",
  "xaxis",
  "yaxis",
  "textbox",
  "textboxes",
  "treemap",
  "heatmap",
  "sparkline",
  "flowchart",
  "wireframe",
  "roundtrip"
]);
function normWord(raw) {
  return String(raw ?? "").trim().toLowerCase().replace(/\u2019/g, "'");
}
function isAllowedWordToken(s) {
  if (!PURE_WORD_RE.test(s)) return false;
  if (/^[a-z]{1,2}$/.test(s) && !VALID_SHORT_ENGLISH_WORDS.has(s)) return false;
  return true;
}
function addEntryWords(entry, wordSet, phraseSet) {
  if (typeof entry === "string" && /^[a-z]+$/.test(entry)) {
    if (entry.length > 2 || VALID_SHORT_ENGLISH_WORDS.has(entry)) wordSet.add(entry);
    return;
  }
  const s = normWord(entry);
  if (!s) return;
  if (!s.includes(" ") && !s.includes("_")) {
    if (isAllowedWordToken(s)) wordSet.add(s);
    return;
  }
  const normalizedSpaces = s.replace(/_/g, " ").replace(/\s+/g, " ").trim();
  if (normalizedSpaces.includes(" ")) {
    phraseSet.add(normalizedSpaces);
    for (const part of normalizedSpaces.split(" ")) {
      if (isAllowedWordToken(part)) wordSet.add(part);
    }
  } else if (isAllowedWordToken(normalizedSpaces)) {
    wordSet.add(normalizedSpaces);
  }
}
function generateDeletes1(word, out) {
  const len = word.length;
  for (let i2 = 0; i2 < len; i2++) {
    out.push(word.slice(0, i2) + word.slice(i2 + 1));
  }
}
function generateDeletes2(word, out) {
  const len = word.length;
  for (let i2 = 0; i2 < len; i2++) {
    const d1 = word.slice(0, i2) + word.slice(i2 + 1);
    out.push(d1);
    const l1 = d1.length;
    if (l1 >= 2) {
      for (let j = i2; j < l1; j++) {
        out.push(d1.slice(0, j) + d1.slice(j + 1));
      }
    }
  }
}
var KIND_PRIORITY = {
  exact: 0,
  transpose: 1,
  doubled: 2,
  undoubled: 2,
  ins: 3,
  del: 4,
  sub: 5,
  dist2: 6,
  far: 7
};
function parseEnglishResources({ dictionary = "", frequency = "", bigrams = "" } = {}) {
  const dictWords = /* @__PURE__ */ new Set();
  const lowercaseWords = /* @__PURE__ */ new Set();
  const titleOnlyWords = /* @__PURE__ */ new Set();
  if (dictionary) {
    for (const raw of dictionary.split(/\r?\n/)) {
      const trimmed = raw.trim();
      if (!trimmed) continue;
      const lw = normWord(trimmed);
      if (/^[a-z]{1,2}$/.test(lw) && !VALID_SHORT_ENGLISH_WORDS.has(lw)) continue;
      dictWords.add(lw);
      if (trimmed === lw) lowercaseWords.add(lw);
      else titleOnlyWords.add(lw);
    }
  }
  const frequencies = /* @__PURE__ */ new Map();
  let totalFreq = 0;
  if (frequency) {
    for (const line of frequency.split(/\r?\n/)) {
      if (!line) continue;
      const sp = line.indexOf(" ");
      if (sp <= 0) continue;
      const w = line.slice(0, sp).trim().toLowerCase();
      const c = Number(line.slice(sp + 1).trim());
      if (w && Number.isFinite(c) && c > 0) {
        frequencies.set(w, c);
        totalFreq += c;
      }
    }
  }
  const generalBigrams = /* @__PURE__ */ new Map();
  if (bigrams) {
    for (const line of bigrams.split(/\r?\n/)) {
      if (!line) continue;
      const tab = line.indexOf("	");
      if (tab <= 0) continue;
      const pair = line.slice(0, tab);
      const c0 = pair.charCodeAt(0);
      if (c0 < 97 || c0 > 122) continue;
      if (!/^[a-z]+ [a-z]+$/.test(pair)) continue;
      const cnt = Number(line.slice(tab + 1));
      if (cnt > 0) {
        const scaled = Math.max(2, Math.round(Math.pow(cnt / 5e4, 0.52) * 3.5));
        generalBigrams.set(pair, scaled);
      }
    }
  }
  return { dictWords, lowercaseWords, titleOnlyWords, frequencies, totalFreq, generalBigrams, context: null };
}
function buildSpellVocab({
  words = [],
  domainWords = [],
  properDomainWords = [],
  highFreqWords = [],
  phrases = [],
  exactOnlyWords = [],
  knownMisspellings = /* @__PURE__ */ new Map(),
  frequencies = /* @__PURE__ */ new Map(),
  generalBigrams = /* @__PURE__ */ new Map(),
  context = null,
  includeInformal = true
} = {}) {
  const t0 = performance.now();
  const wordSet = /* @__PURE__ */ new Set();
  const domainSet = /* @__PURE__ */ new Set();
  const properDomainSet = /* @__PURE__ */ new Set();
  const highFreqSet = /* @__PURE__ */ new Set();
  const phraseSet = /* @__PURE__ */ new Set();
  const bigramSet = /* @__PURE__ */ new Set();
  const exactOnlySet = /* @__PURE__ */ new Set();
  const misspellingMap = /* @__PURE__ */ new Map();
  for (const w of words) addEntryWords(w, wordSet, phraseSet);
  for (const dw of domainWords) {
    const s = normWord(dw);
    if (!s) continue;
    if (s.includes(" ") || s.includes("_")) {
      addEntryWords(s, wordSet, phraseSet);
      for (const p of s.replace(/_/g, " ").split(/\s+/)) {
        if (isAllowedWordToken(p)) domainSet.add(p);
      }
    } else if (isAllowedWordToken(s)) {
      wordSet.add(s);
      domainSet.add(s);
    }
  }
  for (const pw of properDomainWords) {
    const s = normWord(pw);
    if (s && isAllowedWordToken(s)) properDomainSet.add(s);
  }
  for (const hw of highFreqWords) {
    const s = normWord(hw);
    if (!s) continue;
    if (s.includes(" ")) {
      addEntryWords(s, wordSet, phraseSet);
    } else if (isAllowedWordToken(s)) {
      highFreqSet.add(s);
      wordSet.add(s);
    }
  }
  for (const [w, cnt] of frequencies) {
    if (cnt >= 25e3 && isAllowedWordToken(w)) {
      highFreqSet.add(w);
    }
  }
  for (const p of phrases) {
    const s = normWord(p).replace(/_/g, " ").replace(/\s+/g, " ").trim();
    if (!s) continue;
    if (s.includes(" ")) {
      phraseSet.add(s);
      for (const part of s.split(" ")) {
        if (isAllowedWordToken(part)) wordSet.add(part);
      }
    } else if (isAllowedWordToken(s)) {
      wordSet.add(s);
    }
  }
  for (const ex of exactOnlyWords) {
    const s = normWord(ex);
    if (!s || !isAllowedWordToken(s) || wordSet.has(s)) continue;
    if (s.length <= 4 && !ATTESTED_INFORMAL_WORDS.has(s)) {
      let glued = false;
      for (let k = 1; k < s.length; k++) {
        if (VALID_SHORT_ENGLISH_WORDS.has(s.slice(0, k)) && VALID_SHORT_ENGLISH_WORDS.has(s.slice(k))) {
          glued = true;
          break;
        }
      }
      if (glued) continue;
    }
    exactOnlySet.add(s);
  }
  if (includeInformal) {
    for (const inf of ATTESTED_INFORMAL_WORDS) {
      if (!wordSet.has(inf)) exactOnlySet.add(inf);
    }
  }
  function isDominatedByDictWord(s) {
    if (/([a-z])\1\1/.test(s)) return true;
    for (let i2 = 0; i2 <= s.length; i2++) {
      if (i2 < s.length) {
        const del1 = s.slice(0, i2) + s.slice(i2 + 1);
        if (wordSet.has(del1) && ((frequencies.get(del1) ?? 0) >= 800 || domainSet.has(del1))) return true;
      }
      if (i2 + 1 < s.length && s[i2] !== s[i2 + 1]) {
        const tr = s.slice(0, i2) + s[i2 + 1] + s[i2] + s.slice(i2 + 2);
        if (wordSet.has(tr)) return true;
      }
      for (let cc = 97; cc <= 122; cc++) {
        const ch = String.fromCharCode(cc);
        const ins1 = s.slice(0, i2) + ch + s.slice(i2);
        if (wordSet.has(ins1) && ((frequencies.get(ins1) ?? 0) >= 800 || domainSet.has(ins1))) return true;
        if (i2 < s.length && ch !== s[i2]) {
          const sub1 = s.slice(0, i2) + ch + s.slice(i2 + 1);
          if (wordSet.has(sub1) && (frequencies.get(sub1) ?? 0) >= 2500) return true;
        }
      }
    }
    return false;
  }
  if (context?.protectedWords) {
    for (const pw of context.protectedWords) {
      const s = normWord(pw);
      if (!s || wordSet.has(s)) continue;
      if (!isDominatedByDictWord(s)) exactOnlySet.add(s);
    }
  }
  for (const [w, cnt] of frequencies) {
    if (cnt >= 350 && w.length >= 5 && /^[a-z]+$/.test(w) && !wordSet.has(w) && !exactOnlySet.has(w) && !misspellingMap.has(w)) {
      if (!isDominatedByDictWord(w)) exactOnlySet.add(w);
    }
  }
  if (knownMisspellings) {
    const iter = knownMisspellings instanceof Map ? knownMisspellings.entries() : Object.entries(knownMisspellings);
    for (const [wrong, right] of iter) {
      const w = normWord(wrong);
      const r = normWord(right);
      if (w && r && w !== r) {
        misspellingMap.set(w, r);
        if (!r.includes(" ")) wordSet.add(r);
      }
    }
  }
  for (const ph of phraseSet) {
    const parts = ph.split(" ");
    for (let i2 = 0; i2 + 1 < parts.length; i2++) {
      if (parts[i2] && parts[i2 + 1]) {
        bigramSet.add(`${parts[i2]}\0${parts[i2 + 1]}`);
      }
    }
  }
  const PREFIX_LEN = 7;
  const deletes = /* @__PURE__ */ new Map();
  const skeletons = /* @__PURE__ */ new Map();
  function addDelete(del, w) {
    if (!del) return;
    let arr = deletes.get(del);
    if (!arr) {
      deletes.set(del, [w]);
    } else if (arr[arr.length - 1] !== w) {
      arr.push(w);
    }
  }
  for (const w of wordSet) {
    const len = w.length;
    if (len < 2) continue;
    if (len >= 4 && /^[a-z]+$/.test(w) && (domainSet.has(w) || (frequencies.get(w) ?? 0) >= 50)) {
      const sk = phoneticSkeleton(w);
      if (sk.length >= 2) {
        let sArr = skeletons.get(sk);
        if (!sArr) skeletons.set(sk, [w]);
        else if (sArr.length < 24) sArr.push(w);
      }
    }
    const keySource = len > PREFIX_LEN ? w.slice(0, PREFIX_LEN) : w;
    if (len > PREFIX_LEN) addDelete(keySource, w);
    const kLen = keySource.length;
    if (kLen >= 4) {
      for (let i2 = 0; i2 < kLen; i2++) {
        const d1 = keySource.slice(0, i2) + keySource.slice(i2 + 1);
        addDelete(d1, w);
        const l1 = d1.length;
        if (l1 >= 2) {
          for (let j = i2; j < l1; j++) {
            addDelete(d1.slice(0, j) + d1.slice(j + 1), w);
          }
        }
      }
    } else {
      for (let i2 = 0; i2 < kLen; i2++) {
        addDelete(keySource.slice(0, i2) + keySource.slice(i2 + 1), w);
      }
    }
  }
  const buildMs = performance.now() - t0;
  function hasWord(w) {
    const q = normWord(w);
    return wordSet.has(q);
  }
  function isKnownOrExact(w) {
    const q = normWord(w);
    if (wordSet.has(q) || exactOnlySet.has(q)) return true;
    return isProductiveMorphology(q, (stem) => wordSet.has(stem));
  }
  function isDomainWord(w) {
    return domainSet.has(normWord(w));
  }
  function isProperDomainWord(w) {
    return properDomainSet.has(normWord(w));
  }
  function isHighFreq(w) {
    return highFreqSet.has(normWord(w));
  }
  function getFrequency(w) {
    return frequencies.get(normWord(w)) ?? 0;
  }
  function hasBigram(w1, w2) {
    const a = normWord(w1);
    const b = normWord(w2);
    const key = `${a} ${b}`;
    if (bigramSet.has(`${a}\0${b}`)) return true;
    if ((generalBigrams.get(key) ?? 0) >= 3) return true;
    if (context?.allPairs && (context.allPairs[key] ?? 0) >= 3) return true;
    if (context?.pairs && (context.pairs[key] ?? 0) >= 3) return true;
    return false;
  }
  function getBigramCount(w1, w2) {
    const a = normWord(w1);
    const b = normWord(w2);
    const key = `${a} ${b}`;
    const c1 = context?.allPairs?.[key] ?? 0;
    const c2 = context?.pairs?.[key] ?? 0;
    const gBg = generalBigrams.get(key) ?? 0;
    const kbBonus = bigramSet.has(`${a}\0${b}`) ? 15 : 0;
    return Math.max(c1, c2, gBg) + kbBonus;
  }
  function getTrigramCount(w1, w2, w3) {
    if (!w1 || !w2 || !w3 || !context?.triples) return 0;
    return context.triples[`${normWord(w1)} ${normWord(w2)} ${normWord(w3)}`] ?? 0;
  }
  function lookup(rawQuery, { maxDist = 2, includePhonetic = true } = {}) {
    const q = normWord(rawQuery);
    if (!q) return [];
    const directFix = misspellingMap.get(q);
    const candSet = /* @__PURE__ */ new Set();
    if (directFix && !directFix.includes(" ")) candSet.add(directFix);
    if (wordSet.has(q) && maxDist === 0) {
      return [{
        word: q,
        dist: 0,
        kind: "exact",
        keyAdj: false,
        vowelSwap: false,
        sameFirst: true,
        sameSkeleton: true,
        isHighFreq: highFreqSet.has(q),
        isDomain: domainSet.has(q),
        freq: frequencies.get(q) ?? 0
      }];
    }
    const cappedDist = Math.min(2, Math.max(1, maxDist));
    const qSource = q.length > PREFIX_LEN ? q.slice(0, PREFIX_LEN) : q;
    const directHits = deletes.get(qSource);
    if (directHits) {
      for (let i2 = 0; i2 < directHits.length; i2++) candSet.add(directHits[i2]);
    }
    if (qSource !== q && wordSet.has(qSource)) candSet.add(qSource);
    const qDeletes = [];
    if (cappedDist >= 2 && qSource.length >= 3) {
      generateDeletes2(qSource, qDeletes);
    } else if (qSource.length >= 2) {
      generateDeletes1(qSource, qDeletes);
    }
    for (let i2 = 0; i2 < qDeletes.length; i2++) {
      const del = qDeletes[i2];
      if (!del) continue;
      if (wordSet.has(del)) candSet.add(del);
      const hits = deletes.get(del);
      if (hits) {
        for (let j = 0; j < hits.length; j++) candSet.add(hits[j]);
      }
    }
    if (includePhonetic && q.length >= 5 && /^[a-z]+$/.test(q)) {
      const sk = phoneticSkeleton(q);
      const skHits = skeletons.get(sk);
      if (skHits) {
        for (let i2 = 0; i2 < skHits.length; i2++) candSet.add(skHits[i2]);
      }
    }
    const results = [];
    for (const cand of candSet) {
      if (cand === q) continue;
      const lenDiff = Math.abs(cand.length - q.length);
      const isDirectKnown = cand === directFix;
      if (!isDirectKnown && lenDiff > cappedDist) continue;
      const info = analyzeEdit(q, cand);
      const allowPhonetic2 = includePhonetic && info.sameSkeleton && info.dist <= 2 && q.length >= 5;
      if (isDirectKnown || info.dist <= cappedDist || allowPhonetic2) {
        results.push({
          word: cand,
          dist: isDirectKnown ? Math.min(1, info.dist) : info.dist,
          kind: isDirectKnown ? "transpose" : info.kind,
          keyAdj: info.keyAdj,
          vowelSwap: info.vowelSwap,
          sameFirst: info.sameFirst,
          sameSkeleton: info.sameSkeleton,
          isHighFreq: highFreqSet.has(cand),
          isDomain: domainSet.has(cand),
          freq: frequencies.get(cand) ?? 0
        });
      }
    }
    results.sort((a, b) => {
      if (a.dist !== b.dist) return a.dist - b.dist;
      const ka = KIND_PRIORITY[a.kind] ?? 9;
      const kb = KIND_PRIORITY[b.kind] ?? 9;
      if (ka !== kb) return ka - kb;
      if (a.isDomain !== b.isDomain && a.freq < 5e3 && b.freq < 5e3) return a.isDomain ? -1 : 1;
      if (a.isHighFreq !== b.isHighFreq) return a.isHighFreq ? -1 : 1;
      if (a.freq !== b.freq) return b.freq - a.freq;
      return a.word < b.word ? -1 : a.word > b.word ? 1 : 0;
    });
    return results;
  }
  return {
    wordSet,
    domainSet,
    properDomainSet,
    highFreqSet,
    exactOnlySet,
    phraseSet,
    bigramSet,
    misspellingMap,
    frequencies,
    context,
    deletes,
    skeletons,
    maxEditDistance: 2,
    stats: {
      wordCount: wordSet.size,
      domainCount: domainSet.size,
      highFreqCount: highFreqSet.size,
      phraseCount: phraseSet.size,
      deleteKeyCount: deletes.size,
      buildMs
    },
    hasWord,
    isKnownOrExact,
    isDomainWord,
    isProperDomainWord,
    isHighFreq,
    getFrequency,
    hasBigram,
    getBigramCount,
    getTrigramCount,
    lookup
  };
}

// src/world-vocab-core.mjs
function buildWorldVocabFromResources(kbLex, eng, {
  includeEnglishDict = true,
  useContext = true,
  extraWords = []
} = {}) {
  const words = new Set(kbLex.domainWords);
  if (includeEnglishDict) {
    for (const w of eng.lowercaseWords) words.add(w);
  }
  for (const ew of extraWords) words.add(normWord(ew));
  const exactOnlyWords = new Set(kbLex.exactOnlyWords);
  if (includeEnglishDict) {
    for (const tw of eng.titleOnlyWords) {
      if (!words.has(tw)) exactOnlyWords.add(tw);
    }
  }
  return buildSpellVocab({
    words,
    domainWords: kbLex.domainWords,
    properDomainWords: kbLex.properDomainWords,
    highFreqWords: kbLex.highFreqWords,
    phrases: kbLex.phrases,
    exactOnlyWords,
    knownMisspellings: kbLex.knownMisspellings,
    frequencies: eng.frequencies,
    generalBigrams: useContext ? eng.generalBigrams : /* @__PURE__ */ new Map(),
    context: useContext ? eng.context : null
  });
}

// src/tokenize.mjs
var TZ_PATH_RE = /^[A-Z][A-Za-z_]+\/[A-Za-z_]+(?:\/[A-Za-z_]+)?$/;
var TZ_ABBR_RE = /^(?:UTC|GMT|EST|EDT|CST|CDT|MST|MDT|PST|PDT|CET|CEST|EET|EEST|BST|IST|JST)$/;
var CODE_RE = /^[$@]?(?:[a-zA-Z]{1,2}\d+|\d+[a-zA-Z]{1,2}|[A-Za-z]+\d+[A-Za-z0-9]*)$/;
var NAME_INTRO_WORDS = /* @__PURE__ */ new Set(["called", "named", "titled", "labelled", "labeled", "name", "id"]);
var CALENDAR_PROPER_WORDS = /* @__PURE__ */ new Set([
  "january",
  "february",
  "march",
  "april",
  "may",
  "june",
  "july",
  "august",
  "september",
  "october",
  "november",
  "december",
  "monday",
  "tuesday",
  "wednesday",
  "thursday",
  "friday",
  "saturday",
  "sunday"
]);
var SENTENCE_END_PUNCT = /* @__PURE__ */ new Set([".", "!", "?", ";", "\n"]);
var TOKEN_PATTERNS = [
  { kind: "url", re: /(?:https?:\/\/|www\.)[^\s<>]+/iy },
  { kind: "email", re: /[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/y },
  { kind: "quote", re: /"(?:[^"\\]|\\.)*"|“[^”]*”/y },
  { kind: "date", re: /\d{4}-\d{2}-\d{2}(?:T\d{2}:\d{2}(?::\d{2})?(?:Z|[+-]\d{2}:\d{2})?)?(?![A-Za-z0-9_])/y },
  { kind: "time", re: /\d{1,2}:\d{2}(?::\d{2})?(?:\s?(?:am|pm))?(?![A-Za-z0-9_])|\d{1,2}(?:am|pm)(?![A-Za-z0-9_])/iy },
  { kind: "entity", re: /[A-Z][A-Za-z_]+\/[A-Za-z_]+(?:\/[A-Za-z_]+)?(?![A-Za-z0-9_])/y },
  { kind: "coord", re: /-?(?:\d+(?:\.\d+)?|\.\d+)[,]-?(?:\d+(?:\.\d+)?|\.\d+)(?![A-Za-z0-9_])/y },
  { kind: "number", re: /[+-]?(?:\d+(?:\.\d+)?|\.\d+)(?:st|nd|rd|th|%|px|pt|em|cm|mm|in)?(?![A-Za-z0-9_])/iy },
  { kind: "ident", re: /[$@]?[A-Za-z0-9]*_[A-Za-z0-9_]+/y },
  { kind: "code", re: /[$@]?(?:[A-Za-z]{1,2}\d+[A-Za-z0-9]*|\d+[A-Za-z]{1,2}[A-Za-z0-9]*)(?![A-Za-z0-9_])/y },
  // Stray QWERTY bracket/backslash slip directly attached to an alphabetic word (e.g. "[please", "table]") when unbalanced in text
  { kind: "word", re: /[\p{L}\p{M}]+(?:['\u2019-][\p{L}\p{M}]+)*['\u2019]?/uy }
];
function preserveCase(rawToken, cleanWord) {
  if (!rawToken || !cleanWord) return cleanWord;
  if (rawToken.length >= 2 && rawToken === rawToken.toUpperCase() && /[A-Z]/.test(rawToken)) {
    return cleanWord.toUpperCase();
  }
  if (/^[A-Z]/.test(rawToken)) {
    return cleanWord[0].toUpperCase() + cleanWord.slice(1);
  }
  return cleanWord;
}
function segmentText(text, vocab) {
  const src = String(text ?? "");
  const hasBalancedSquare = (src.match(/\[/g)?.length ?? 0) > 0 && (src.match(/\[/g)?.length ?? 0) === (src.match(/\]/g)?.length ?? 0);
  const segments = [];
  let pos = 0;
  let pendingWs = "";
  let atSentenceStart = true;
  while (pos < src.length) {
    if (/\s/.test(src[pos])) {
      const wsStart = pos;
      while (pos < src.length && /\s/.test(src[pos])) pos++;
      const ws = src.slice(wsStart, pos);
      pendingWs += ws;
      if (ws.includes("\n")) atSentenceStart = true;
      continue;
    }
    let matched = null;
    if (!hasBalancedSquare && (src[pos] === "[" || src[pos] === "]" || src[pos] === "\\") && pos + 1 < src.length && /[A-Za-z]/.test(src[pos + 1])) {
      const wRe = /[[\]\\][A-Za-z]{2,}/y;
      wRe.lastIndex = pos;
      const bm = wRe.exec(src);
      if (bm) {
        matched = { kind: "stray_key_word", raw: bm[0], start: pos, end: pos + bm[0].length };
      }
    }
    if (!matched) {
      for (const spec of TOKEN_PATTERNS) {
        if (spec.kind === "number" && (src[pos] === "-" || src[pos] === "+") && pos > 0 && /[A-Za-z0-9_]/.test(src[pos - 1])) {
          continue;
        }
        spec.re.lastIndex = pos;
        const m = spec.re.exec(src);
        if (m) {
          let mRaw = m[0];
          if (spec.kind === "word" && /['\u2019]$/.test(mRaw)) {
            const stem = mRaw.slice(0, -1).toLowerCase();
            if (!stem.endsWith("s") && !vocab?.misspellingMap?.has(stem)) {
              mRaw = mRaw.slice(0, -1);
            }
          }
          if (spec.kind === "word" && !hasBalancedSquare && pos + mRaw.length < src.length && (src[pos + mRaw.length] === "]" || src[pos + mRaw.length] === "[" || src[pos + mRaw.length] === "\\")) {
            const nextCh = src[pos + mRaw.length + 1];
            if (!nextCh || /\s|[.,;!?]/.test(nextCh)) {
              matched = { kind: "stray_key_word", raw: mRaw + src[pos + mRaw.length], start: pos, end: pos + mRaw.length + 1 };
              break;
            }
          }
          matched = { kind: spec.kind, raw: mRaw, start: pos, end: pos + mRaw.length };
          break;
        }
      }
    }
    if (!matched) {
      const cp = src.codePointAt(pos);
      const step = cp > 65535 ? 2 : 1;
      matched = { kind: "punct", raw: src.slice(pos, pos + step), start: pos, end: pos + step };
    }
    const raw = matched.raw;
    const isStrayKeyWord = matched.kind === "stray_key_word";
    const strippedRaw = isStrayKeyWord ? raw.replace(/^[[\]\\]+|[[\]\\]+$/g, "") : raw;
    const lower = (isStrayKeyWord ? strippedRaw : raw).toLowerCase().replace(/\u2019/g, "'").replace(/(?<!s)'$/, "");
    const isWord = matched.kind === "word" || isStrayKeyWord;
    const isAsciiAlpha = isWord && (isStrayKeyWord || /^[a-zA-Z]+(?:['-][a-zA-Z]+)*'?$/.test(raw));
    let isProtected = !isWord || !isAsciiAlpha;
    let shiftHoldTypo = isStrayKeyWord || isWord && /(?<!s)['\u2019]$/.test(raw);
    if (isWord && isAsciiAlpha && !isStrayKeyWord) {
      const startsUpper = /^[A-Z]/.test(raw);
      shiftHoldTypo = /^[A-Z]{2}[a-z]{2,}(?:['-][a-z]+)*$/.test(raw);
      const hasInnerUpper = !shiftHoldTypo && (/[a-z][A-Z]/.test(raw) || /^[A-Z]{2,}/.test(raw));
      const prevSeg = segments[segments.length - 1];
      const prevWordSeg = [...segments].reverse().find((s) => s.isWord || s.kind === "PUNCT");
      const afterNameIntro = prevWordSeg && prevWordSeg.isWord && NAME_INTRO_WORDS.has(prevWordSeg.lower);
      const isSeparatedContractionSuffix = prevSeg && prevSeg.text === "'" && pendingWs === "" && /^(?:s|t|re|ve|ll|d|m)$/.test(lower);
      const isSeparatedOrdinalSuffix = prevSeg && prevSeg.kind === "NUMBER" && /^\d+$/.test(prevSeg.text) && /^(?:st|nd|rd|th)$/.test(lower);
      if (hasInnerUpper || TZ_ABBR_RE.test(raw) || TZ_PATH_RE.test(raw) || CODE_RE.test(raw) || isSeparatedContractionSuffix || isSeparatedOrdinalSuffix) {
        isProtected = true;
      } else if (afterNameIntro && (startsUpper || !vocab?.hasWord(lower))) {
        isProtected = true;
      } else if (startsUpper && !atSentenceStart && !shiftHoldTypo) {
        const d1Hits = !vocab?.isKnownOrExact(lower) ? vocab?.lookup(lower, { maxDist: 1, includePhonetic: false }) ?? [] : [];
        const hasObviousDouble = /([a-z])\1/i.test(raw) && d1Hits.some((h) => h.kind === "doubled" && h.freq >= 500);
        const isCalendarTypo = d1Hits.some((h) => CALENDAR_PROPER_WORDS.has(h.word));
        const isProperDomainTypo = lower.length >= 4 && d1Hits.some(
          (h) => vocab?.isProperDomainWord?.(h.word) && (h.kind === "transpose" || h.kind === "doubled" || h.kind === "undoubled" || h.sameFirst && (h.kind === "ins" || h.kind === "del"))
        );
        const isKnownMisspelling = vocab?.misspellingMap?.has(lower);
        let isSpacebarGluedProper = false;
        if (vocab && !vocab.isKnownOrExact(lower) && lower.length >= 6 && /^[a-z]+$/.test(lower)) {
          for (let k = 3; k <= lower.length - 2; k++) {
            if ("vbnmc".includes(lower[k])) {
              const lp = lower.slice(0, k);
              const rp = lower.slice(k + 1);
              if (vocab.isKnownOrExact(lp) && vocab.isHighFreq(rp)) {
                isSpacebarGluedProper = true;
                break;
              }
            }
          }
        }
        if (!hasObviousDouble && !isCalendarTypo && !isProperDomainTypo && !isKnownMisspelling && !isSpacebarGluedProper) {
          isProtected = true;
        }
      } else if (vocab && !vocab.hasWord(lower) && vocab.isKnownOrExact(lower)) {
        isProtected = true;
      }
    }
    let inVocab = false;
    if (isWord && !isProtected && vocab) {
      if (vocab.misspellingMap?.has(lower)) {
        inVocab = false;
      } else {
        inVocab = vocab.hasWord(lower);
        if (!inVocab && lower.includes("-")) {
          const parts = lower.split("-").filter(Boolean);
          if (parts.length >= 2 && parts.every((p) => vocab.hasWord(p))) inVocab = true;
        }
        if (!inVocab && lower.includes("'")) {
          const apoIdx = lower.indexOf("'");
          const stem = lower.slice(0, apoIdx);
          const suf = lower.slice(apoIdx);
          if (vocab.hasWord(stem) && ["'s", "'d", "'ll", "'re", "'ve", "'m", "s'"].includes(suf)) {
            inVocab = true;
          }
        }
      }
    }
    const seg = {
      index: segments.length,
      text: raw,
      lower,
      start: matched.start,
      end: matched.end,
      leadingWs: pendingWs,
      kind: isWord ? "WORD" : matched.kind.toUpperCase(),
      isWord,
      protected: isProtected,
      inVocab,
      isOov: isWord && !isProtected && !inVocab,
      shiftHoldTypo,
      capitalize: isWord && !isProtected && /^[A-Z]/.test(strippedRaw),
      atSentenceStart
    };
    segments.push(seg);
    pendingWs = "";
    pos = matched.end;
    if (matched.kind === "punct" && SENTENCE_END_PUNCT.has(raw)) {
      if (raw !== "." || pos >= src.length || /\s/.test(src[pos])) {
        atSentenceStart = true;
      }
    } else if (isWord || matched.kind === "quote" || matched.kind === "number" || matched.kind === "code") {
      atSentenceStart = false;
    }
  }
  for (let i2 = 0; i2 + 1 < segments.length; i2++) {
    const cur = segments[i2];
    const nxt = segments[i2 + 1];
    if (cur.atSentenceStart && cur.isWord && !cur.protected && !cur.inVocab && !cur.shiftHoldTypo && /^[A-Z][a-z]{2,}$/.test(cur.text) && nxt.isWord && nxt.leadingWs === " " && /^[A-Z][a-z]{2,}$/.test(nxt.text) && !vocab?.misspellingMap?.has(cur.lower)) {
      let splitsIntoCommonWords = false;
      if (vocab && cur.lower.length >= 5) {
        for (let k = 2; k <= cur.lower.length - 3; k++) {
          const lp = cur.lower.slice(0, k);
          const rp = cur.lower.slice(k);
          if (vocab.hasWord(lp) && vocab.hasWord(rp) && (vocab.getFrequency(lp) >= 1e3 || vocab.getFrequency(rp) >= 1e3)) {
            splitsIntoCommonWords = true;
            break;
          }
        }
      }
      if (!splitsIntoCommonWords) {
        cur.protected = true;
        cur.isOov = false;
        cur.capitalize = false;
      }
    }
  }
  return { segments, trailingWs: pendingWs };
}

// src/strategies/naive-core.mjs
function createNaiveChecker({ vocab, minOdds = 1.5 }) {
  function scoreCandidate(hit) {
    const freqPrior = hit.freq + 1;
    let editWeight = 1;
    if (hit.dist === 1) {
      if (hit.kind === "transpose" || hit.kind === "doubled" || hit.kind === "undoubled") {
        editWeight = 4;
      } else if (hit.keyAdj || hit.vowelSwap) {
        editWeight = 2;
      } else {
        editWeight = 1;
      }
    } else {
      editWeight = 0.04;
    }
    return freqPrior * editWeight;
  }
  async function check(text, { topK = 1 } = {}) {
    const t0 = performance.now();
    const rawText = String(text ?? "");
    const { segments, trailingWs } = segmentText(rawText, vocab);
    let cleanText = "";
    const tokens = [];
    const corrections = [];
    let changed = false;
    for (const seg of segments) {
      if (seg.protected || seg.inVocab || !seg.isWord || seg.lower.length < 3 || !/^[a-z]+$/.test(seg.lower)) {
        cleanText += seg.leadingWs + seg.text;
        tokens.push({
          text: seg.text,
          rawText: seg.text,
          rawStart: seg.start,
          rawEnd: seg.end,
          op: seg.kind === "PUNCT" ? "punct" : seg.protected ? "pass_through" : "keep",
          editCost: 0
        });
        continue;
      }
      let hits = vocab.lookup(seg.lower, { maxDist: 1, includePhonetic: false });
      if (hits.length === 0 && seg.lower.length >= 4) {
        hits = vocab.lookup(seg.lower, { maxDist: 2, includePhonetic: false });
      }
      if (hits.length === 0) {
        cleanText += seg.leadingWs + seg.text;
        tokens.push({
          text: seg.text,
          rawText: seg.text,
          rawStart: seg.start,
          rawEnd: seg.end,
          op: "raw_unknown",
          editCost: 0
        });
        continue;
      }
      const scored = hits.map((h) => ({ ...h, score: scoreCandidate(h) })).sort((a, b) => b.score - a.score);
      const best = scored[0];
      const second = scored[1];
      const ratio = second ? best.score / Math.max(1e-9, second.score) : 10;
      if (segments.length > 1 && ratio < minOdds && best.freq < 50) {
        cleanText += seg.leadingWs + seg.text;
        tokens.push({
          text: seg.text,
          rawText: seg.text,
          rawStart: seg.start,
          rawEnd: seg.end,
          op: "ambiguous_keep",
          editCost: 0
        });
        continue;
      }
      const replacement = preserveCase(seg.text, best.word);
      cleanText += seg.leadingWs + replacement;
      if (replacement !== seg.text) {
        changed = true;
        corrections.push({
          original: seg.text,
          replacement,
          start: seg.start,
          end: seg.end,
          candidates: scored.slice(0, Math.max(3, topK)).map((s) => preserveCase(seg.text, s.word))
        });
      }
      tokens.push({
        text: replacement,
        rawText: seg.text,
        rawStart: seg.start,
        rawEnd: seg.end,
        op: "edit",
        editCost: best.dist
      });
    }
    cleanText += trailingWs;
    const elapsedMs = performance.now() - t0;
    const alternatives = [{ cleanText, confidence: changed ? 0.78 : 0.96 }];
    if (topK > 1 && corrections.length > 0 && corrections[0].candidates.length > 1) {
      for (let k = 1; k < Math.min(topK, corrections[0].candidates.length); k++) {
        const c0 = corrections[0];
        const altCand = c0.candidates[k];
        const altText = rawText.slice(0, c0.start) + altCand + rawText.slice(c0.end);
        if (!alternatives.some((a) => a.cleanText === altText)) {
          alternatives.push({ cleanText: altText, confidence: 0.4 });
        }
      }
    }
    return {
      ok: true,
      strategy: "naive",
      rawText,
      text: cleanText,
      cleanText,
      changed,
      confidence: changed ? 0.78 : 0.96,
      corrections,
      tokens,
      alternatives,
      elapsedMs
    };
  }
  return {
    name: "naive",
    vocab,
    check,
    normalise: check,
    async close() {
    }
  };
}

// src/strategies/world-symspell-core.mjs
function isValidSplitPiece(piece, vocab) {
  if (!vocab.hasWord(piece)) return false;
  if (piece.length <= 2) return VALID_SHORT_ENGLISH_WORDS.has(piece);
  if (piece.length === 3) {
    return vocab.isDomainWord(piece) || vocab.isHighFreq(piece) || vocab.getFrequency(piece) >= 400;
  }
  return piece.length >= 4;
}
var ARTICLES = /* @__PURE__ */ new Set(["the", "a", "an"]);
var PURE_PREPS = /* @__PURE__ */ new Set(["of", "to", "for", "with", "by", "from", "at", "into", "onto", "on", "in", "than"]);
function smoothPositiveCost(raw) {
  return raw >= 0.6 ? raw : 0.6 * Math.exp(Math.max(-10, (raw - 0.6) * 0.35));
}
function isHorizSpace(ws) {
  return ws.length > 0 && /^[ \t]+$/.test(ws);
}
function charTrigramDice(a, b) {
  const s1 = `^${a}$`;
  const s2 = `^${b}$`;
  if (s1 === s2) return 1;
  if (s1.length < 3 || s2.length < 3) return 0;
  const g1 = /* @__PURE__ */ new Set();
  for (let i2 = 0; i2 + 3 <= s1.length; i2++) g1.add(s1.slice(i2, i2 + 3));
  const g2 = /* @__PURE__ */ new Set();
  for (let i2 = 0; i2 + 3 <= s2.length; i2++) g2.add(s2.slice(i2, i2 + 3));
  let inter = 0;
  for (const x2 of g1) if (g2.has(x2)) inter++;
  return 2 * inter / (g1.size + g2.size);
}
function generateCandidateEdges(segments, vocab, { allowRealWord = true, joiners = /* @__PURE__ */ new Set(["and", "or", "then", "but"]) } = {}) {
  const n = segments.length;
  const edgesFrom = Array.from({ length: n }, () => []);
  const leftWordOf = (idx) => {
    if (idx <= 0) return null;
    const cur = segments[idx];
    const prev = segments[idx - 1];
    if (!isHorizSpace(cur.leadingWs) || !prev.isWord) return null;
    return prev.lower;
  };
  const rightWordOf = (idx) => {
    if (idx + 1 >= n) return null;
    const nxt = segments[idx + 1];
    if (!isHorizSpace(nxt.leadingWs) || !nxt.isWord) return null;
    return nxt.lower;
  };
  for (let i2 = 0; i2 < n; i2++) {
    const seg = segments[i2];
    const lw = leftWordOf(i2);
    const rw = rightWordOf(i2);
    if (seg.protected) {
      edgesFrom[i2].push({
        startSeg: i2,
        endSeg: i2,
        words: [seg.text],
        lowerWords: [seg.lower],
        op: seg.kind === "PUNCT" ? "punct" : "pass_through",
        cost: 0,
        editInfo: null
      });
      continue;
    }
    if (seg.inVocab) {
      const normKeepText = seg.shiftHoldTypo ? preserveCase(seg.text.replace(/^[[\]\\]+|[[\]\\]+$/g, ""), seg.lower) : seg.text;
      edgesFrom[i2].push({
        startSeg: i2,
        endSeg: i2,
        words: [normKeepText],
        lowerWords: [seg.lower],
        op: seg.shiftHoldTypo ? "edit" : "keep",
        cost: 0,
        editInfo: { dist: seg.shiftHoldTypo ? 1 : 0, kind: "exact", freq: vocab.getFrequency(seg.lower), isDomain: vocab.isDomainWord(seg.lower) }
      });
      if (seg.text === seg.lower && (seg.lower.length === 3 || seg.lower.length === 4) && !vocab.isHighFreq(seg.lower) && vocab.getFrequency(seg.lower) < 1500 && (vocab.context?.wordCounts?.[seg.lower] ?? 0) <= 2) {
        const origL = lw ? vocab.getBigramCount(lw, seg.lower) : 0;
        const origR = rw ? vocab.getBigramCount(seg.lower, rw) : 0;
        if (origL === 0 && origR === 0) {
          for (let k = 1; k < seg.lower.length; k++) {
            const lp = seg.lower.slice(0, k);
            const rp = seg.lower.slice(k);
            if (VALID_SHORT_ENGLISH_WORDS.has(lp) && VALID_SHORT_ENGLISH_WORDS.has(rp)) {
              const pairBg = vocab.getBigramCount(lp, rp);
              const rCtx = rw ? vocab.getBigramCount(rp, rw) : 0;
              const lCtx = lw ? vocab.getBigramCount(lw, lp) : 0;
              if (pairBg >= 5 && lCtx + rCtx >= 5 || pairBg >= 40) {
                edgesFrom[i2].push({
                  startSeg: i2,
                  endSeg: i2,
                  words: [lp, rp],
                  lowerWords: [lp, rp],
                  op: "split",
                  cost: Math.max(-1.4, 1 - Math.log1p(pairBg + lCtx + rCtx) * 0.45),
                  editInfo: { dist: 1, kind: "split", pairBg, freq: Math.min(vocab.getFrequency(lp), vocab.getFrequency(rp)) }
                });
              }
            }
          }
        }
      }
      if (allowRealWord && vocab.context && (lw || rw) && seg.text === seg.lower && seg.lower.length >= 2 && /^[a-z]+$/.test(seg.lower)) {
        const origTri = lw && rw ? vocab.getTrigramCount(lw, seg.lower, rw) : 0;
        const origLeft = lw ? vocab.getBigramCount(lw, seg.lower) : 0;
        const origRight = rw ? vocab.getBigramCount(seg.lower, rw) : 0;
        const origEv = lw && rw ? origTri + Math.min(origLeft, origRight) / 4 : origLeft + origRight;
        const origWordCnt = vocab.context.wordCounts?.[seg.lower] ?? 0;
        const origFreq = vocab.getFrequency(seg.lower);
        const protectedPred = lw && rw && joiners.has(lw) && vocab.context.predicatePairs?.[`${seg.lower} ${rw}`];
        if (!protectedPred && origTri === 0 && origEv < 2) {
          const rwHits = vocab.lookup(seg.lower, { maxDist: 1, includePhonetic: false });
          for (const h of rwHits.slice(0, 6)) {
            const altTri = lw && rw ? vocab.getTrigramCount(lw, h.word, rw) : 0;
            const altLeft = lw ? vocab.getBigramCount(lw, h.word) : 0;
            const altRight = rw ? vocab.getBigramCount(h.word, rw) : 0;
            const altEv = lw && rw ? altTri + Math.min(altLeft, altRight) / 4 : 0;
            const editMult = h.kind === "transpose" || h.kind === "doubled" || h.kind === "undoubled" ? 2 : 1;
            const rwScore = altEv * editMult;
            const threshold = 15 * (origEv + 1) * (1 + Math.sqrt(origWordCnt / 12));
            const passesTwoSided = seg.lower.length >= 3 ? Boolean(lw && rw && rwScore >= threshold) : Boolean(lw && rw && origRight === 0 && altLeft >= 200 && altRight >= 10 && h.word === "the");
            const rwProtected = i2 + 1 < n && segments[i2 + 1].protected;
            const isUltraRareScrabbleTypo = seg.lower.length >= 3 && !vocab.isDomainWord(seg.lower) && origWordCnt <= 4 && origFreq < 600 && h.isDomain && h.freq >= 40 * Math.max(1, origFreq) && altLeft + altRight >= 6 && (!rw || rwProtected || altRight >= 1);
            if (passesTwoSided || isUltraRareScrabbleTypo) {
              const effScore = isUltraRareScrabbleTypo ? Math.max(rwScore, 45) : seg.lower.length === 2 && passesTwoSided ? Math.max(rwScore, 30) : rwScore;
              const outW = seg.capitalize ? preserveCase(seg.text, h.word) : h.word;
              edgesFrom[i2].push({
                startSeg: i2,
                endSeg: i2,
                words: [outW],
                lowerWords: [h.word],
                op: "real_word",
                cost: Math.max(-6, 3.5 - Math.log1p(effScore)),
                editInfo: { ...h, origEv, altEv, rwScore: effScore }
              });
            }
          }
        }
      }
      continue;
    }
    const q = seg.lower;
    const wordCntInCorpus = vocab.context?.wordCounts?.[q] ?? 0;
    const origContextEv = (lw ? vocab.getBigramCount(lw, q) : 0) + (rw ? vocab.getBigramCount(q, rw) : 0);
    const cleanQ = q.replace(/'/g, "");
    const maxDist = cleanQ.length >= 4 || segments.length === 1 ? 2 : 1;
    const hits = q.length >= 2 && /^[a-z']+$/.test(q) ? vocab.lookup(q, { maxDist, includePhonetic: true }) : [];
    const topHit = hits[0];
    const topHitCorpusCnt = topHit ? vocab.context?.wordCounts?.[topHit.word] ?? 0 : 0;
    const dominatedByCommonWord = Boolean(
      topHit && wordCntInCorpus < 50 && (topHit.kind === "transpose" || topHit.kind === "doubled" || topHit.kind === "undoubled" || topHit.freq >= 500) && Math.max(topHitCorpusCnt, topHit.freq / 10) > 15 * Math.max(1, wordCntInCorpus)
    );
    let rawUnknownCost = q.length <= 3 ? 7.8 : q.length === 4 ? 9.8 : 12;
    if (!dominatedByCommonWord && (wordCntInCorpus >= 25 || wordCntInCorpus >= 8 && origContextEv >= 4)) {
      rawUnknownCost = 3.2;
    } else if (!dominatedByCommonWord && wordCntInCorpus >= 8) {
      rawUnknownCost = 5.6;
    } else if (segments.length === 1) {
      rawUnknownCost = 16.5;
    }
    edgesFrom[i2].push({
      startSeg: i2,
      endSeg: i2,
      words: [seg.text],
      lowerWords: [q],
      op: "raw_unknown",
      cost: rawUnknownCost,
      editInfo: { dist: 0, kind: "raw_unknown", freq: vocab.getFrequency(q), wordCntInCorpus, dominatedByCommonWord }
    });
    if (hits.length > 0) {
      const d1SubCount = hits.filter((h) => h.dist === 1 && h.kind === "sub").length;
      for (const h of hits.slice(0, 14)) {
        if (h.dist === 2 && segments.length > 1 && (cleanQ.length < 4 || h.word.length < 4)) continue;
        let baseCost;
        if (vocab.misspellingMap.get(q) === h.word) {
          baseCost = 2;
        } else if (h.dist === 1) {
          if (h.kind === "transpose") baseCost = 3.6;
          else if (h.kind === "doubled" || h.kind === "undoubled") baseCost = 3.8;
          else if (h.keyAdj) baseCost = 4.9;
          else if (h.vowelSwap) baseCost = 5.1;
          else if (h.kind === "ins" && h.sameFirst && h.freq >= 1e4) baseCost = 4.9;
          else if (h.kind === "ins" || h.kind === "del") baseCost = 5.5;
          else baseCost = q.length <= 3 ? 7.8 : 6.4;
        } else {
          baseCost = h.sameSkeleton ? 8.2 : 10.2;
          if (!h.sameFirst) baseCost += h.sameSkeleton ? 1.2 : 2.2;
        }
        const logF = Math.log10((h.freq || 0) + 10);
        const freqBonus = (logF - 1) * 0.62;
        const domainBonus = h.isDomain ? 1.15 : 0;
        const diceBonus = charTrigramDice(q, h.word) * 0.9;
        const leftBg = lw ? vocab.getBigramCount(lw, h.word) : 0;
        const rightBg = rw ? vocab.getBigramCount(h.word, rw) : 0;
        const tri = lw && rw ? vocab.getTrigramCount(lw, h.word, rw) : 0;
        const ctxBonus = Math.min(4.5, Math.log1p(leftBg) * 0.48 + Math.log1p(rightBg) * 0.48 + Math.log1p(tri) * 0.95);
        let clashPenalty = 0;
        if (rw && ARTICLES.has(h.word) && PURE_PREPS.has(rw)) clashPenalty += 3.8;
        if (rw && h.isHighFreq && vocab.isHighFreq(rw) && rightBg === 0) clashPenalty += 2.4;
        if (lw && h.isHighFreq && vocab.isHighFreq(lw) && leftBg === 0) clashPenalty += 2.4;
        if (!rw && ARTICLES.has(h.word)) clashPenalty += 2.2;
        let shortPenalty = 0;
        if (segments.length > 1 && q.length <= 3 && h.kind === "sub" && !h.keyAdj && ctxBonus < 0.8 && h.freq < 5e3) {
          shortPenalty = Math.min(2.5, Math.max(0, d1SubCount - 2) * 0.5);
        }
        const totalCost = smoothPositiveCost(baseCost - freqBonus - domainBonus - diceBonus - ctxBonus + shortPenalty) + clashPenalty;
        const outWord = seg.capitalize ? preserveCase(seg.text, h.word) : h.word;
        edgesFrom[i2].push({
          startSeg: i2,
          endSeg: i2,
          words: [outWord],
          lowerWords: [h.word],
          op: "edit",
          cost: totalCost,
          editInfo: { ...h, dice: charTrigramDice(q, h.word), leftBg, rightBg, tri, syntacticClash: clashPenalty > 0 }
        });
      }
    }
    if (q.includes("-") && q.length >= 6) {
      const dashIdx = q.indexOf("-");
      const head = q.slice(0, dashIdx);
      const tail = q.slice(dashIdx);
      const tailParts = tail.slice(1).split("-").filter(Boolean);
      if (head.length >= 5 && /^[a-z]+$/.test(head) && tailParts.length >= 1 && tailParts.every((p) => vocab.hasWord(p))) {
        for (let k = 2; k <= head.length - 3; k++) {
          const left = head.slice(0, k);
          const right = head.slice(k);
          if (isValidSplitPiece(left, vocab) && isValidSplitPiece(right, vocab)) {
            edgesFrom[i2].push({
              startSeg: i2,
              endSeg: i2,
              words: [seg.capitalize ? preserveCase(seg.text, left) : left, `${right}${tail}`],
              lowerWords: [left, `${right}${tail}`],
              op: "split",
              cost: 2.2,
              editInfo: { dist: 1, kind: "split", pairBg: vocab.getBigramCount(left, right), freq: Math.min(vocab.getFrequency(left), vocab.getFrequency(right)) }
            });
          }
        }
      }
    }
    if (q.length >= 3 && /^[a-z]+$/.test(q)) {
      const seenSplits = /* @__PURE__ */ new Set();
      let hasExactSplit = false;
      for (let k = 1; k < q.length; k++) {
        const left = q.slice(0, k);
        const right = q.slice(k);
        if (!isValidSplitPiece(left, vocab) || !isValidSplitPiece(right, vocab)) continue;
        const key = `${left}\0${right}`;
        if (seenSplits.has(key)) continue;
        seenSplits.add(key);
        const pairBg = vocab.getBigramCount(left, right);
        const hasHf = vocab.isHighFreq(left) || vocab.isHighFreq(right);
        const bothDomainOrCommon = (vocab.isDomainWord(left) || vocab.getFrequency(left) >= 600) && (vocab.isDomainWord(right) || vocab.getFrequency(right) >= 600);
        if (pairBg === 0 && !hasHf && !bothDomainOrCommon) continue;
        hasExactSplit = true;
        const leftCtx = lw ? vocab.getBigramCount(lw, left) : 0;
        const rightCtx = rw ? vocab.getBigramCount(right, rw) : 0;
        const fLeft = Math.log10(vocab.getFrequency(left) + 10);
        const fRight = Math.log10(vocab.getFrequency(right) + 10);
        const domCount = (vocab.isDomainWord(left) ? 1 : 0) + (vocab.isDomainWord(right) ? 1 : 0);
        const isCapPronounI = left === "i" && /^I[a-z]{2,}$/.test(seg.text);
        let splitCost = pairBg > 0 ? 4.4 : hasHf ? 5.2 : 6.4;
        if (isCapPronounI) splitCost -= 1.8;
        splitCost -= Math.min(2.6, (fLeft + fRight - 2) * 0.34 + domCount * 0.28);
        splitCost -= Math.min(2.8, Math.log1p(pairBg) * 0.52 + Math.log1p(leftCtx + rightCtx) * 0.35);
        edgesFrom[i2].push({
          startSeg: i2,
          endSeg: i2,
          words: [seg.capitalize ? preserveCase(seg.text, left) : left, right],
          lowerWords: [left, right],
          op: "split",
          cost: Math.max(0.5, splitCost),
          editInfo: { dist: 1, kind: "split", pairBg, freq: Math.min(vocab.getFrequency(left), vocab.getFrequency(right)) }
        });
      }
      if (q.length >= 4 && !hasExactSplit) {
        for (let k = 1; k < q.length - 1; k++) {
          const midCh = q[k];
          if (midCh !== "b" && midCh !== "v" && midCh !== "n" && midCh !== "m" && midCh !== "c") continue;
          const left = q.slice(0, k);
          const spRight = q.slice(k + 1);
          const capI = left === "i" && /^I[cvbnm][a-z]{2,}$/.test(seg.text);
          const leftOk = isValidSplitPiece(left, vocab) || seg.capitalize && vocab.isKnownOrExact(left);
          if (!(capI || left.length >= 2) || spRight.length < 2 || !leftOk || !isValidSplitPiece(spRight, vocab)) continue;
          const pairBg = vocab.getBigramCount(left, spRight);
          const bothStrong = vocab.isHighFreq(left) && vocab.isHighFreq(spRight) || vocab.getFrequency(left) >= 2e3 && vocab.getFrequency(spRight) >= 2e3;
          if (!capI && pairBg < 3 && !bothStrong && !hasExactSplit) {
            if (!vocab.isHighFreq(left) && !vocab.isHighFreq(spRight)) continue;
          }
          if (!capI && pairBg === 0 && !vocab.isHighFreq(left) && !vocab.isHighFreq(spRight)) continue;
          const skKey = `${left}\0${spRight}`;
          if (seenSplits.has(skKey)) continue;
          seenSplits.add(skKey);
          const leftCtx = lw ? vocab.getBigramCount(lw, left) : 0;
          const rightCtx = rw ? vocab.getBigramCount(spRight, rw) : 0;
          let skCost = Math.max(
            0.8,
            (capI ? 2.6 : 4.2) - Math.min(2.6, Math.log1p(pairBg) * 0.52 + Math.log1p(leftCtx + rightCtx) * 0.35)
          );
          if (hasExactSplit) skCost += 1.4;
          edgesFrom[i2].push({
            startSeg: i2,
            endSeg: i2,
            words: [seg.capitalize ? preserveCase(seg.text, left) : left, spRight],
            lowerWords: [left, spRight],
            op: "split",
            cost: skCost,
            editInfo: { dist: 1, kind: "split_spacekey", keyAdj: true, pairBg, freq: Math.min(vocab.getFrequency(left), vocab.getFrequency(spRight)) }
          });
        }
      }
      const splitEditExtra = hasExactSplit ? 2.4 : 0;
      for (let k = 1; k < q.length; k++) {
        const left = q.slice(0, k);
        const right = q.slice(k);
        if (left.length <= 4 && vocab.isHighFreq(left) && right.length >= 2 && right.length <= 5) {
          for (const rh of vocab.lookup(right, { maxDist: 1, includePhonetic: false }).slice(0, 4)) {
            if (!rh.isHighFreq && rh.word.length < 4) continue;
            if (!isValidSplitPiece(rh.word, vocab)) continue;
            const pairBg = vocab.getBigramCount(left, rh.word);
            if (pairBg === 0 && (!rh.isHighFreq || left.length > 3)) continue;
            const key = `${left}\0${rh.word}`;
            if (seenSplits.has(key)) continue;
            seenSplits.add(key);
            const leftCtx = lw ? vocab.getBigramCount(lw, left) : 0;
            const rightCtx = rw ? vocab.getBigramCount(rh.word, rw) : 0;
            const cost = Math.max(
              2 + splitEditExtra,
              (rh.isHighFreq ? 5.6 : 7.8) + splitEditExtra - Math.min(3.4, Math.log1p(pairBg) * 0.52 + Math.log1p(leftCtx + rightCtx) * 0.45)
            );
            edgesFrom[i2].push({
              startSeg: i2,
              endSeg: i2,
              words: [seg.capitalize ? preserveCase(seg.text, left) : left, rh.word],
              lowerWords: [left, rh.word],
              op: "split",
              cost,
              editInfo: { dist: 2, kind: "split_edit", pairBg, leftBg: leftCtx, rightBg: rightCtx, freq: rh.freq }
            });
          }
        } else if (right.length <= 4 && vocab.isHighFreq(right) && left.length >= 2 && left.length <= 5) {
          for (const lh of vocab.lookup(left, { maxDist: 1, includePhonetic: false }).slice(0, 4)) {
            if (!lh.isHighFreq && lh.word.length < 4) continue;
            if (!isValidSplitPiece(lh.word, vocab)) continue;
            const pairBg = vocab.getBigramCount(lh.word, right);
            if (pairBg === 0 && (!lh.isHighFreq || right.length > 3)) continue;
            const key = `${lh.word}\0${right}`;
            if (seenSplits.has(key)) continue;
            seenSplits.add(key);
            const leftCtx = lw ? vocab.getBigramCount(lw, lh.word) : 0;
            const rightCtx = rw ? vocab.getBigramCount(right, rw) : 0;
            const cost = Math.max(
              2 + splitEditExtra,
              (lh.isHighFreq ? 5.6 : 7.8) + splitEditExtra - Math.min(3.4, Math.log1p(pairBg) * 0.52 + Math.log1p(leftCtx + rightCtx) * 0.45)
            );
            edgesFrom[i2].push({
              startSeg: i2,
              endSeg: i2,
              words: [seg.capitalize ? preserveCase(seg.text, lh.word) : lh.word, right],
              lowerWords: [lh.word, right],
              op: "split",
              cost,
              editInfo: { dist: 2, kind: "split_edit", pairBg, leftBg: leftCtx, rightBg: rightCtx, freq: lh.freq }
            });
          }
        }
      }
    }
  }
  for (let i2 = 0; i2 + 1 < n; i2++) {
    const s1 = segments[i2];
    const s2 = segments[i2 + 1];
    if (!s1.isWord || !s2.isWord || s1.protected || s2.protected) continue;
    if (!isHorizSpace(s2.leadingWs)) continue;
    const isRarePiece = (s) => !s.isOov && !vocab.isDomainWord(s.lower) && vocab.getFrequency(s.lower) < 300 && (vocab.context?.wordCounts?.[s.lower] ?? 0) <= 3 && s.lower.length <= 3 && !VALID_SHORT_ENGLISH_WORDS.has(s.lower);
    if (!s1.isOov && !s2.isOov && !isRarePiece(s1) && !isRarePiece(s2)) continue;
    if (!/^[a-z]+$/.test(s1.lower) || !/^[a-z]+$/.test(s2.lower)) continue;
    const concat = s1.lower + s2.lower;
    if (concat.length > 24) continue;
    const lwM = leftWordOf(i2);
    const rwM = rightWordOf(i2 + 1);
    let foundSpaceKeyBridge = false;
    if (vocab.hasWord(concat)) {
      const f = vocab.getFrequency(concat);
      const dom = vocab.isDomainWord(concat) ? 1.15 : 0;
      const hf = vocab.isHighFreq(concat) ? 0.85 : 0;
      const ctxBg = (lwM ? vocab.getBigramCount(lwM, concat) : 0) + (rwM ? vocab.getBigramCount(concat, rwM) : 0);
      edgesFrom[i2].push({
        startSeg: i2,
        endSeg: i2 + 1,
        words: [s1.capitalize ? preserveCase(s1.text, concat) : concat],
        lowerWords: [concat],
        op: "merge",
        cost: Math.max(0.15, 2.5 - Math.log10(f + 10) * 0.4 - dom - hf - Math.min(2, Math.log1p(ctxBg) * 0.45)),
        editInfo: { dist: 1, kind: "merge", freq: f, isDomain: vocab.isDomainWord(concat) }
      });
    } else {
      if (concat.length >= 4) {
        for (const ch of ["n", "m", "b", "v", "c"]) {
          const bridged = `${s1.lower}${ch}${s2.lower}`;
          if (vocab.hasWord(bridged) && (vocab.getFrequency(bridged) >= 150 || vocab.isDomainWord(bridged))) {
            const f = vocab.getFrequency(bridged);
            edgesFrom[i2].push({
              startSeg: i2,
              endSeg: i2 + 1,
              words: [s1.capitalize ? preserveCase(s1.text, bridged) : bridged],
              lowerWords: [bridged],
              op: "merge",
              cost: Math.max(0.6, 3.1 - Math.log10(f + 10) * 0.42),
              editInfo: { dist: 1, kind: "merge_spacekey", keyAdj: true, freq: f, isDomain: vocab.isDomainWord(bridged) }
            });
            foundSpaceKeyBridge = true;
          }
        }
      }
      if (!s1.isOov && s2.isOov && s2.lower.length === 1 && (i2 + 2 >= n || segments[i2 + 2].kind === "PUNCT")) {
        edgesFrom[i2].push({
          startSeg: i2,
          endSeg: i2 + 1,
          words: [s1.text],
          lowerWords: [s1.lower],
          op: "merge",
          cost: 2.6,
          editInfo: { dist: 1, kind: "merge", freq: vocab.getFrequency(s1.lower), isDomain: vocab.isDomainWord(s1.lower) }
        });
      }
    }
    if (!foundSpaceKeyBridge && concat.length >= 3 && (s1.isOov || s2.isOov)) {
      const hits = vocab.lookup(concat, { maxDist: 1, includePhonetic: false });
      for (const h of hits.slice(0, 3)) {
        if (h.word === concat) continue;
        const lBg = lwM ? vocab.getBigramCount(lwM, h.word) : 0;
        const rBg = rwM ? vocab.getBigramCount(h.word, rwM) : 0;
        if (vocab.hasWord(concat) && lBg + rBg < 5) continue;
        const ctxBonus = Math.min(3.5, Math.log1p(lBg) * 0.65 + Math.log1p(rBg) * 0.65);
        edgesFrom[i2].push({
          startSeg: i2,
          endSeg: i2 + 1,
          words: [s1.capitalize ? preserveCase(s1.text, h.word) : h.word],
          lowerWords: [h.word],
          op: "merge",
          cost: Math.max(0.6, 5.8 - Math.log10((h.freq || 0) + 10) * 0.42 - ctxBonus),
          editInfo: { ...h, dist: 2, kind: "merge_edit", leftBg: lBg, rightBg: rBg }
        });
      }
    }
    for (let k = 1; k < concat.length; k++) {
      if (k === s1.lower.length) continue;
      const left = concat.slice(0, k);
      const right = concat.slice(k);
      if (!isValidSplitPiece(left, vocab) || !isValidSplitPiece(right, vocab)) continue;
      if (!s1.isOov && vocab.isHighFreq(s1.lower) && vocab.getFrequency(left) * 10 < vocab.getFrequency(s1.lower)) continue;
      if (!s2.isOov && vocab.isHighFreq(s2.lower) && vocab.getFrequency(right) * 10 < vocab.getFrequency(s2.lower)) continue;
      const pairBg = vocab.getBigramCount(left, right);
      const hasHf = vocab.isHighFreq(left) || vocab.isHighFreq(right);
      const bothDom = vocab.isDomainWord(left) && vocab.isDomainWord(right);
      const fSum = Math.log10(vocab.getFrequency(left) + 10) + Math.log10(vocab.getFrequency(right) + 10);
      let cost = 4.1 - Math.min(2.6, Math.log1p(pairBg) * 0.58) - (hasHf ? 0.65 : 0) - (bothDom ? 0.45 : 0) - fSum * 0.14;
      edgesFrom[i2].push({
        startSeg: i2,
        endSeg: i2 + 1,
        words: [s1.capitalize ? preserveCase(s1.text, left) : left, right],
        lowerWords: [left, right],
        op: "shift_space",
        cost: Math.max(0.25, cost),
        editInfo: { dist: 1, kind: "shift_space", pairBg, freq: Math.min(vocab.getFrequency(left), vocab.getFrequency(right)) }
      });
    }
  }
  for (let i2 = 0; i2 + 2 < n; i2++) {
    const s1 = segments[i2];
    const s2 = segments[i2 + 1];
    const s3 = segments[i2 + 2];
    if (!s1.isWord || !s2.isWord || !s3.isWord) continue;
    if (s1.protected || s2.protected || s3.protected) continue;
    if (!isHorizSpace(s2.leadingWs) || !isHorizSpace(s3.leadingWs)) continue;
    if (!s1.isOov && !s2.isOov && !s3.isOov) continue;
    if (!/^[a-z]+$/.test(s1.lower) || !/^[a-z]+$/.test(s2.lower) || !/^[a-z]+$/.test(s3.lower)) continue;
    const concat3 = s1.lower + s2.lower + s3.lower;
    if (concat3.length > 24) continue;
    if (vocab.hasWord(concat3)) {
      edgesFrom[i2].push({
        startSeg: i2,
        endSeg: i2 + 2,
        words: [s1.capitalize ? preserveCase(s1.text, concat3) : concat3],
        lowerWords: [concat3],
        op: "merge",
        cost: 3.8,
        editInfo: { dist: 2, kind: "merge3", freq: vocab.getFrequency(concat3) }
      });
    }
    for (let k = 1; k < concat3.length; k++) {
      const left = concat3.slice(0, k);
      const right = concat3.slice(k);
      if (!isValidSplitPiece(left, vocab) || !isValidSplitPiece(right, vocab)) continue;
      const pairBg = vocab.getBigramCount(left, right);
      edgesFrom[i2].push({
        startSeg: i2,
        endSeg: i2 + 2,
        words: [s1.capitalize ? preserveCase(s1.text, left) : left, right],
        lowerWords: [left, right],
        op: "shift_space",
        cost: Math.max(1.4, 5.4 - Math.min(2.5, Math.log1p(pairBg) * 0.55)),
        editInfo: { dist: 2, kind: "shift_space3", pairBg }
      });
    }
  }
  return edgesFrom;
}
function solveLatticeBeam(rawText, segments, trailingWs, edgesFrom, vocab, { beamSize = 6, topK = 1 } = {}) {
  const n = segments.length;
  const dp = Array.from({ length: n + 1 }, () => []);
  dp[0].push({ score: 0, lastWord: null, edges: [] });
  for (let i2 = 0; i2 < n; i2++) {
    const states = dp[i2];
    if (states.length === 0) continue;
    const outgoing = edgesFrom[i2];
    for (const st of states) {
      for (const edge of outgoing) {
        let transBonus = 0;
        const firstSeg = segments[edge.startSeg];
        if (st.lastWord && isHorizSpace(firstSeg.leadingWs) && edge.lowerWords.length > 0 && firstSeg.isWord) {
          const wPrev = st.lastWord;
          const wCur = edge.lowerWords[0];
          if (ARTICLES.has(wPrev) && PURE_PREPS.has(wCur)) {
            transBonus = -2.2;
          } else {
            const bg = vocab.getBigramCount(wPrev, wCur);
            if (bg > 0) {
              transBonus = Math.min(1.8, Math.log1p(bg) * 0.32);
            } else if (vocab.isHighFreq(wPrev) && vocab.isHighFreq(wCur)) {
              transBonus = -0.5;
            }
          }
        }
        const nextScore = st.score + edge.cost - transBonus;
        const nextLastWord = edge.op === "punct" ? null : edge.lowerWords.length > 0 ? edge.lowerWords[edge.lowerWords.length - 1] : null;
        const targetIdx = edge.endSeg + 1;
        dp[targetIdx].push({
          score: nextScore,
          lastWord: nextLastWord,
          edges: [...st.edges, edge]
        });
      }
    }
    if (dp[i2 + 1].length > beamSize) {
      dp[i2 + 1].sort((a, b) => a.score - b.score);
      const kept = [];
      const seenSig = /* @__PURE__ */ new Set();
      for (const cand of dp[i2 + 1]) {
        const sig = cand.edges.map((e) => e.words.join(" ")).join("|");
        if (seenSig.has(sig)) continue;
        seenSig.add(sig);
        kept.push(cand);
        if (kept.length >= beamSize) break;
      }
      dp[i2 + 1] = kept;
    }
  }
  const finalStates = dp[n].sort((a, b) => a.score - b.score);
  const decodedList = [];
  const seenClean = /* @__PURE__ */ new Set();
  for (const st of finalStates) {
    let cleanText = "";
    const tokens = [];
    const corrections = [];
    for (const edge of st.edges) {
      const firstSeg = segments[edge.startSeg];
      const lastSeg = segments[edge.endSeg];
      const replacement = edge.words.join(" ");
      cleanText += firstSeg.leadingWs + replacement;
      const rawStart = firstSeg.start;
      const rawEnd = lastSeg.end;
      const rawSpan = rawText.slice(rawStart, rawEnd);
      if (replacement !== rawSpan) {
        corrections.push({
          original: rawSpan,
          replacement,
          start: rawStart,
          end: rawEnd,
          op: edge.op,
          candidates: [replacement]
        });
      }
      const perTokCost = edge.words.length > 0 ? Math.max(0, edge.cost) / edge.words.length : 0;
      for (const w of edge.words) {
        tokens.push({
          text: w,
          rawText: rawSpan,
          rawStart,
          rawEnd,
          op: edge.op,
          editCost: Number(perTokCost.toFixed(3))
        });
      }
    }
    cleanText += trailingWs;
    if (seenClean.has(cleanText)) continue;
    seenClean.add(cleanText);
    decodedList.push({
      cleanText,
      score: st.score,
      tokens,
      corrections
    });
    if (decodedList.length >= Math.max(2, topK)) break;
  }
  return decodedList;
}
function createWorldSymSpellChecker({ vocab, joiners, allowRealWord = true }) {
  async function check(text, { topK = 1 } = {}) {
    const t0 = performance.now();
    const rawText = String(text ?? "");
    const { segments, trailingWs } = segmentText(rawText, vocab);
    if (segments.length === 0) {
      return {
        ok: true,
        strategy: "world-symspell",
        rawText,
        text: rawText,
        cleanText: rawText,
        changed: false,
        confidence: 1,
        margin: null,
        corrections: [],
        tokens: [],
        alternatives: [{ cleanText: rawText, confidence: 1 }],
        elapsedMs: performance.now() - t0
      };
    }
    const edgesFrom = generateCandidateEdges(segments, vocab, { allowRealWord, joiners });
    const hasBranching = edgesFrom.some((list) => list.length > 1) || segments.some((s) => s.shiftHoldTypo);
    if (!hasBranching) {
      const tokens = segments.map((s) => ({
        text: s.text,
        rawText: s.text,
        rawStart: s.start,
        rawEnd: s.end,
        op: s.kind === "PUNCT" ? "punct" : s.protected ? "pass_through" : "keep",
        editCost: 0
      }));
      return {
        ok: true,
        strategy: "world-symspell",
        rawText,
        text: rawText,
        cleanText: rawText,
        changed: false,
        confidence: 0.99,
        margin: null,
        corrections: [],
        tokens,
        alternatives: [{ cleanText: rawText, confidence: 0.99 }],
        elapsedMs: performance.now() - t0
      };
    }
    const sols = solveLatticeBeam(rawText, segments, trailingWs, edgesFrom, vocab, {
      beamSize: Math.max(8, topK + 4),
      topK: Math.max(2, topK)
    });
    const best = sols[0];
    const margin = sols.length >= 2 ? Number((sols[1].score - sols[0].score).toFixed(3)) : 6;
    const prob = sols.length >= 2 ? 1 / (1 + Math.exp(-Math.min(12, Math.max(-12, margin * 1.15)))) : 0.98;
    const confidence = Number(prob.toFixed(4));
    if (sols.length >= 2 && best.corrections.length > 0) {
      for (const corr of best.corrections) {
        const altsForSpan = [corr.replacement];
        for (const altSol of sols.slice(1)) {
          const matchingTok = altSol.tokens.find((t) => t.rawStart === corr.start && t.rawEnd === corr.end);
          if (matchingTok && !altsForSpan.includes(matchingTok.text)) {
            altsForSpan.push(matchingTok.text);
          }
        }
        corr.candidates = altsForSpan;
      }
    }
    const alternatives = sols.slice(0, Math.max(1, topK)).map((s, idx) => ({
      cleanText: s.cleanText,
      score: Number(s.score.toFixed(3)),
      tokens: s.tokens,
      confidence: idx === 0 ? confidence : Number(Math.max(0.01, (1 - confidence) / Math.max(1, sols.length - 1)).toFixed(4))
    }));
    return {
      ok: true,
      strategy: "world-symspell",
      rawText,
      text: best.cleanText,
      cleanText: best.cleanText,
      changed: best.cleanText !== rawText,
      confidence,
      ambiguous: margin < 0.85,
      margin,
      corrections: best.corrections,
      tokens: best.tokens,
      alternatives,
      elapsedMs: performance.now() - t0
    };
  }
  return {
    name: "world-symspell",
    vocab,
    check,
    normalise: check,
    async close() {
    }
  };
}

// src/strategies/trained-model-core.mjs
function charDice(a, b) {
  const s1 = `^${a}$`;
  const s2 = `^${b}$`;
  if (s1 === s2) return 1;
  if (s1.length < 2 || s2.length < 2) return 0;
  const g1 = /* @__PURE__ */ new Set();
  for (let i2 = 0; i2 + 2 <= s1.length; i2++) g1.add(s1.slice(i2, i2 + 2));
  for (let i2 = 0; i2 + 3 <= s1.length; i2++) g1.add(s1.slice(i2, i2 + 3));
  const g2 = /* @__PURE__ */ new Set();
  for (let i2 = 0; i2 + 2 <= s2.length; i2++) g2.add(s2.slice(i2, i2 + 2));
  for (let i2 = 0; i2 + 3 <= s2.length; i2++) g2.add(s2.slice(i2, i2 + 3));
  let inter = 0;
  for (const x2 of g1) if (g2.has(x2)) inter++;
  return 2 * inter / (g1.size + g2.size);
}
function extractEdgeFeatures(edge, segments, vocab) {
  const firstSeg = segments[edge.startSeg];
  const lastSeg = segments[edge.endSeg];
  const rawJoined = segments.slice(edge.startSeg, edge.endSeg + 1).map((s) => s.lower).join("");
  const candJoined = edge.lowerWords.join("");
  const candFirst = edge.lowerWords[0] ?? "";
  const candLast = edge.lowerWords[edge.lowerWords.length - 1] ?? "";
  const lw = edge.startSeg > 0 && segments[edge.startSeg - 1].isWord && /^[ \t]+$/.test(firstSeg.leadingWs) ? segments[edge.startSeg - 1].lower : null;
  const rw = edge.endSeg + 1 < segments.length && segments[edge.endSeg + 1].isWord && /^[ \t]+$/.test(segments[edge.endSeg + 1].leadingWs) ? segments[edge.endSeg + 1].lower : null;
  const info = edge.editInfo ?? {};
  const kind = info.kind ?? edge.op;
  const isRawUnk = edge.op === "raw_unknown";
  const freq = isRawUnk ? 0 : edge.lowerWords.length === 1 ? vocab.getFrequency(candFirst) : Math.min(...edge.lowerWords.map((w) => vocab.getFrequency(w)));
  const isDom = !isRawUnk && edge.lowerWords.every((w) => vocab.isDomainWord(w));
  const isHf = !isRawUnk && edge.lowerWords.some((w) => vocab.isHighFreq(w));
  const isKnownMis = !isRawUnk && vocab.misspellingMap.get(rawJoined) === edge.lowerWords.join(" ");
  const leftBg = lw ? vocab.getBigramCount(lw, candFirst) : 0;
  const rightBg = rw ? vocab.getBigramCount(candLast, rw) : 0;
  const tri = lw && rw && edge.lowerWords.length === 1 ? vocab.getTrigramCount(lw, candFirst, rw) : 0;
  return [
    edge.op === "keep" ? 1 : 0,
    isRawUnk ? 1 : 0,
    info.dist === 1 ? 1 : 0,
    info.dist === 2 ? 1 : 0,
    kind === "transpose" ? 1 : 0,
    kind === "doubled" || kind === "undoubled" ? 1 : 0,
    kind === "ins" || kind === "del" ? 1 : 0,
    kind === "sub" ? 1 : 0,
    edge.op === "split" ? 1 : 0,
    edge.op === "merge" ? 1 : 0,
    edge.op === "shift_space" ? 1 : 0,
    edge.op === "real_word" ? 1 : 0,
    kind === "split_spacekey" || kind === "merge_spacekey" ? 1 : 0,
    info.keyAdj ? 1 : 0,
    info.vowelSwap ? 1 : 0,
    !isRawUnk && rawJoined[0] && rawJoined[0] === candJoined[0] ? 1 : 0,
    !isRawUnk && rawJoined.at(-1) && rawJoined.at(-1) === candJoined.at(-1) ? 1 : 0,
    !isRawUnk && info.sameSkeleton ? 1 : 0,
    isRawUnk ? 0 : charDice(rawJoined, candJoined),
    Math.min(1, rawJoined.length / 12),
    isRawUnk ? 0 : Math.min(1, Math.abs(candJoined.length - rawJoined.length) / 3),
    Math.min(1, Math.log10((freq || 0) + 1) / 6.5),
    isDom ? 1 : 0,
    isHf ? 1 : 0,
    isKnownMis ? 1 : 0,
    Math.min(1, Math.log1p(leftBg) / 8),
    Math.min(1, Math.log1p(rightBg) / 8),
    Math.min(1, Math.log1p(tri) / 6),
    info.syntacticClash ? 1 : 0,
    isRawUnk && !info.dominatedByCommonWord && (info.wordCntInCorpus ?? 0) >= 15 ? 1 : 0,
    isRawUnk ? 0 : Math.min(1, Math.log1p(info.pairBg ?? 0) / 8)
  ];
}
function scoreFeaturesWithModel(feat, model) {
  const { inDim, hidDim, W1, b1, W2, b2: b22, wSkip } = model;
  let logit = b22;
  for (let i2 = 0; i2 < inDim; i2++) {
    logit += wSkip[i2] * feat[i2];
  }
  for (let h = 0; h < hidDim; h++) {
    let pre = b1[h];
    const rowOff = h * inDim;
    for (let i2 = 0; i2 < inDim; i2++) {
      pre += W1[rowOff + i2] * feat[i2];
    }
    if (pre > 0) {
      logit += W2[h] * pre;
    }
  }
  return logit;
}
function createTrainedModelChecker({ vocab, joiners, model }) {
  async function check(text, { topK = 1 } = {}) {
    const t0 = performance.now();
    const rawText = String(text ?? "");
    const { segments, trailingWs } = segmentText(rawText, vocab);
    if (segments.length === 0) {
      return {
        ok: true,
        strategy: "trained-model",
        rawText,
        text: rawText,
        cleanText: rawText,
        changed: false,
        confidence: 1,
        margin: null,
        corrections: [],
        tokens: [],
        alternatives: [{ cleanText: rawText, confidence: 1 }],
        elapsedMs: performance.now() - t0
      };
    }
    const edgesFrom = generateCandidateEdges(segments, vocab, { allowRealWord: true, joiners });
    const hasBranching = edgesFrom.some((list) => list.length > 1) || segments.some((s) => s.shiftHoldTypo);
    if (!hasBranching) {
      const tokens = segments.map((s) => ({
        text: s.text,
        rawText: s.text,
        rawStart: s.start,
        rawEnd: s.end,
        op: s.kind === "PUNCT" ? "punct" : s.protected ? "pass_through" : "keep",
        editCost: 0
      }));
      return {
        ok: true,
        strategy: "trained-model",
        rawText,
        text: rawText,
        cleanText: rawText,
        changed: false,
        confidence: 0.99,
        margin: null,
        corrections: [],
        tokens,
        alternatives: [{ cleanText: rawText, confidence: 0.99 }],
        elapsedMs: performance.now() - t0
      };
    }
    const singleBaselineMax = new Float64Array(edgesFrom.length);
    for (let i2 = 0; i2 < edgesFrom.length; i2++) {
      const list = edgesFrom[i2];
      const singles = list.filter((e) => e.endSeg === i2);
      if (singles.length <= 1 && list.length <= 1) {
        singleBaselineMax[i2] = 0;
        if (list[0]) list[0].cost = 0;
        continue;
      }
      let maxL = -Infinity;
      for (const edge of singles) {
        edge.neuralLogit = scoreFeaturesWithModel(extractEdgeFeatures(edge, segments, vocab), model);
        if (edge.neuralLogit > maxL) maxL = edge.neuralLogit;
      }
      let sumExp2 = 0;
      for (const edge of singles) sumExp2 += Math.exp(edge.neuralLogit - maxL);
      const logZ = maxL + Math.log(Math.max(1e-12, sumExp2));
      singleBaselineMax[i2] = logZ;
      for (const edge of singles) {
        edge.cost = Math.max(0, logZ - edge.neuralLogit);
      }
    }
    for (let i2 = 0; i2 < edgesFrom.length; i2++) {
      const multi = edgesFrom[i2].filter((e) => e.endSeg > i2);
      if (!multi.length) continue;
      for (const edge of multi) {
        const logit = scoreFeaturesWithModel(extractEdgeFeatures(edge, segments, vocab), model);
        edge.neuralLogit = logit;
        let refLogZ = singleBaselineMax[i2] || 0;
        if (!refLogZ) {
          const s0 = edgesFrom[i2].find((e) => e.endSeg === i2);
          if (s0) {
            const l0 = scoreFeaturesWithModel(extractEdgeFeatures(s0, segments, vocab), model);
            refLogZ = Math.max(logit, l0) + Math.log(Math.exp(logit - Math.max(logit, l0)) + Math.exp(l0 - Math.max(logit, l0)));
          }
        }
        edge.cost = Math.max(0, refLogZ - logit);
      }
    }
    const sols = solveLatticeBeam(rawText, segments, trailingWs, edgesFrom, vocab, {
      beamSize: Math.max(8, topK + 4),
      topK: Math.max(2, topK)
    });
    const best = sols[0];
    const maxNegScore = -best.score;
    const expScores = sols.map((s) => Math.exp(Math.max(-20, -s.score - maxNegScore)));
    const sumExp = expScores.reduce((a, b) => a + b, 0);
    const confidence = Number((expScores[0] / Math.max(1e-9, sumExp)).toFixed(4));
    const margin = sols.length >= 2 ? Number((sols[1].score - sols[0].score).toFixed(3)) : 6;
    if (sols.length >= 2 && best.corrections.length > 0) {
      for (const corr of best.corrections) {
        const altsForSpan = [corr.replacement];
        for (const altSol of sols.slice(1)) {
          const matchingTok = altSol.tokens.find((t) => t.rawStart === corr.start && t.rawEnd === corr.end);
          if (matchingTok && !altsForSpan.includes(matchingTok.text)) {
            altsForSpan.push(matchingTok.text);
          }
        }
        corr.candidates = altsForSpan;
      }
    }
    const alternatives = sols.slice(0, Math.max(1, topK)).map((s, idx) => ({
      cleanText: s.cleanText,
      score: Number(s.score.toFixed(3)),
      tokens: s.tokens,
      confidence: Number((expScores[idx] / Math.max(1e-9, sumExp)).toFixed(4))
    }));
    return {
      ok: true,
      strategy: "trained-model",
      rawText,
      text: best.cleanText,
      cleanText: best.cleanText,
      changed: best.cleanText !== rawText,
      confidence,
      ambiguous: confidence < 0.72,
      margin,
      corrections: best.corrections,
      tokens: best.tokens,
      alternatives,
      elapsedMs: performance.now() - t0
    };
  }
  return {
    name: "trained-model",
    vocab,
    model,
    check,
    normalise: check,
    async close() {
    }
  };
}

// src/strategies/hybrid-core.mjs
function createHybridChecker({ vocab, joiners, model, neuralWeight = 0.55, symbolicWeight = 0.45 }) {
  async function check(text, { topK = 2 } = {}) {
    const t0 = performance.now();
    const rawText = String(text ?? "");
    const { segments, trailingWs } = segmentText(rawText, vocab);
    if (segments.length === 0) {
      return {
        ok: true,
        strategy: "hybrid",
        rawText,
        text: rawText,
        cleanText: rawText,
        changed: false,
        confidence: 1,
        ambiguous: false,
        margin: null,
        corrections: [],
        tokens: [],
        alternatives: [{ cleanText: rawText, confidence: 1 }],
        elapsedMs: performance.now() - t0
      };
    }
    const edgesFrom = generateCandidateEdges(segments, vocab, { allowRealWord: true, joiners });
    const hasBranching = edgesFrom.some((list) => list.length > 1) || segments.some((s) => s.shiftHoldTypo);
    if (!hasBranching) {
      const tokens = segments.map((s) => ({
        text: s.text,
        rawText: s.text,
        rawStart: s.start,
        rawEnd: s.end,
        op: s.kind === "PUNCT" ? "punct" : s.protected ? "pass_through" : "keep",
        editCost: 0
      }));
      return {
        ok: true,
        strategy: "hybrid",
        rawText,
        text: rawText,
        cleanText: rawText,
        changed: false,
        confidence: 0.995,
        ambiguous: false,
        margin: null,
        corrections: [],
        tokens,
        alternatives: [{ cleanText: rawText, confidence: 0.995 }],
        elapsedMs: performance.now() - t0
      };
    }
    if (model) {
      const singleLogZ = new Float64Array(edgesFrom.length);
      for (let i2 = 0; i2 < edgesFrom.length; i2++) {
        const list = edgesFrom[i2];
        const singles = list.filter((e) => e.endSeg === i2);
        if (singles.length <= 1 && list.length <= 1) continue;
        const maxSubFreq = singles.reduce(
          (mx, e) => e.editInfo?.kind === "sub" ? Math.max(mx, e.editInfo.freq || 0) : mx,
          0
        );
        let maxL = -Infinity;
        for (const edge of singles) {
          let logit = scoreFeaturesWithModel(extractEdgeFeatures(edge, segments, vocab), model);
          if (edge.editInfo?.kind === "doubled" && (edge.editInfo.freq || 0) >= Math.max(500, 4 * maxSubFreq)) {
            logit += 1.8;
          }
          if (edge.editInfo?.kind === "ins" && edge.editInfo.sameFirst && (edge.editInfo.freq || 0) >= Math.max(1e4, 4 * maxSubFreq)) {
            logit += 0.9;
          }
          edge.neuralLogit = logit;
          if (edge.neuralLogit > maxL) maxL = edge.neuralLogit;
        }
        let sumExp2 = 0;
        for (const edge of singles) sumExp2 += Math.exp(edge.neuralLogit - maxL);
        const logZ = maxL + Math.log(Math.max(1e-12, sumExp2));
        singleLogZ[i2] = logZ;
        for (const edge of singles) {
          const nll = Math.max(0, logZ - edge.neuralLogit);
          edge.cost = symbolicWeight * edge.cost + neuralWeight * (nll * 2.5);
        }
      }
      for (let i2 = 0; i2 < edgesFrom.length; i2++) {
        for (const edge of edgesFrom[i2].filter((e) => e.endSeg > i2)) {
          const logit = scoreFeaturesWithModel(extractEdgeFeatures(edge, segments, vocab), model);
          let refLogZ = singleLogZ[i2];
          if (!refLogZ) {
            const s0 = edgesFrom[i2].find((e) => e.endSeg === i2);
            const l0 = s0 ? scoreFeaturesWithModel(extractEdgeFeatures(s0, segments, vocab), model) : 0;
            const m = Math.max(logit, l0);
            refLogZ = m + Math.log(Math.exp(logit - m) + Math.exp(l0 - m));
          }
          const nll = Math.max(0, refLogZ - logit);
          edge.cost = symbolicWeight * edge.cost + neuralWeight * (nll * 2.5);
        }
      }
    }
    const effTopK = Math.max(3, topK);
    const sols = solveLatticeBeam(rawText, segments, trailingWs, edgesFrom, vocab, {
      beamSize: Math.max(10, effTopK + 4),
      topK: effTopK
    });
    const best = sols[0];
    const maxNegScore = -best.score;
    const expScores = sols.map((s) => Math.exp(Math.max(-20, -s.score - maxNegScore)));
    const sumExp = expScores.reduce((a, b) => a + b, 0);
    const confidence = Number((expScores[0] / Math.max(1e-9, sumExp)).toFixed(4));
    const margin = sols.length >= 2 ? Number((sols[1].score - sols[0].score).toFixed(3)) : 8;
    const ambiguous = sols.length >= 2 && margin < 0.85;
    if (sols.length >= 2 && best.corrections.length > 0) {
      for (const corr of best.corrections) {
        const altsForSpan = [corr.replacement];
        for (const altSol of sols.slice(1)) {
          const matchingTok = altSol.tokens.find((t) => t.rawStart === corr.start && t.rawEnd === corr.end);
          if (matchingTok && !altsForSpan.includes(matchingTok.text)) {
            altsForSpan.push(matchingTok.text);
          }
        }
        corr.candidates = altsForSpan;
      }
    }
    const alternatives = sols.slice(0, Math.max(1, topK)).map((s, idx) => ({
      cleanText: s.cleanText,
      score: Number(s.score.toFixed(3)),
      tokens: s.tokens,
      confidence: Number((expScores[idx] / Math.max(1e-9, sumExp)).toFixed(4))
    }));
    return {
      ok: true,
      strategy: "hybrid",
      rawText,
      text: best.cleanText,
      cleanText: best.cleanText,
      changed: best.cleanText !== rawText,
      confidence,
      ambiguous,
      margin,
      corrections: best.corrections,
      tokens: best.tokens,
      alternatives,
      elapsedMs: performance.now() - t0
    };
  }
  return {
    name: "hybrid",
    vocab,
    model,
    check,
    normalise: check,
    async close() {
    }
  };
}

// src/align.mjs
function unquoteSop(v) {
  const s = String(v ?? "");
  if (s.startsWith('"') && s.endsWith('"')) {
    try {
      return JSON.parse(s);
    } catch {
      return s.slice(1, -1);
    }
  }
  return s;
}
function fmtSopValue(v) {
  const s = String(v ?? "");
  if (!s || /[\s"$@]/.test(s) || !/^[A-Za-z0-9_.:/-]+$/.test(s)) {
    return JSON.stringify(s);
  }
  return s;
}
function buildCleanToRawAlignment(cleanText, spellTokens) {
  const entries = [];
  let cursor = 0;
  for (const tok of spellTokens ?? []) {
    if (!tok?.text) continue;
    const idx = cleanText.indexOf(tok.text, cursor);
    if (idx < 0) continue;
    entries.push({
      cleanStart: idx,
      cleanEnd: idx + tok.text.length,
      cleanText: tok.text,
      rawStart: tok.rawStart,
      rawEnd: tok.rawEnd,
      rawText: tok.rawText,
      op: tok.op
    });
    cursor = idx + tok.text.length;
  }
  return entries;
}
function mapCleanSpanToRaw(cleanSpan, cleanText, rawText, alignment) {
  if (!cleanSpan) return cleanSpan;
  if (rawText.includes(cleanSpan)) return cleanSpan;
  const idx = cleanText.indexOf(cleanSpan);
  if (idx < 0 || !alignment.length) return null;
  const end = idx + cleanSpan.length;
  let minRaw = Infinity;
  let maxRaw = -1;
  for (const e of alignment) {
    if (e.cleanEnd <= idx || e.cleanStart >= end) continue;
    if (e.rawStart < minRaw) minRaw = e.rawStart;
    if (e.rawEnd > maxRaw) maxRaw = e.rawEnd;
  }
  if (minRaw < Infinity && maxRaw > minRaw) {
    return rawText.slice(minRaw, maxRaw);
  }
  return null;
}
var SURFACE_KEYS = /* @__PURE__ */ new Set([
  "words",
  "predicate",
  "sort_words",
  "family_words",
  "key_words",
  "name_words",
  "count_words",
  "measure_words",
  "asked_words",
  "code_words",
  "description"
]);
function regroundSopToRaw(sopText, { rawText, cleanText, spellTokens, parse }) {
  if (!sopText || rawText === cleanText) return sopText;
  const alignment = buildCleanToRawAlignment(cleanText, spellTokens);
  let wires;
  try {
    wires = parse(sopText);
  } catch {
    return sopText;
  }
  const outLines = [];
  for (const w of wires) {
    const pairs = [];
    let hasWords = false;
    let sortVal = null;
    let hasSortWords = false;
    let constraintVals = [];
    for (const [k, vals] of Object.entries(w.attrs)) {
      if (k === "words") hasWords = true;
      if (k === "sort") sortVal = unquoteSop(vals[0]);
      if (k === "sort_words") hasSortWords = true;
      if (k === "value") constraintVals = vals.map(unquoteSop);
      for (const rawV of vals) {
        if (String(rawV).startsWith("$")) {
          pairs.push([k, rawV, true]);
          continue;
        }
        const v = unquoteSop(rawV);
        const isSurface = SURFACE_KEYS.has(k) || k === "text" && (w.type === "w.request.filler" || w.type === "w.request.unread");
        if (isSurface) {
          const mapped = mapCleanSpanToRaw(v, cleanText, rawText, alignment);
          if (mapped && rawText.includes(mapped)) {
            pairs.push([k, mapped, false]);
          } else if (rawText.includes(v)) {
            pairs.push([k, v, false]);
          }
        } else {
          pairs.push([k, rawV, true]);
        }
      }
    }
    if (w.type === "w.request.target" && sortVal && !hasSortWords && !new RegExp(`\\b${sortVal.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}e?s?\\b`, "i").test(rawText)) {
      const mappedSort = mapCleanSpanToRaw(sortVal, cleanText, rawText, alignment);
      if (mappedSort && rawText.includes(mappedSort)) {
        pairs.push(["sort_words", mappedSort, false]);
      }
    }
    if (w.type === "w.request.constraint" && !hasWords && constraintVals.length > 0) {
      const missingVal = constraintVals.find((cv) => cv && !rawText.toLowerCase().includes(cv.toLowerCase()));
      if (missingVal) {
        const mappedVal = mapCleanSpanToRaw(missingVal, cleanText, rawText, alignment);
        if (mappedVal && rawText.includes(mappedVal) && mappedVal !== missingVal) {
          pairs.push(["words", mappedVal, false]);
        }
      }
    }
    const body = pairs.map(([k, v, rawAtom]) => `${k}=${rawAtom ? v : fmtSopValue(v)}`).join(" ");
    outLines.push(`@${w.id} ${w.type}${body ? " " + body : ""}`);
  }
  return outLines.join("\n");
}
function originalEvidence(report, original, corrections) {
  let shift = 0;
  const edits = (corrections ?? []).map((c) => {
    const begin = c.start + shift;
    const after = begin + c.replacement.length;
    shift += c.replacement.length - (c.end - c.start);
    const space = c.replacement.indexOf(" ");
    const cut = space > 0 && c.replacement.slice(0, space) + c.replacement.slice(space + 1) === original.slice(c.start, c.end) ? begin + space : void 0;
    return { begin, after, start: c.start, end: c.end, cut };
  });
  function project(point, isEnd) {
    let offset = 0;
    for (const e of edits) {
      if (point <= e.begin) break;
      if (point < e.after) {
        if (e.cut !== void 0) return e.start + point - e.begin - Number(point > e.cut);
        return isEnd ? e.end : e.start;
      }
      offset = e.end - e.after;
    }
    return point + offset;
  }
  return {
    ...report,
    tokens: (report.tokens ?? []).map((t) => {
      const originalStart = project(t.start, false);
      const originalEnd = project(t.end, true);
      return { ...t, originalStart, originalEnd, originalText: original.slice(originalStart, originalEnd) };
    }),
    spans: (report.spans ?? []).map((s) => ({
      ...s,
      originalRanges: (s.ranges ?? []).map(([a, b]) => [project(a, false), project(b, true)])
    }))
  };
}

// src/browser.mjs
var strategies = /* @__PURE__ */ new Map([
  ["naive", createNaiveChecker],
  ["world-symspell", createWorldSymSpellChecker],
  ["trained-model", createTrainedModelChecker],
  ["hybrid", createHybridChecker]
]);
var loadedAssets = /* @__PURE__ */ new WeakSet();
var defaultJoiners = /* @__PURE__ */ new Set(["and", "or", "then", "but", "plus"]);
function listStrategies() {
  return [...strategies.keys()];
}
async function loadSpellAssets(source = new URL("./spell-assets.zip", import.meta.url)) {
  if (loadedAssets.has(source)) return source;
  let bytes;
  if (source instanceof Uint8Array || source instanceof ArrayBuffer) {
    bytes = new Uint8Array(source.buffer ?? source, source.byteOffset, source.byteLength);
  } else {
    const response = source instanceof Response ? source : await fetch(source);
    if (!response.ok) throw new Error(`Unable to load spell assets (HTTP ${response.status})`);
    bytes = new Uint8Array(await response.arrayBuffer());
  }
  const entries = unzipSync(bytes);
  const decoder = new TextDecoder();
  function read(name, required = true) {
    const entry = entries[name];
    if (required && !entry) throw new Error(`Spell asset archive is missing ${name}`);
    return entry ? decoder.decode(entry) : "";
  }
  const manifest = JSON.parse(read("manifest.json"));
  if (manifest.format !== "symbolic-spell" || manifest.version !== 1) {
    throw new Error("Unsupported spell asset archive format");
  }
  const knowledge = JSON.parse(read("knowledge.json"));
  const { knownMisspellings, joiners } = JSON.parse(read("rules.json"));
  const model = JSON.parse(read("models/char-ctx-reranker.json"));
  const english = parseEnglishResources({
    dictionary: read("english/dictionary.txt"),
    frequency: read("english/frequency.txt"),
    bigrams: read("english/bigrams.txt", false)
  });
  if (entries["english/context.json"]) english.context = JSON.parse(read("english/context.json"));
  const assets = {
    knowledge: { ...knowledge, knownMisspellings: new Map(knownMisspellings), joiners },
    english,
    model
  };
  loadedAssets.add(assets);
  return assets;
}
async function createSpellChecker({
  strategy = "hybrid",
  assets,
  vocab,
  model,
  joiners,
  ...options
} = {}) {
  const factory = strategies.get(strategy);
  if (!factory) {
    throw new Error(`Unknown browser spelling strategy "${strategy}". Available: ${listStrategies().join(", ")}`);
  }
  const usesModel = strategy === "hybrid" || strategy === "trained-model";
  const resources = !vocab || usesModel && model === void 0 ? await loadSpellAssets(assets) : null;
  if (vocab && typeof vocab.lookup !== "function") {
    vocab = buildSpellVocab(vocab);
  } else if (!vocab && strategy === "naive") {
    const { lowercaseWords, titleOnlyWords, frequencies } = resources.english;
    vocab = buildSpellVocab({
      words: lowercaseWords,
      exactOnlyWords: titleOnlyWords,
      frequencies,
      includeInformal: false
    });
  } else if (!vocab) {
    vocab = buildWorldVocabFromResources(resources.knowledge, resources.english, options);
    joiners ??= resources.knowledge.joiners;
  }
  model = model === void 0 ? resources?.model : model;
  if (strategy === "trained-model" && !model) throw new Error("The trained-model strategy requires a model");
  return factory({ ...options, vocab, joiners: new Set(joiners ?? defaultJoiners), model });
}
export {
  analyzeEdit,
  buildCleanToRawAlignment,
  buildSpellVocab,
  createSpellChecker,
  damerauLevenshtein,
  isProductiveMorphology,
  listStrategies,
  loadSpellAssets,
  mapCleanSpanToRaw,
  originalEvidence,
  phoneticSkeleton,
  preserveCase,
  regroundSopToRaw,
  segmentText
};
