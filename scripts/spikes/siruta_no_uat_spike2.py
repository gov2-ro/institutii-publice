import csv, sys, re, hashlib
from collections import Counter, defaultdict
sys.path.insert(0, "/Users/pax/devbox/gov2/institutii-publice/scripts")
import consolidate as C
ROOT = C.ROOT
idx = C.load_siruta_index()
rows = list(csv.DictReader(open("institutii.csv", encoding="utf-8")))
mf = {r["cui"]: r for r in csv.DictReader(open(ROOT/"data/lookup/status.csv", encoding="utf-8"))}
sir = list(csv.DictReader(open(C.SIRUTA_DIR/"siruta-2025.csv", encoding="utf-8-sig")))
denloc = {r["SIRUTA"].strip(): r["DENLOC"] for r in sir}
def half(r): return "tune" if int(hashlib.sha1(r["id"].encode()).hexdigest()[0], 16) < 8 else "test"
known = [r for r in rows if r["siruta"] and r["county"] != "Bucuresti"]
nouat = [r for r in rows if not r["uat"]]
code_county = idx["county_of"]
villages = defaultdict(set); village_up = {}
for r in sir:
    if r["NIV"].strip() == "3" and r["TIP"].strip() != "6":
        cc = code_county.get(r["SIRSUP"].strip())
        if cc:
            villages[(cc, C.siruta_key(r["DENLOC"]))].add(r["SIRUTA"].strip())
            village_up[r["SIRUTA"].strip()] = r["SIRSUP"].strip()
def county_code(county):
    return idx["county_keys"].get(C.siruta_drop_first_word(C.siruta_key(county), ("judetul", "municipiul")))
def match(s, county):
    st, code, *_ = C.siruta_match(s, county, idx)
    return code if st == "matched" else ""
KIND = {"scoala","gradinita","liceul","colegiul","primaria","politia","spitalul","caminul","biblioteca","dispensarul","scolii"}
def tail_match(words, county):
    for L in range(min(3, len(words)), 0, -1):
        c = match(" ".join(words[-L:]), county)
        if c: return c
    return ""
MARK = re.compile(r"\b(?:comuna|comunei|com|orasul|orasului|oras|municipiul|municipiului|mun)\b (.+)$")
def d2(r):
    if not r["county"]: return None
    m = MARK.search(C.siruta_key(r["name"]))
    if not m: return None
    w = m.group(1).split()
    for L in range(min(3, len(w)), 0, -1):
        c = match(" ".join(w[:L]), r["county"])
        if c: return c
    return None
def d1_base(r):
    if not r["county"]: return None
    w = C.siruta_key(r["name"]).split()
    if len(w) < 3 or w[0] not in KIND: return None
    return tail_match(w[1:], r["county"]) or None
def evaluate(fn, pool, which=None):
    g=s=0; wrong=[]
    for r in pool:
        if which and half(r)!=which: continue
        c=fn(r)
        if c:
            g+=1
            if c==r["siruta"]: s+=1
            else: wrong.append((r["county"], r["name"], r["siruta"], c))
    return g,s,wrong
FIRST = set("""stefan george mihai nicolae eftimie anghel ioan ion avram bogdan constantin vasile alexandru gheorghe gheorghi petru pavel
traian aurel octavian dimitrie dumitru emil iosif iuliu lucian liviu mircea neagoe nicolaie radu spiru titu victor vlad vladimir
andrei alexandru-ioan grigore cezar camil ilie ovidiu matei miron romulus sever teodor tudor zaharia elena maria ana anton
benedek avraam apostol aron atanasie ciprian cornel corneliu decebal dinu doru eugen florea gabriel horia iancu iosif lazar
marin mihail nichifor octav olimpiu pamfil paul sabin simion sofian stelian virgil vintila ladislau sfantul sf general generalul
doctor dr profesor prof ing inginer episcop mitropolit patriarh regele regina printul domnul domnitorul voievod""".split())
KDROP = {"medicilor","asistentilor"}
def county_parts(county):
    cc = county_code(county)
    names = {C.siruta_key(county)}
    for r in [x for x in idx["county_keys"].items() if x[1]==cc]: names.add(r[0])
    return names
CW = {"jud","judet","judetul","j"}
def strip_county(w, county):
    """Remove a trailing county part: 'jud/judet/judetul' alone, or with the county name or code after it. Repeated."""
    w = list(w); names = county_parts(county); cc = county_code(county)
    ch = True
    while ch and w:
        ch = False
        if w[-1] in CW: w.pop(); ch = True; continue
        for n in names | {cc.lower()}:
            nw = n.split()
            if len(w) > len(nw) and w[-len(nw):] == nw and w[-len(nw)-1] in CW:
                w = w[:len(w)-len(nw)-1]; ch = True; break
    return w
