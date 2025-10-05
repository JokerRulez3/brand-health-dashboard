
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Dict, Optional
from datetime import datetime, date
from dateutil import parser as dateparser
import pandas as pd
import numpy as np
import json
import os
import math

app = FastAPI(title="Brand Health Dashboard API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DATA = {
    "assets": None,  # pd.DataFrame
    "usage": None,   # pd.DataFrame
    "palettes": {},
    "weights": {"rights":0.25, "expiry":0.20, "usage":0.20, "color":0.20, "engagement":0.15},
    "last_overview": None
}

ROOT = os.path.dirname(os.path.dirname(__file__))

class Weights(BaseModel):
    rights: float
    expiry: float
    usage: float
    color: float
    engagement: float

def load_sample():
    assets = pd.read_csv(os.path.join(ROOT, "..", "sample", "assets.csv"))
    usage = pd.read_csv(os.path.join(ROOT, "..", "sample", "usage.csv"))
    with open(os.path.join(ROOT, "..", "sample", "palettes.json"), "r") as f:
        palettes = json.load(f)
    DATA["assets"] = assets
    DATA["usage"] = usage
    DATA["palettes"] = palettes

def rights_score(row):
    rh = str(row.get("rights_holder") or "").strip()
    lt = str(row.get("license_type") or "").strip()
    if (not rh) and (not lt):
        return 0.0
    if (not rh) or (not lt):
        return 0.5
    return 1.0

def expiry_score(row, today=None):
    today = today or pd.Timestamp(date.today())
    exp = str(row.get("expiry_date") or "").strip()
    if not exp:
        return 1.0
    try:
        d = pd.Timestamp(dateparser.parse(exp).date())
    except Exception:
        return 0.5
    days = (d - today).days
    if days <= 7:
        return 0.0
    elif days <= 30:
        return 0.2
    elif days <= 90:
        return 0.5
    else:
        return 1.0

def usage_percentiles(usage_df):
    # aggregate recent window (last 5 rows per asset)
    usage_df["date"] = pd.to_datetime(usage_df["date"])
    # For demo, just sum all
    agg = usage_df.groupby("asset_id").apply(lambda g: (g["views"].sum() + 2*g["downloads"].sum())).rename("score")
    # percentile rank 0..1
    if len(agg) == 0:
        return {}
    ranks = agg.rank(pct=True)
    return ranks.to_dict()

def engagement_slope(usage_df):
    # last 5 weeks slope on (views + 2*downloads)
    res = {}
    if usage_df.empty:
        return res
    usage_df["date"] = pd.to_datetime(usage_df["date"])
    for aid, g in usage_df.groupby("asset_id"):
        g = g.sort_values("date").tail(5)
        y = (g["views"] + 2*g["downloads"]).values
        if len(y) < 2:
            res[aid] = 0.5
            continue
        x = np.arange(len(y))
        m, b = np.polyfit(x, y, 1)
        # normalize slope with simple logistic-like transform
        norm = 1/(1 + np.exp(-m/50.0))
        res[aid] = float(norm)
    return res



# ---- Color utilities: sRGB -> Lab and CIEDE2000 ΔE ----
def _srgb_to_xyz(rgb):
    # rgb: array-like [0..255]
    r, g, b = [v/255.0 for v in rgb]
    def inv_gamma(u):
        return ((u+0.055)/1.055)**2.4 if u > 0.04045 else u/12.92
    r, g, b = inv_gamma(r), inv_gamma(g), inv_gamma(b)
    # sRGB D65
    x = r*0.4124564 + g*0.3575761 + b*0.1804375
    y = r*0.2126729 + g*0.7151522 + b*0.0721750
    z = r*0.0193339 + g*0.1191920 + b*0.9503041
    return x, y, z

def _xyz_to_lab(xyz):
    # D65 reference white
    Xn, Yn, Zn = 0.95047, 1.00000, 1.08883
    x, y, z = xyz[0]/Xn, xyz[1]/Yn, xyz[2]/Zn
    def f(t):
        return t**(1/3) if t > 0.008856 else (7.787*t + 16/116)
    fx, fy, fz = f(x), f(y), f(z)
    L = 116*fy - 16
    a = 500*(fx - fy)
    b = 200*(fy - fz)
    return L, a, b

def rgb_to_lab(rgb):
    return _xyz_to_lab(_srgb_to_xyz(rgb))

