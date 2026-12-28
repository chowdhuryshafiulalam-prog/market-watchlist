"""Watchlist publisher. Python 3.10+, standard library only."""
import argparse, csv, io, json, math, os, re, shutil, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, date
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
LATEST = ROOT / "data/latest.json"
CFG = json.loads((ROOT / "config/universe.json").read_text("utf8"))
TIERS = {s:t for t, symbols in CFG["tiers"].items() for s in symbols}
NOW = datetime.now(timezone.utc)
CHECKS = "news trade skip price chart".split()

def require(ok, message):
    if not ok:
        raise ValueError(message)

def stamp(value):
    require(isinstance(value,str) and re.fullmatch(
        r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?Z",value), "Use UTC ISO time with seconds and Z")
    dt = datetime.fromisoformat(value[:-1]+"+00:00")
    require(dt <= datetime.now(timezone.utc), "Future timestamp")
    return dt

def age(value):
    return (NOW-stamp(value)).total_seconds()/3600

def number(v):
    require(type(v) in (int,float) and math.isfinite(v) and 0<v<1e9, "Invalid USD price")
    return v

def fields(row, allowed):
    require(isinstance(row,dict) and set(row)<=set(allowed.split()), "Unknown field or invalid object")

def strings(row):
    require(isinstance(row,dict) and all(isinstance(x,str) for x in row.values()), "Expected text fields")

def validate(d, publishing=False):
    fields(d,"asOf title subtitle meta picks news screener sources quotes")
    for key in ("picks","news","sources","screener"):
        require(isinstance(d.setdefault(key,[]),list), key+" must be an array")
    strings(d.setdefault("meta",{}))
    strings({k:d.get(k,"") for k in ("title","subtitle")})
    require(isinstance(d.setdefault("quotes",{}),dict),"Expected quotes object")
    require(d["screener"] or d["quotes"] or not publishing, "Empty snapshot")
    if d.get("asOf") is None:
        require(not any(d[k] for k in ("picks","news","screener","sources","meta")), "Missing editorial asOf")
        d["asOf"]=None
    else:
        hours=age(d["asOf"])
        if hours>=CFG["staleHours"]:
            require(not publishing,"Stale editorial import")
            print("STALE editorial snapshot")
    for s in d["sources"]:
        strings(s)
        require(s["url"].startswith("https://") and s["title"],"Invalid source")
    def citation(obj):
        if "sourceIdx" in obj:
            i=obj["sourceIdx"]
            require(type(i)==int and 1<=i<=len(d["sources"]), "Invalid source number")
        strings({k:v for k,v in obj.items() if k!="sourceIdx"})
    for item in d["news"]:
        citation(item)
        require(item.get("text"),"Missing headline")
    seen=set()
    for r in d["screener"]:
        fields(r,"ticker tier news trade skip price chart score status verdict earnings")
        t=r["ticker"]
        require(t in TIERS and t not in seen and r.get("tier",TIERS[t])==TIERS[t],"Duplicate, unknown ticker or wrong tier")
        seen.add(t)
        r["tier"]=TIERS[t]
        require(all(r.get(k,"-") in ["✓","!","✕","-"] for k in CHECKS),"Invalid check")
        if "score" in r:
            require(type(r["score"]) is int and 0<=r["score"]<=5,"Invalid score")
        strings({k:v for k,v in r.items() if k!="score"})
        if r.get("earnings"):
            require(date.fromisoformat(r["earnings"]).isoformat()==r["earnings"],"Invalid earnings date")
    require(len(d["picks"])<=3,"Maximum three picks")
    picked=set()
    for p in d["picks"]:
        t=p["ticker"]
        require(t in seen and t not in picked and t!=CFG["benchmark"],"Invalid pick")
        picked.add(t)
        strings({k:v for k,v in p.items() if k not in ("details","options")})
        strings(p.get("details",{}))
        citation(p.get("options",{}))
        for k in ("priorClose","exitRight","exitWrong"):
            if k in p:
                require(re.fullmatch(r"\$?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?",p[k]),"Invalid plan price")
                number(float(p[k].replace("$","").replace(",","")))
    for t,q in d["quotes"].items():
        fields(q,"value asOf source")
        require(t in TIERS and isinstance(q["source"],str) and q["source"].strip(),"Invalid quote source or ticker")
        number(q["value"])
        if age(q["asOf"])>=CFG["staleHours"]:
            print("STALE quote",t)
            require(not publishing,"Stale quote import")
    return d

def parse(raw):
    raw=raw.lstrip("\ufeff").strip()
    if raw.startswith("{"):
        return json.loads(raw)
    reader=csv.DictReader(io.StringIO(raw),strict=True)
    names=reader.fieldnames or []
    require(len(set(names))==len(names) and "ticker" in names and "asOf" in names,"CSV needs ticker and asOf")
    d={"quotes":{},"screener":[]}
    seen=set()
    for row in reader:
        require(None not in row and None not in row.values(),"Uneven CSV columns")
        r={k:v.strip() for k,v in row.items() if v.strip()}
        t=r["ticker"]
        require(t not in seen,"Duplicate CSV ticker")
        seen.add(t)
        ts=r.pop("asOf")
        if "close" in r:
            d["quotes"][t]={"value":float(r.pop("close")),"asOf":ts,"source":r.pop("source","Manual")}
        if set(r)-{"ticker","tier"}:
            require(d.setdefault("asOf",ts)==ts,"Use one editorial timestamp")
            if "score" in r:
                r["score"]=int(r["score"])
            d["screener"].append(r)
        else:
            require(t in d["quotes"],"Missing close or checks")
    return d

def fetch(t):
    try:
        req=Request("https://query1.finance.yahoo.com/v8/finance/chart/"+t+"?interval=1d&range=5d",
                    headers={"User-Agent":"MarketWatchlist/1.0"})
        with urlopen(req,timeout=6) as response:
            m=json.load(response)["chart"]["result"][0]["meta"]
        require(m["symbol"]==t and m["currency"]=="USD","Unexpected symbol or currency")
        ts=datetime.fromtimestamp(m["regularMarketTime"],timezone.utc).isoformat().replace("+00:00","Z")
        require(age(ts)<96,"Rejected old provider timestamp "+ts)
        if age(ts)>=CFG["staleHours"]:
            print(t,"stale reference only",ts)
        return t,{"value":number(m["regularMarketPrice"]),"asOf":ts,"source":"Yahoo Finance · regular market"}
    except Exception as exc:
        print(t,"unchanged:",type(exc).__name__,getattr(exc,"code",""),str(exc)[:90] if isinstance(exc,ValueError) else "")
        return t,None

def save(path,body):
    path.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.NamedTemporaryFile("w",encoding="utf8",dir=path.parent,delete=False) as tmp:
        tmp.write(body)
    os.replace(tmp.name,path)

def build():
    import tomllib
    from zipfile import ZipFile, ZIP_DEFLATED
    repo=os.environ.get("PUBLIC_REPO","")
    require(re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+",repo),"Set PUBLIC_REPO to the public GitHub owner/repo")
    out=ROOT/"public"
    (out/"config").mkdir(parents=True,exist_ok=True)
    for path in ("index.html","config/universe.json"):
        shutil.copyfile(ROOT/path,out/path)
    save(out/"_redirects",f"/data/latest.json https://raw.githubusercontent.com/{repo}/main/data/latest.json 200!\n")
    headers=tomllib.loads((ROOT/"netlify.toml").read_text("utf8"))["headers"]
    save(out/"_headers","".join(h["for"]+"\n"+"".join("  "+k+": "+v+"\n" for k,v in h["values"].items()) for h in headers))
    with ZipFile(ROOT/"watchlist-deploy.zip","w",ZIP_DEFLATED) as archive:
        for path in ("index.html","config/universe.json","_headers","_redirects"):
            archive.write(out/path,path)

def main():
    p=argparse.ArgumentParser()
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--import",dest="source")
    for flag in ("check","fetch","build"):
        g.add_argument("--"+flag,action="store_true")
    a=p.parse_args()
    old=validate(json.loads(LATEST.read_text("utf8")))
    if a.build:
        return build()
    if a.check:
        times=[q["asOf"] for q in old["quotes"].values()]
        if old["asOf"]:
            times.append(old["asOf"])
        require(all(age(ts)<CFG["staleHours"] for ts in times),"Stale data")
        print("Valid snapshot" if times else "Valid empty edition")
        return
    d=json.loads(json.dumps(old))
    if a.source:
        raw=sys.stdin.buffer.read() if a.source=="-" else Path(a.source).read_bytes()
        new=validate(parse(raw.decode("utf-8-sig")),True)
        if new["asOf"]:
            require(not old["asOf"] or stamp(new["asOf"])>=stamp(old["asOf"]),"Older edition")
            d={**new,"quotes":dict(old["quotes"])}
        for t,q in new["quotes"].items():
            require(t not in d["quotes"] or stamp(q["asOf"])>=stamp(d["quotes"][t]["asOf"]),"Older quote")
            d["quotes"][t]=q
    else:
        with ThreadPoolExecutor(max_workers=3) as pool:
            for t,q in pool.map(fetch,TIERS):
                prev=d["quotes"].get(t)
                if q and (not prev or (age(q["asOf"])<CFG["staleHours"] and stamp(q["asOf"])>stamp(prev["asOf"]))):
                    d["quotes"][t]=q
    if d==old:
        print("No newer data. Existing files retained.")
        return
    body=json.dumps(validate(d),ensure_ascii=False,allow_nan=False,indent=2)+"\n"
    save(ROOT/f"data/history/watchlist-{NOW.date()}.json",body)
    save(LATEST,body)
    print("Updated latest and UTC daily history.",len(d["quotes"]),"quotes total.")

if __name__=="__main__":
    try:
        main()
    except (ValueError,KeyError,TypeError,OverflowError,csv.Error,OSError) as e:
        sys.exit("Invalid input or file error: "+str(e).replace("\n"," ")[:150])
