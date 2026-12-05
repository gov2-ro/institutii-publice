import csv, sys, re, json, hashlib
from collections import Counter, defaultdict
sys.path.insert(0, "/Users/pax/devbox/gov2/institutii-publice/scripts")
import consolidate as C
ROOT = C.ROOT
idx = C.load_siruta_index()
rows = list(csv.DictReader(open("institutii.csv", encoding="utf-8")))
seap = {r["cui"]: r for r in csv.DictReader(open(ROOT/"data/seap/authorities.csv", encoding="utf-8"))}
mf = {r["cui"]: r for r in csv.DictReader(open(ROOT/"data/lookup/status.csv", encoding="utf-8"))}
post = {r["slug"]: r for r in csv.DictReader(open(ROOT/"data/posturi/employers.csv", encoding="utf-8"))}
sir = list(csv.DictReader(open(C.SIRUTA_DIR/"siruta-2025.csv", encoding="utf-8-sig")))
# villages: NIV 3, TIP != 6, key by county code
code_county = idx["county_of"]
villages = defaultdict(set)  # (county code, key) -> village codes
for r in sir:
    if r["NIV"].strip() == "3" and r["TIP"].strip() != "6":
        cc = code_county.get(r["SIRSUP"].strip())
        if cc: villages[(cc, C.siruta_key(r["DENLOC"]))].add(r["SIRUTA"].strip())
def county_code(county):
    k = C.siruta_drop_first_word(C.siruta_key(county), ("judetul", "municipiul"))
    return idx["county_keys"].get(k)
def place(loc, county):
    """-> (code or '', is_village)"""
    if not loc or not county: return "", False
    st, code, *_ = C.siruta_match(loc, county, idx)
    if st == "matched": return code, False
    cc = county_code(county)
    k = C.siruta_drop_first_word(C.siruta_key(loc), C.SIRUTA_TYPE_WORDS)
    return "", bool(cc and (cc, k) in villages)

def cifs(r): return [x for x in (r["cif"], r["cif_tva"]) if x]
def m_seap(r):
    for c in cifs(r):
        s = seap.get(c)
        if s and s["locality"]:
            return (s["locality"], r["county"] or s["county"])
def m_mf(r):
    for c in cifs(r):
        s = mf.get(c)
        if s and s["locality"]:
            return (s["locality"], r["county"] or s["county"])
def m_post(r):
    for sl in [x.strip() for x in r["posturi_slugs"].split("|") if x.strip()]:
        s = post.get(sl)
        if s and s["locality"]:
            return (s["locality"], r["county"] or s["county"])
KIND = {"scoala","gradinita","liceul","colegiul","primaria","politia","spitalul","caminul","biblioteca","dispensarul","scolii"}
MARK = re.compile(r"\b(?:comuna|comunei|com|orasul|orasului|oras|municipiul|municipiului|mun)\b (.+)$")
def tail_match(words, county, longest_first=True, anchor_end=True):
    n = len(words)
    for L in range(min(3, n), 0, -1):
        cand = " ".join(words[-L:]) if anchor_end else " ".join(words[:L])
        st, code, *_ = C.siruta_match(cand, county, idx)
        if st == "matched": return code
    return ""
def n_v1(r):
    if not r["county"]: return None
    w = C.siruta_key(r["name"]).split()
    if len(w) < 3 or w[0] not in KIND: return None
    return tail_match(w[1:], r["county"]) or None
def n_v2(r):
    if not r["county"]: return None
    m = MARK.search(C.siruta_key(r["name"]))
    if not m: return None
    return tail_match(m.group(1).split(), r["county"], anchor_end=False) or None

def run_loc(fn, r):
    v = fn(r)
    if not v: return None, False, None
    code, vil = place(*v)
    return code or None, vil, v
methods = {"a_seap": lambda r: run_loc(m_seap, r), "b_mf": lambda r: run_loc(m_mf, r), "c_posturi": lambda r: run_loc(m_post, r),
           "d1_name_kind_tail": lambda r: (n_v1(r), False, None), "d2_name_marker": lambda r: (n_v2(r), False, None)}
known = [r for r in rows if r["siruta"]]
nouat = [r for r in rows if not r["uat"]]
out = {}
res_yield = defaultdict(dict)
for name, fn in methods.items():
    given = same = withval = vil = 0; wrong = []
    for r in known:
        c, v, val = fn(r)
        if val is not None or c: withval += 1
        if c:
            given += 1
            if c == r["siruta"]: same += 1
            elif len(wrong) < 30 or True: wrong.append((r["county"], r["name"], r["siruta"], c, val))
        if v and not c: vil += 1
    ycode = Counter(); yvil = 0; yval = 0; bykind = Counter(); bycat = Counter()
    for r in nouat:
        c, v, val = fn(r)
        if val is not None or c: yval += 1
        if v and not c: yvil += 1
        if c:
            res_yield[r["id"]][name] = c
            bykind[r["id"][0]] += 1; bycat[r["category"]] += 1
    out[name] = dict(test_n=len(known), has_value=withval, given=given, same=same, wrong=wrong, test_villages=vil,
                     yield_value=yval, yield_codes=sum(bykind.values()), yield_villages=yvil, bykind=bykind, bycat=bycat)
# combos
dis = []; union = Counter(); anyc = 0; uk = Counter(); uc = Counter()
byid = {r["id"]: r for r in nouat}
for i, d in res_yield.items():
    cs = set(d.values())
    if len(cs) > 1: dis.append((byid[i]["county"], byid[i]["name"], d))
    else:
        anyc += 1; uk[i[0]] += 1; uc[byid[i]["category"]] += 1
overlap = Counter(tuple(sorted(d)) for d in res_yield.values())
# disagreement on test set between methods
tdis = 0
for r in known:
    cs = set()
    for n, fn in methods.items():
        c = fn(r)[0]
        if c: cs.add(c)
    if len(cs) > 1: tdis += 1
# union precision on test set (agreeing codes only)
ug = us = 0
for r in known:
    cs = set(fn(r)[0] for fn in methods.values()) - {None}
    if len(cs) == 1:
        ug += 1; us += (next(iter(cs)) == r["siruta"])
def sha(p): return hashlib.sha256(open(p,"rb").read()).hexdigest()
import pickle
pickle.dump(dict(out=out, dis=dis, anyc=anyc, uk=uk, uc=uc, overlap=overlap, tdis=tdis, ug=ug, us=us, n_no=len(nouat),
   shas={str(p): sha(p) for p in [ROOT/"data/seap/authorities.csv", ROOT/"data/lookup/status.csv", ROOT/"data/posturi/employers.csv", C.SIRUTA_DIR/"siruta-2025.csv", "institutii.csv"]}), open("res.pkl","wb"))
for n,o in out.items():
    print(n, {k:v for k,v in o.items() if k not in("wrong",)})
    for w in o["wrong"][:30]: print("   W", w)
print("dis",len(dis), dis[:20]); print(overlap); print("unique-code yield",anyc,uk,uc); print("test dis",tdis,"union",ug,us)