def ciede2000(Lab1, Lab2):
    # Implementation adapted from Sharma et al. 2005
    L1, a1, b1 = Lab1
    L2, a2, b2 = Lab2
    avg_L = (L1 + L2) / 2.0
    C1 = (a1**2 + b1**2) ** 0.5
    C2 = (a2**2 + b2**2) ** 0.5
    avg_C = (C1 + C2) / 2.0
    G = 0.5 * (1 - (avg_C**7 / (avg_C**7 + 25**7)) ** 0.5)
    a1p = (1 + G) * a1
    a2p = (1 + G) * a2
    C1p = (a1p**2 + b1**2) ** 0.5
    C2p = (a2p**2 + b2**2) ** 0.5
    avg_Cp = (C1p + C2p) / 2.0
    h1p = math.degrees(math.atan2(b1, a1p)) % 360
    h2p = math.degrees(math.atan2(b2, a2p)) % 360
    def dhp(h1, h2):
        d = h2 - h1
        if d > 180: d -= 360
        if d < -180: d += 360
        return d
    d_hp = dhp(h1p, h2p)
    d_Lp = L2 - L1
    d_Cp = C2p - C1p
    d_Hp = 2 * (C1p*C2p) ** 0.5 * math.sin(math.radians(d_hp/2))
    avg_Lp = (L1 + L2) / 2.0
    avg_hp = (h1p + h2p + (360 if abs(h1p - h2p) > 180 else 0)) / 2.0
    T = 1 - 0.17*math.cos(math.radians(avg_hp - 30)) + 0.24*math.cos(math.radians(2*avg_hp)) + 0.32*math.cos(math.radians(3*avg_hp + 6)) - 0.20*math.cos(math.radians(4*avg_hp - 63))
    S_L = 1 + (0.015*(avg_Lp - 50)**2) / math.sqrt(20 + (avg_Lp - 50)**2)
    S_C = 1 + 0.045*avg_Cp
    S_H = 1 + 0.015*avg_Cp*T
    delta_ro = 30 * math.exp(-((avg_hp - 275)/25)**2)
    R_C = 2 * (avg_Cp**7 / (avg_Cp**7 + 25**7)) ** 0.5
    R_T = - math.sin(math.radians(2*delta_ro)) * R_C
    k_L = k_C = k_H = 1
    dE = ((d_Lp/(k_L*S_L))**2 + (d_Cp/(k_C*S_C))**2 + (d_Hp/(k_H*S_H))**2 + R_T*(d_Cp/(k_C*S_C))*(d_Hp/(k_H*S_H))) ** 0.5
    return dE

def average_lab_from_thumbnail(asset_id:str):
    # Look for sample/thumbs/{id}.png
    thumb_path = os.path.join(ROOT, "..", "sample", "thumbs", f"{asset_id}.png")
    if not os.path.exists(thumb_path):
        return None
    from PIL import Image
    img = Image.open(thumb_path).convert("RGB").resize((50,50))
    arr = np.array(img).reshape(-1,3)
    # sample a subset for speed
    if len(arr) > 2000:
        arr = arr[np.random.choice(len(arr), 2000, replace=False)]
    labs = np.array([rgb_to_lab(tuple(map(int, px))) for px in arr])
    mean_lab = labs.mean(axis=0)
    return mean_lab.tolist()

def color_consistency_real(brand_family:str, asset_id:str):
    # find nearest brand palette color by ΔE00 from average Lab
    mean_lab = average_lab_from_thumbnail(asset_id)
    if mean_lab is None:
        return 0.8  # fallback
    pal = DATA["palettes"].get(brand_family, {}).get("lab", [])
    if not pal:
        return 0.8
    # compute min ΔE
    deltas = []
    for p in pal:
        ref = [p["L"], p["a"], p["b"]]
        deltas.append(ciede2000(mean_lab, ref))
    d = min(deltas) if deltas else 20.0
    d_norm = max(0.0, min(1.0, d / 20.0))  # 0..1
    return 1.0 - d_norm


def deltaE_simple(asset_brand:str):
    # Very simplified "drift" proxy: assign a small random drift by brand for demo
    rng = np.random.default_rng(abs(hash(asset_brand)) % (2**32))
    drift = rng.uniform(0, 0.6)  # 0..0.6 (lower = better)
    # convert to consistency: 1 - normalized drift
    return float(1.0 - min(1.0, drift))