def d1fix(r, person=True, strip=True):
    if not r["county"]: return None
    w = C.siruta_key(r["name"]).split()
    if strip: w = strip_county(w, r["county"])
    if len(w) < 3 or w[0] not in KIND: return None
    if w[1] in KDROP: return None
    rest = w[1:]
    for L in range(min(3, len(rest)), 0, -1):
        c = match(" ".join(rest[-L:]), r["county"])
        if c:
            if person:
                before = rest[-L-1] if len(rest) > L else None
                if before in FIRST or rest[-L] in FIRST: return None
            return c
    return None
def mf_loc(r):
    for c in [x for x in (r["cif"], r["cif_tva"]) if x]:
        s = mf.get(c)
        if s and s["locality"]: return (s["locality"], r["county"] or s["county"])
def b_raw(r):
    v = mf_loc(r)
    if not v or not v[1]: return None
    return match(*v) or None
def b_village(r):
    """village via SIRSUP, unique key in county"""
    v = mf_loc(r)
    if not v or not v[1]: return None
    if match(*v): return None
    cc = county_code(v[1])
    k = C.siruta_drop_first_word(C.siruta_key(v[0]), C.SIRUTA_TYPE_WORDS)
    vs = villages.get((cc, k)) if cc else None
    if vs and len(vs) == 1:
        up = village_up[next(iter(vs))]
        return up if up in code_county and code_county[up]==cc else None
    return None

# ---- run -------------------------------------------------------------------------------------------------------
B_CATS = {"Educație", "Servicii publice locale și regii", "Asistență socială și muncă", "Cultură, sport și tineret"}
def b_fix(r):
    return b_raw(r) if r["category"] in B_CATS else None
def b_vil(r):
    return b_village(r) if r["category"] in B_CATS else None
def sample(fn, pool, n=30, seed="spike2"):
    ys = [r for r in pool if fn(r)]
    ys.sort(key=lambda r: hashlib.sha1((seed + r["id"]).encode()).hexdigest())
    return ys[:n]
def report(title, fn, extra=None):
    print("##", title)
    for h in ("tune", "test"):
        g, s, w = evaluate(fn, known, h)
        print(f"  {h}: given {g}, same {s}, precision {100*s/g:.2f} %" if g else f"  {h}: none")
        if h == "test":
            for x in w[:40]: print("   WRONG", x)
    g, s, w = evaluate(fn, known)
    print(f"  both: given {g}, same {s}, {100*s/g:.2f} %" if g else "")
if __name__ == "__main__":
    report("d1-fix", d1fix); report("d1 base (spike 1)", d1_base)
    report("b-fix", b_fix); report("b raw (no category)", b_raw); report("b village", b_vil)
    ynb = [r for r in nouat if r["county"] != "Bucuresti"]
    print("nouat", len(nouat), "outside Bucuresti", len(ynb), "no county", sum(1 for r in nouat if not r["county"]))
    for name, fn in [("d1fix", d1fix), ("d1 base", d1_base), ("d2", d2), ("b-fix", b_fix), ("b village", b_vil)]:
        ys = [r for r in ynb if fn(r)]
        print(name, "yield outside Bucuresti", len(ys), "by id kind", dict(Counter(r["id"][0] for r in ys)), "by cat", Counter(r["category"] for r in ys).most_common(6))
    # overlap with d2
    d1y = [r for r in ynb if d1fix(r)]
    both = [r for r in d1y if d2(r)]
    dis = [r for r in both if d1fix(r) != d2(r)]
    print("d1fix yield", len(d1y), "also coded by d2", len(both), "disagree", len(dis), "d1 new (d2 empty)", len(d1y) - len(both))
    for r in dis: print("   DIS", r["county"], r["name"], d1fix(r), d2(r))
    d1new = [r for r in d1y if not d2(r)]
    # b vs d2 / d1
    for nm, fn in [("b-fix", b_fix), ("b village", b_vil)]:
        ys = [r for r in ynb if fn(r)]
        ov2 = [r for r in ys if d2(r)]; ov1 = [r for r in ys if d1fix(r)]
        print(nm, "overlap d2", len(ov2), "dis", sum(fn(r) != d2(r) for r in ov2), "overlap d1fix", len(ov1), "dis", sum(fn(r) != d1fix(r) for r in ov1))
        new = [r for r in ys if not d2(r) and not d1fix(r)]
        print(nm, "new (no d1fix, no d2)", len(new))
    allc = [r for r in ynb if d2(r) or d1fix(r) or b_fix(r)]
    print("union d2|d1fix|b-fix", len(allc))
    print("d1 new sample:")
    for r in sample(lambda r: d1fix(r) and not d2(r), ynb): print("  S1", r["id"], "|", r["name"], "|", r["county"], "|", d1fix(r), denloc.get(d1fix(r)))
    print("b-fix sample:")
    for r in sample(b_fix, ynb): print("  SB", r["id"], "|", r["name"], "|", r["county"], "|", b_fix(r), denloc.get(b_fix(r)), "| MF", mf_loc(r)[0])
    print("b village sample:")
    for r in sample(b_vil, ynb): print("  SV", r["id"], "|", r["name"], "|", r["county"], "|", b_vil(r), denloc.get(b_vil(r)), "| MF", mf_loc(r)[0])