def compute_scores():
    assets = DATA["assets"].copy()
    usage = DATA["usage"].copy()
    weights = DATA["weights"]

    rights = assets.apply(rights_score, axis=1)
    expiry = assets.apply(expiry_score, axis=1)

    u_pct = usage_percentiles(usage)
    eng = engagement_slope(usage)

    usage_norm = assets["id"].map(u_pct).fillna(0.5)
    engagement_norm = assets["id"].map(eng).fillna(0.5)
    color_consistency = assets.apply(lambda r: color_consistency_real(str(r.get('brand_family') or ''), str(r.get('id'))), axis=1)

    sub = pd.DataFrame({
        "id": assets["id"],
        "rights": rights,
        "expiry": expiry,
        "usage": usage_norm,
        "color": color_consistency,
        "engagement": engagement_norm
    })
    sub["composite"] = 850 * (
        weights["rights"]*sub["rights"] +
        weights["expiry"]*sub["expiry"] +
        weights["usage"]*sub["usage"] +
        weights["color"]*sub["color"] +
        weights["engagement"]*sub["engagement"]
    )
    overall = float(sub["composite"].mean()) if len(sub) else 0.0

    # KPIs
    missing_rights = float((assets["rights_holder"].isna() | (assets["rights_holder"].astype(str)=="")).mean() * 100)
    missing_license = float((assets["license_type"].isna() | (assets["license_type"].astype(str)=="")).mean() * 100)
    expiring_soon = float(assets.apply(lambda r: expiry_score(r) in [0.0,0.2], axis=1).mean() * 100)

    DATA["last_overview"] = {
        "overall_score": round(overall, 1),
        "kpis": {
            "missing_rights_pct": round(missing_rights, 1),
            "missing_license_pct": round(missing_license, 1),
            "expiring_soon_pct": round(expiring_soon, 1)
        },
        "assets": sub.sort_values("composite", ascending=False).to_dict(orient="records")
    }
    return DATA["last_overview"]

@app.on_event("startup")
def startup():
    load_sample()
    compute_scores()

@app.get("/scores/overview")
def get_overview():
    if DATA["last_overview"] is None:
        compute_scores()
    return DATA["last_overview"]

@app.post("/scores/recompute")
def recompute(weights: Optional[Weights] = None):
    if weights:
        DATA["weights"] = weights.model_dump()
    return compute_scores()

@app.get("/assets")
def list_assets():
    return DATA["assets"].to_dict(orient="records")

@app.get("/usage")
def list_usage():
    return DATA["usage"].to_dict(orient="records")



@app.get("/usage/heatmap")
def usage_heatmap(top:int=5, weeks:int=10):
    u = DATA["usage"].copy()
    if u.empty:
        return {"rows": [], "cols": []}
    u["date"] = pd.to_datetime(u["date"])
    # define week buckets (ISO week starts Monday)
    last = u["date"].max()
    # list week starts for last N weeks
    week_starts = [ (last - pd.Timedelta(days=last.weekday()) - pd.Timedelta(weeks=i)).normalize() for i in range(weeks-1, -1, -1) ]
    # compute metric = views + 2*downloads per asset/week
    u["week"] = u["date"].dt.isocalendar().week.astype(int)
    u["year"] = u["date"].dt.isocalendar().year.astype(int)
    # for stable columns, compute from week_starts
    cols = []
    for ws in week_starts:
        yw = (int(ws.isocalendar().year), int(ws.isocalendar().week))
        cols.append({"label": f"{yw[0]}-W{yw[1]:02d}", "year": yw[0], "week": yw[1]})
    u["metric"] = u["views"] + 2*u["downloads"]
    pivot = u.groupby(["asset_id","year","week"])["metric"].sum().reset_index()
    # pick top assets by total metric
    totals = pivot.groupby("asset_id")["metric"].sum().sort_values(ascending=False).head(top).index.tolist()
    rows = []
    for aid in totals:
        row = {"asset_id": aid, "values": []}
        for c in cols:
            m = pivot[(pivot["asset_id"]==aid) & (pivot["year"]==c["year"]) & (pivot["week"]==c["week"])]["metric"]
            v = float(m.iloc[0]) if len(m) else 0.0
            row["values"].append(v)
        rows.append(row)
    # normalize intensities per-matrix for frontend convenience
    all_vals = [v for r in rows for v in r["values"]]
    vmax = max(all_vals) if all_vals else 1.0
    for r in rows:
        r["norm"] = [ (v / vmax) if vmax>0 else 0 for v in r["values"] ]
    return {"rows": rows, "cols": cols}

@app.get("/color/consistency/{asset_id}")
def color_consistency_debug(asset_id:str):
    # returns mean Lab and per-palette distances for debugging
    assets = DATA["assets"]
    row = assets[assets["id"]==asset_id]
    if row.empty:
        return {"error": "asset not found"}
    brand = str(row.iloc[0]["brand_family"] or "")
    mean_lab = average_lab_from_thumbnail(asset_id)
    pal = DATA["palettes"].get(brand, {}).get("lab", [])
    dists = []
    for p in pal:
        ref = [p["L"], p["a"], p["b"]]
        dists.append({"ref": ref, "deltaE": ciede2000(mean_lab, ref) if mean_lab else None})
    return {"asset_id": asset_id, "brand": brand, "mean_lab": mean_lab, "palette_dists": dists}

STATIC_DIR = os.path.join(ROOT, "..", "frontend", "dist")
if os.path.exists(STATIC_DIR):
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
