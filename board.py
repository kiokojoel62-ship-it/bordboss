from flask import Flask, request, redirect, session, Response
import os
from datetime import date, timedelta
import json
from io import BytesIO
import psycopg2
DATABASE_URL = os.environ.get("DATABASE_URL")
def db_get(key):
    if not DATABASE_URL: return None
    try:
        c = psycopg2.connect(DATABASE_URL)
        cur = c.cursor()
        cur.execute("CREATE TABLE IF NOT EXISTS boards_store (id TEXT PRIMARY KEY, data TEXT)")
        cur.execute("SELECT data FROM boards_store WHERE id=%s", (key,))
        r = cur.fetchone()
        cur.close(); c.close()
        return r[0] if r else None
    except: return None
def db_set(key, val):
    if not DATABASE_URL: return
    try:
        c = psycopg2.connect(DATABASE_URL)
        cur = c.cursor()
        cur.execute("CREATE TABLE IF NOT EXISTS boards_store (id TEXT PRIMARY KEY, data TEXT)")
        cur.execute("INSERT INTO boards_store (id, data) VALUES (%s,%s) ON CONFLICT (id) DO UPDATE SET data=EXCLUDED.data", (key, val))
        c.commit(); cur.close(); c.close()
    except: pass

app = Flask(__name__)
@app.before_request
def _load_from_db():
    try:
        for key, path in [("boards.txt", BOARDS_FILE), ("board_sales.txt", SALES_FILE), ("prices.json", PRICES_FILE)]:
            d = db_get(key)
            if d is not None and d.strip() != "":
                with open(path, "w") as f:
                    f.write(d)
    except:
        pass

@app.after_request
def _save_to_db(response):
    try:
        for key, path in [("boards.txt", BOARDS_FILE), ("board_sales.txt", SALES_FILE), ("prices.json", PRICES_FILE)]:
            if os.path.exists(path):
                with open(path) as f:
                    db_set(key, f.read())
    except:
        pass
    return response
app.secret_key = "board-boss-123"
BOARDS_FILE = "boards.txt"
SALES_FILE = "board_sales.txt"
PRICES_FILE = "prices.json"
PASSWORD = "vex123"
BUSINESS_NAME = "VEX BOARDS"
BUSINESS_LOCATION = "Eldoret, Kenya"
GB_LIST = ["4","8","16","32","64","128","256"]
KABAMBE_LIST = ["Original","Black","China"]

PWA_HEAD = """
<link rel="manifest" href="/manifest.json">
<meta name="theme-color" content="#00e676">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="BoardBoss">
<link rel="apple-touch-icon" href="/icon.png">
<link rel="icon" href="/icon.png">
"""

DEFAULT_PRICES = {
    "Smartphone_4": 80, "Smartphone_8": 120, "Smartphone_16": 180, "Smartphone_32": 250,
    "Smartphone_64_2": 400, "Smartphone_64_3": 600,
    "Smartphone_128_2": 700, "Smartphone_128_3": 1000,
    "Smartphone_256_2": 1200, "Smartphone_256_3": 1800,
    "Button_Original": 150, "Button_Black": 100, "Button_China": 50
}
DEFAULT_SELL = {
    "Smartphone_4": 120, "Smartphone_8": 180, "Smartphone_16": 250, "Smartphone_32": 350,
    "Smartphone_64_2": 600, "Smartphone_64_3": 900,
    "Smartphone_128_2": 1000, "Smartphone_128_3": 1400,
    "Smartphone_256_2": 1700, "Smartphone_256_3": 2500,
    "Button_Original": 220, "Button_Black": 150, "Button_China": 80
}

def load_boards():
    try:
        d = db_get("boards.txt")
        if d is not None:
            boards = []
            for line in d.splitlines():
                p = line.strip().split("|")
                if len(p) >= 4:
                    boards.append({"name": p[0], "code": p[1], "category": p[2], "stock": int(p[3])})
            return boards
    except:
        pass
    boards = []
    try:
        with open(BOARDS_FILE) as f:
            for line in f:
                p = line.strip().split("|")
                if len(p) >= 4:
                    boards.append({"name": p[0], "code": p[1], "category": p[2], "stock": int(p[3])})
    except:
        pass
    return boards

def load_sales():
    lines = []
    try:
        d = db_get("board_sales.txt")
        if d is not None and d.strip() != "":
            lines = d.splitlines()
    except:
        pass
    if not lines:
        try:
            with open(SALES_FILE) as f:
                lines = f.read().splitlines()
        except:
            lines = []
    result = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        parts = line.split("|")
        if len(parts) >= 8:
            result.append(parts)
    return result

def load_prices():
    data = None
    try:
        d = db_get("prices.json")
        if d is not None and d.strip() != "":
            data = json.loads(d)
    except:
        pass
    if data is None:
        try:
            with open(PRICES_FILE) as f:
                data = json.load(f)
        except:
            data = {}
    if not isinstance(data, dict):
        data = {}
    if "buy" not in data:
        data["buy"] = {}
    if "sell" not in data:
        data["sell"] = {}
    return data
load_boards_safe = load_boards
load_sales_safe = load_sales
load_prices_safe = load_prices        
def save_prices(prices):
    db_set("prices.json", json.dumps(prices))
    with open(PRICES_FILE, "w") as f: json.dump(prices, f)        
def parse_d(s):
    try:
        y,m,d = map(int, s.split("-")); return date(y,m,d)
    except: return date.today()
        
    items=[]
    if os.path.exists(SALES_FILE):
        with open(SALES_FILE) as f:
            for line in f:
                p = line.strip().split("|")
                if len(p) >= 8: items.append(p)
                elif len(p) >= 9: items.append(p)
    return items
def need_login():
    if not session.get("logged"): return redirect("/login")
    return None
def get_period(period, offset):
    today = date.today()
    if period == "month":
        y = today.year; m = today.month - offset
        while m <= 0: m += 12; y -= 1
        while m > 12: m -= 12; y += 1
        start = date(y, m, 1)
        if m == 12: end = date(y+1, 1, 1) - timedelta(days=1)
        else: end = date(y, m+1, 1) - timedelta(days=1)
        label = start.strftime("%B %Y")
    else:
        monday = today - timedelta(days=today.weekday())
        start = monday - timedelta(weeks=offset)
        end = start + timedelta(days=6)
        label = f"Week {start.strftime('%d %b')} - {end.strftime('%d %b %Y')}"
        if offset == 0: label += " (This Week)"
        elif offset == 1: label += " (Last Week)"
    return start, end, label
def report_data(start, end):
    boards = load_boards_safe(); sales = load_sales()
    b = [x for x in boards if start <= parse_d(x[0]) <= end]
    s = [x for x in sales if start <= parse_d(x[0]) <= end]
    spent = sum([float(x[6]) for x in b]); earned = sum([float(x[7]) for x in s]); profit = earned - spent
    smart_b = [x for x in b if x[1]=="Smartphone"]; button_b = [x for x in b if x[1]=="Button"]
    smart_s = [x for x in s if x[1]=="Smartphone"]; button_s = [x for x in s if x[1]=="Button"]
    gb_data = {}
    for gb in GB_LIST:
        bb = [x for x in smart_b if x[2]==gb]; ss = [x for x in smart_s if x[2]==gb]
        gb_data[gb] = {"buy_qty": sum([int(x[4]) for x in bb]), "buy_amt": sum([float(x[6]) for x in bb]), "sell_qty": sum([float(x[4]) for x in ss]), "sell_amt": sum([float(x[7]) for x in ss]), "profit": sum([float(x[7]) for x in ss]) - sum([float(x[6]) for x in bb])}
    kab_data = {}
    for k in KABAMBE_LIST:
        bb = [x for x in button_b if x[3]==k]; ss = [x for x in button_s if x[3]==k]
        kab_data[k] = {"buy_qty": sum([int(x[4]) for x in bb]), "buy_amt": sum([float(x[6]) for x in bb]), "sell_qty": sum([float(x[4]) for x in ss]), "sell_amt": sum([float(x[7]) for x in ss]), "profit": sum([float(x[7]) for x in ss]) - sum([float(x[6]) for x in bb])}
    ic_data = {}
    for gb in ["64","128","256"]:
        for ic in ["2","3"]:
            bb = [x for x in smart_b if x[2]==gb and x[3]==ic]; ss = [x for x in smart_s if x[2]==gb and x[3]==ic]
            if bb or ss:
                ic_data[f"{gb}GB {ic}IC"] = {"buy_qty": sum([int(x[4]) for x in bb]), "buy_amt": sum([float(x[6]) for x in bb]), "sell_qty": sum([float(x[4]) for x in ss]), "sell_amt": sum([float(x[7]) for x in ss]), "profit": sum([float(x[7]) for x in ss]) - sum([float(x[6]) for x in bb])}
    return {"boards": b, "sales": s, "spent": spent, "earned": earned, "profit": profit, "smart_qty": sum([int(x[4]) for x in smart_b]), "button_qty": sum([int(x[4]) for x in button_b]), "smart_spent": sum([float(x[6]) for x in smart_b]), "button_spent": sum([float(x[6]) for x in button_b]), "smart_earned": sum([float(x[7]) for x in smart_s]), "button_earned": sum([float(x[7]) for x in button_s]), "gb": gb_data, "kab": kab_data, "ic": ic_data, "count_b": len(b), "count_s": len(s)}

def bar_chart(data_list, title):
    if not data_list: return ""
    max_val = max([abs(v) for _, v, _ in data_list] + [1])
    bars = ""
    for label, profit, is_current in data_list:
        h = max(8, int(abs(profit) / max_val * 120)) if max_val else 8
        color = "#00e676" if profit >= 0 else "#ff1744"
        border = "3px solid #333" if is_current else "1px solid #ccc"
        bars += f"""<div style="flex:1;text-align:center;min-width:55px"><div style="font-size:11px;font-weight:bold;color:{color}">{profit:.0f}</div><div style="display:flex;align-items:flex-end;justify-content:center;height:130px"><div style="width:38px;height:{h}px;background:{color};border:{border};border-radius:6px 6px 0 0"></div></div><div style="font-size:11px;margin-top:4px;font-weight:{'bold' if is_current else 'normal'}">{label}<br>{'⭐ NOW' if is_current else ''}</div></div>"""
    return f"""<div class="card"><h3>📊 {title}</h3><div style="display:flex;gap:4px;align-items:flex-end">{bars}</div><p style="text-align:center;font-size:12px;color:#666">🟢 Green = Profit &nbsp; 🔴 Red = Loss &nbsp; Taller bar = More money</p></div>"""
  # ================= PWA ROUTES =================
@app.route("/manifest.json")
def manifest():
    return {
        "name": "BoardBoss - VEX BOARDS",
        "short_name": "BoardBoss",
        "description": "Dead Phone Motherboards - Smartphone & Kabambe",
        "start_url": "/",
        "scope": "/",
        "display": "standalone",
        "orientation": "portrait",
        "background_color": "#f0f0f0",
        "theme_color": "#00e676",
        "icons": [
            {"src": "/icon.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
            {"src": "/icon.png", "sizes": "192x192", "type": "image/png", "purpose": "any"}
        ]
    }

@app.route("/icon.png")
def icon_png():
    try:
        from PIL import Image, ImageDraw, ImageFont
        img = Image.new("RGB", (512, 512), "#00e676")
        d = ImageDraw.Draw(img)
        d.ellipse([40,40,472,472], fill="black", outline="white", width=8)
        try:
            font = ImageFont.truetype("arial.ttf", 140)
            font2 = ImageFont.truetype("arial.ttf", 40)
        except:
            font = ImageFont.load_default(); font2 = font
        d.text((165,180), "BB", fill="#00e676", font=font)
        d.text((130,330), "BOARDBOSS", fill="white", font=font2)
        buf = BytesIO(); img.save(buf, "PNG"); buf.seek(0)
        return Response(buf.getvalue(), mimetype="image/png")
    except Exception as e:
        import base64
        png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8Xw8AAwMCAO+ip1sAAAAASUVORK5CYII=")
        return Response(png, mimetype="image/png")

@app.route("/sw.js")
def sw():
    js = """
    self.addEventListener('install', e => { self.skipWaiting(); });
    self.addEventListener('activate', e => { self.clients.claim(); });
    self.addEventListener('fetch', e => { });
    """
    return Response(js, mimetype="application/javascript")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        if request.form["pw"] == PASSWORD:
            session["logged"] = True; return redirect("/")
        return f"<head><meta name='viewport' content='width=device-width, initial-scale=1'>{PWA_HEAD}</head><h2>Wrong password!</h2><a href='/login'>Try again</a>"
    return f"""
    <head><meta name="viewport" content="width=device-width, initial-scale=1">{PWA_HEAD}
    <style>body{{font-family:Arial;background:#0f0f0f;color:white;padding:20px;max-width:400px;margin:auto}}
    input,button{{width:100%;padding:12px;margin:8px 0;border-radius:8px;border:1px solid #333;font-size:16px;box-sizing:border-box}}
    button{{background:#00e676;color:black;border:none;font-weight:bold}}</style></head>
    <body><h1>📱 BoardBoss</h1><p>Dead Phone Motherboards</p>
    <p style="font-size:12px;color:#888">💡 Tip: Tap ⋮ → Add to Home Screen to install as app</p>
    <form method="POST"><input name="pw" type="password" placeholder="Password" required><button>Login</button></form>
    <script>if('serviceWorker' in navigator){{navigator.serviceWorker.register('/sw.js');}}</script></body>"""
@app.route("/logout")
def logout():
    session.clear(); return redirect("/login")

@app.route("/")
def home():
    chk = need_login()
    if chk: return chk
    boards = load_boards_safe(); sales = load_sales(); prices = load_prices()
    filtered = boards
    buy_prices = prices["buy"]; sell_prices = prices["sell"]
    sel_type = request.args.get("type", "Smartphone"); sel_gb = request.args.get("gb", ""); sel_ic = request.args.get("ic", ""); sel_kab = request.args.get("kab", "")
    smart_boards = [b for b in boards if b[1] == "Smartphone"]; button_boards = [b for b in boards if b[1] == "Button"]
    smart_spent = sum([float(b[6]) for b in smart_boards]); button_spent = sum([float(b[6]) for b in button_boards])
    smart_qty = sum([int(b[4]) for b in smart_boards]); button_qty = sum([int(b[4]) for b in button_boards])
    smart_earned = sum([float(s[7]) for s in sales if s[1] == "Smartphone"]); button_earned = sum([float(s[7]) for s in sales if s[1] == "Button"])
    total_spent = smart_spent + button_spent; total_earned = smart_earned + button_earned; profit = total_earned - total_spent
    profit_color = "#27ae60" if profit >= 0 else "#e74c3c"
    gb_count = {gb: 0 for gb in GB_LIST}; gb_spent = {gb: 0 for gb in GB_LIST}
    for b in smart_boards:
        if b[2] in gb_count: gb_count[b[2]] += int(b[4]); gb_spent[b[2]] += float(b[6])
    kab_count = {k: 0 for k in KABAMBE_LIST}; kab_spent = {k: 0 for k in KABAMBE_LIST}; kab_earned = {k: 0 for k in KABAMBE_LIST}
    for b in button_boards:
        if b[3] in kab_count: kab_count[b[3]] += int(b[4]); kab_spent[b[3]] += float(b[6])
    for s in sales:
        if s[1] == "Button" and s[3] in kab_earned: kab_earned[s[3]] += float(s[7])
    w_start, w_end, _ = get_period("week", 0); w = report_data(w_start, w_end)
    m_start, m_end, _ = get_period("month", 0); m = report_data(m_start, m_end)
    week_data = []
    for off in range(5, -1, -1):
        ws, we, wlab = get_period("week", off); wd = report_data(ws, we)
        week_data.append((ws.strftime("%d %b"), wd["profit"], off==0))
    week_chart = bar_chart(week_data, "Profit — Last 6 Weeks")
    type_buttons = f"""<div style="text-align:center;margin-bottom:10px"><a href="/?type=Smartphone" style="display:inline-block;text-decoration:none;padding:14px 15px;margin:4px;border-radius:12px;font-weight:bold;background:{'#00e676' if sel_type=='Smartphone' else 'white'};color:{'black' if sel_type=='Smartphone' else '#333'};border:2px solid #00e676">📱 SMARTPHONE<br><small>{smart_qty} boards</small></a><a href="/?type=Button" style="display:inline-block;text-decoration:none;padding:14px 15px;margin:4px;border-radius:12px;font-weight:bold;background:{'#ff6d00' if sel_type=='Button' else 'white'};color:{'white' if sel_type=='Button' else '#333'};border:2px solid #ff6d00">🔘 KABAMBE / BUTTON<br><small>{button_qty} boards</small></a></div>"""
    gb_buttons = ""; ic_html = ""; gb_rows = ""
    if sel_type == "Smartphone":
        for gb in GB_LIST:
            active = "background:#00e676;color:black;border:2px solid #00e676;" if sel_gb == gb else "background:white;color:#333;"
            price_label = f"{buy_prices.get(f'Smartphone_{gb}_2',0)}/{buy_prices.get(f'Smartphone_{gb}_3',0)}" if gb in ["64","128","256"] else f"{buy_prices.get(f'Smartphone_{gb}',0)} KES"
            gb_buttons += f"<a href='/?type=Smartphone&gb={gb}' style='display:inline-block;text-decoration:none;padding:12px 10px;margin:4px;border-radius:10px;font-weight:bold;font-size:14px;{active}'>{gb}GB<br><small>{gb_count[gb]} boards • {price_label}</small></a>"
        gb_buttons += f"<a href='/?type=Smartphone' style='display:inline-block;text-decoration:none;padding:12px 10px;margin:4px;border-radius:10px;background:#333;color:white;font-weight:bold'>ALL</a>"
        if sel_gb in ["64","128","256"]:
            c2 = sum([int(b[4]) for b in smart_boards if b[2]==sel_gb and b[3]=="2"]); c3 = sum([int(b[4]) for b in smart_boards if b[2]==sel_gb and b[3]=="3"])
            ic_html = f"""<div style="background:#e8f5e9;padding:12px;border-radius:10px;margin-top:10px;text-align:center"><b>🧠 {sel_gb}GB — Choose Group:</b><br><a href="/?type=Smartphone&gb={sel_gb}&ic=2" style="display:inline-block;text-decoration:none;padding:12px 20px;margin:6px;border-radius:10px;font-weight:bold;background:{'#2979ff' if sel_ic=='2' else 'white'};color:{'white' if sel_ic=='2' else '#333'};border:2px solid #2979ff">2 IC<br><small>{c2} boards • Buy {buy_prices.get(f'Smartphone_{sel_gb}_2',0)} KES</small></a><a href="/?type=Smartphone&gb={sel_gb}&ic=3" style="display:inline-block;text-decoration:none;padding:12px 20px;margin:6px;border-radius:10px;font-weight:bold;background:{'#ff6d00' if sel_ic=='3' else 'white'};color:{'white' if sel_ic=='3' else '#333'};border:2px solid #ff6d00">3 IC<br><small>{c3} boards • Buy {buy_prices.get(f'Smartphone_{sel_gb}_3',0)} KES</small></a><a href="/?type=Smartphone&gb={sel_gb}" style="display:inline-block;text-decoration:none;padding:12px 15px;margin:6px;border-radius:10px;background:#333;color:white">All {sel_gb}GB</a></div>"""
        elif sel_gb in ["4","8","16","32"]:
            ic_html = f"""<div style="background:#fff3e0;padding:10px;border-radius:10px;margin-top:10px;text-align:center"><b>{sel_gb}GB</b> — Buy: {buy_prices.get(f'Smartphone_{sel_gb}',0)} KES | Sell: {sell_prices.get(f'Smartphone_{sel_gb}',0)} KES</div>"""
        for gb in GB_LIST:
            earned_gb = sum([float(x[7]) for x in sales if x[1]=="Smartphone" and x[2]==gb]); p = earned_gb - gb_spent[gb]
            extra = ""
            if gb in ["64","128","256"]:
                c2 = sum([int(b[4]) for b in smart_boards if b[2]==gb and b[3]=="2"]); c3 = sum([int(b[4]) for b in smart_boards if b[2]==gb and b[3]=="3"])
                extra = f"<br><small>2IC: {c2} @ {buy_prices.get(f'Smartphone_{gb}_2',0)} | 3IC: {c3} @ {buy_prices.get(f'Smartphone_{gb}_3',0)}</small>"
            else: extra = f"<br><small>Buy {buy_prices.get(f'Smartphone_{gb}',0)} | Sell {sell_prices.get(f'Smartphone_{gb}',0)}</small>"
            gb_rows += f"<tr><td><b>{gb}GB</b>{extra}</td><td>{gb_count[gb]}</td><td>{gb_spent[gb]:.0f}</td><td>{earned_gb:.0f}</td><td style='color:{'#27ae60' if p>=0 else '#e74c3c'};font-weight:bold'>{p:.0f}</td><td><a href='/?type=Smartphone&gb={gb}'>View →</a></td></tr>"
    kab_buttons = ""; kab_rows = ""
    if sel_type == "Button":
        colors = {"Original": "#00e676", "Black": "#333333", "China": "#ff1744"}
        for k in KABAMBE_LIST:
            active_bg = colors[k] if sel_kab == k else "white"; active_color = "white" if sel_kab == k else "#333"
            if sel_kab == k and k == "Original": active_color = "black"
            kab_buttons += f"<a href='/?type=Button&kab={k}' style='display:inline-block;text-decoration:none;padding:14px 18px;margin:4px;border-radius:12px;font-weight:bold;background:{active_bg};color:{active_color};border:2px solid {colors[k]}'>{k.upper()}<br><small>{kab_count[k]} boards • {buy_prices.get(f'Button_{k}',0)} KES</small></a>"
        kab_buttons += f"<a href='/?type=Button' style='display:inline-block;text-decoration:none;padding:14px 12px;margin:4px;border-radius:12px;background:#333;color:white;font-weight:bold'>ALL<br><small>{button_qty}</small></a>"
        for k in KABAMBE_LIST:
            p = kab_earned[k] - kab_spent[k]
            kab_rows += f"<tr><td><b>{k}</b><br><small>Buy {buy_prices.get(f'Button_{k}',0)} | Sell {sell_prices.get(f'Button_{k}',0)}</small></td><td>{kab_count[k]}</td><td>{kab_spent[k]:.0f}</td><td>{kab_earned[k]:.0f}</td><td style='color:{'#27ae60' if p>=0 else '#e74c3c'};font-weight:bold'>{p:.0f}</td><td><a href='/?type=Button&kab={k}'>View →</a></td></tr>"
            filtered = [b for b in boards if b[1] == sel_type]
    if sel_type == "Smartphone" and sel_gb: filtered = [b for b in filtered if b[2] == sel_gb]
    if sel_type == "Smartphone" and sel_ic and sel_gb in ["64","128","256"]: filtered = [b for b in filtered if b[3] == sel_ic]
    if sel_type == "Button" and sel_kab: filtered = [b for b in filtered if b[3] == sel_kab]
    board_rows = ""
    for i, b in enumerate(boards):
        if b not in filtered: continue
        d, typ, gb, sub, qty, buy_pp, total = b
        label = f"{gb}GB" if typ == "Smartphone" else f"{sub}"
        board_rows += f"<tr><td>{d}</td><td><b>{label}</b></td><td>{qty} pcs</td><td>{buy_pp}</td><td><b>{total}</b></td><td><a href='/receipt/board/{i}'>🧾 Receipt</a> | <a href='/del-board/{i}'>❌</a></td></tr>"
    if not board_rows: board_rows = "<tr><td colspan='6' style='text-align:center'>No boards in this group.</td></tr>"
    sale_rows = ""
    for i, s in enumerate(sales):
        if s[1] != sel_type: continue
        if sel_type == "Smartphone" and sel_gb and s[2] != sel_gb: continue
        if sel_type == "Smartphone" and sel_ic and s[3] != sel_ic: continue
        if sel_type == "Button" and sel_kab and s[3] != sel_kab: continue
        d, typ, gb, sub, qty, unit, pp, total = s
        label = f"{gb}GB" + (f" - {sub}IC" if typ=="Smartphone" and gb in ["64","128","256"] and sub in ["2","3"] else "") if typ=="Smartphone" else f"{sub}"
        sale_rows += f"<tr><td>{d}</td><td><b>{label}</b></td><td>{qty} {unit}</td><td>{pp}</td><td><b>{total}</b></td><td><a href='/receipt/sale/{i}'>🧾 Receipt</a> | <a href='/del-sale/{i}'>❌</a></td></tr>"
    if not sale_rows: sale_rows = "<tr><td colspan='6' style='text-align:center'>No sales yet for this group.</td></tr>"
    title = "Kabambe / Button"
    if sel_type == "Button" and sel_kab: title = f"Kabambe — {sel_kab}"
    elif sel_type == "Smartphone" and sel_gb and sel_ic: title = f"Smartphone {sel_gb}GB — {sel_ic} IC"
    elif sel_type == "Smartphone" and sel_gb: title = f"Smartphone {sel_gb}GB"
    elif sel_type == "Smartphone": title = "Smartphone Boards"
    prices_json = json.dumps(buy_prices); sell_json = json.dumps(sell_prices)
    return f"""
    <head><meta name="viewport" content="width=device-width, initial-scale=1">{PWA_HEAD}<style>body{{font-family:Arial;background:#f0f0f0;padding:12px;max-width:900px;margin:auto}} .card{{background:white;padding:15px;border-radius:10px;margin-bottom:15px}} .stat{{display:inline-block;background:white;padding:12px;border-radius:10px;margin:5px;width:45%;text-align:center;box-sizing:border-box}} input,select,button{{width:100%;padding:10px;margin:5px 0;border-radius:8px;border:1px solid #ddd;font-size:15px;box-sizing:border-box}} button{{background:#00e676;color:black;border:none;font-weight:bold}} table{{width:100%;font-size:13px}} td,th{{padding:6px;border-bottom:1px solid #eee;text-align:left}} .hint{{background:#e8f5e9;padding:8px;border-radius:8px;font-size:13px;text-align:center;margin-top:5px}} .topnav{{text-align:center;margin-bottom:10px}} .topnav a{{display:inline-block;background:white;padding:10px 14px;border-radius:8px;text-decoration:none;font-weight:bold;margin:3px;color:#333}} #installBtn{{display:none;background:#333;color:white;padding:12px;border-radius:10px;text-align:center;margin-bottom:12px;font-weight:bold;cursor:pointer}}</style></head>
    <body><h1>📱 {BUSINESS_NAME} <a href='/logout' style='font-size:13px;float:right'>Logout</a></h1>
    <div id="installBtn" onclick="installApp()">📲 INSTALL APP — Tap to Install BoardBoss</div>
    <div class="topnav"><a href="/reports?period=week&offset=0">📊 Weekly Report</a><a href="/reports?period=month&offset=0">📅 Monthly Report</a><a href="/prices">⚙️ Prices</a></div>
    <div class="stat"><h3>💰 Total Profit</h3><h2 style='color:{profit_color}'>{profit:.0f} KES</h2></div>
    <div class="stat"><h3>📅 This Month Profit</h3><h2 style='color:{'#27ae60' if m['profit']>=0 else '#e74c3c'}'>{m['profit']:.0f} KES</h2><small>Spent {m['spent']:.0f} / Earned {m['earned']:.0f}</small></div>
    <div class="stat"><h3>📊 This Week Profit</h3><h2 style='color:{'#27ae60' if w['profit']>=0 else '#e74c3c'}'>{w['profit']:.0f} KES</h2><small>Spent {w['spent']:.0f} / Earned {w['earned']:.0f}</small></div>
    <div class="stat"><h3>📱 Smartphone / 🔘 Kabambe</h3><h2>{smart_qty} / {button_qty}</h2><small>Total Boards</small></div>
    {week_chart}
    <div class="card"><h3>📦 + Buy Motherboards <span style="font-weight:normal;font-size:12px;color:#27ae60">— Price auto-fills!</span></h3><form method="POST" action="/add-board"><select name="type" id="buyType" onchange="toggleBuy();autoBuyPrice()"><option>Smartphone</option><option>Button</option></select><div id="smartSection"><select name="gb" id="buyGB" onchange="autoBuyPrice()"><option>4</option><option>8</option><option>16</option><option>32</option><option selected>64</option><option>128</option><option>256</option></select><select name="ic" id="buyIC" onchange="autoBuyPrice()"><option value="0">No IC Group (4GB-32GB)</option><option value="2">2 IC (64GB-256GB)</option><option value="3">3 IC (64GB-256GB)</option></select></div><div id="kabSection" style="display:none"><select name="kab" id="buyKab" onchange="autoBuyPrice()"><option>Original</option><option>Black</option><option>China</option></select></div><input name="qty" type="number" placeholder="How many boards?" required><input name="buy_pp" id="buyPrice" type="number" placeholder="Buy Price per Board KES" required><div class="hint" id="buyHint">💡 Choose group → price fills automatically.</div><button>Save Batch</button></form></div>
    <div class="card"><h3>💰 + Sell Boards / ICs <span style="font-weight:normal;font-size:12px;color:#2979ff">— Sell price auto-fills!</span></h3><form method="POST" action="/add-sale"><select name="type" id="sellType" onchange="toggleSell();autoSellPrice()"><option>Smartphone</option><option>Button</option></select><div id="sellSmart"><div style="display:flex;gap:5px"><select name="gb" id="sellGB" onchange="autoSellPrice()"><option>4</option><option>8</option><option>16</option><option>32</option><option>64</option><option>128</option><option>256</option></select><select name="ic" id="sellIC" onchange="autoSellPrice()"><option>0</option><option>2</option><option>3</option></select><select name="unit"><option>pcs</option><option>kg</option></select></div></div><div id="sellKab" style="display:none"><div style="display:flex;gap:5px"><select name="kab" id="sellKab" onchange="autoSellPrice()"><option>Original</option><option>Black</option><option>China</option></select><select name="unit2"><option>pcs</option><option>kg</option></select></div></div><input name="qty" type="number" step="0.1" placeholder="Qty" required><input name="pp" id="sellPrice" type="number" placeholder="Price per pc / per kg" required><div class="hint" id="sellHint">💡 Sell price fills automatically.</div><button style="background:#2979ff;color:white">Record Sale</button></form></div>
    <div class="card"><h3>📊 Choose Type — Tap a Button</h3>{type_buttons}
    {'<div style="text-align:center">'+gb_buttons+'</div>'+ic_html if sel_type=='Smartphone' else '<div style="text-align:center">'+kab_buttons+'</div>'}
    {'<table style="margin-top:12px"><tr><th>GB</th><th>Boards</th><th>Spent</th><th>Earned</th><th>Profit</th><th></th></tr>'+gb_rows+'</table>' if sel_type=='Smartphone' else '<table style="margin-top:12px"><tr><th>Kabambe</th><th>Boards</th><th>Spent</th><th>Earned</th><th>Profit</th><th></th></tr>'+kab_rows+'</table>'}
    </div>
    <div class="card"><h3>📱 {title} ({len(filtered)} batches)</h3><table><tr><th>Date</th><th>GB / Kabambe</th><th>Qty</th><th>Buy/pc</th><th>Total</th><th>Action</th></tr>{board_rows}</table></div>
    <div class="card"><h3>💰 Sales — {title}</h3><table><tr><th>Date</th><th>GB / Kabambe</th><th>Qty</th><th>Price</th><th>Total</th><th>Action</th></tr>{sale_rows}</table></div>
    <script>
    var BUY = {prices_json}; var SELL = {sell_json};
    function buyKey(){{var t=document.getElementById('buyType').value; if(t=='Button') return 'Button_'+document.getElementById('buyKab').value; var gb=document.getElementById('buyGB').value; var ic=document.getElementById('buyIC').value; if(['64','128','256'].includes(gb) && (ic=='2'||ic=='3')) return 'Smartphone_'+gb+'_'+ic; return 'Smartphone_'+gb;}}
    function sellKey(){{var t=document.getElementById('sellType').value; if(t=='Button') return 'Button_'+document.getElementById('sellKab').value; var gb=document.getElementById('sellGB').value; var ic=document.getElementById('sellIC').value; if(['64','128','256'].includes(gb) && (ic=='2'||ic=='3')) return 'Smartphone_'+gb+'_'+ic; return 'Smartphone_'+gb;}}
    function autoBuyPrice(){{var k=buyKey(); var p=BUY[k]; if(p){{document.getElementById('buyPrice').value=p; document.getElementById('buyHint').innerText='💡 Auto Price for '+k+': '+p+' KES — you can change it.';}}}}
    function autoSellPrice(){{var k=sellKey(); var p=SELL[k]; if(p){{document.getElementById('sellPrice').value=p; document.getElementById('sellHint').innerText='💡 Auto Sell Price for '+k+': '+p+' KES';}}}}
    function toggleBuy(){{var t=document.getElementById('buyType').value;document.getElementById('smartSection').style.display=t=='Button'?'none':'block';document.getElementById('kabSection').style.display=t=='Button'?'block':'none';}}
    function toggleSell(){{var t=document.getElementById('sellType').value;document.getElementById('sellSmart').style.display=t=='Button'?'none':'block';document.getElementById('sellKab').style.display=t=='Button'?'block':'none';}}
    toggleBuy(); toggleSell(); autoBuyPrice(); autoSellPrice();
    let deferredPrompt; window.addEventListener('beforeinstallprompt', (e)=>{{e.preventDefault(); deferredPrompt=e; document.getElementById('installBtn').style.display='block';}});
    function installApp(){{if(deferredPrompt){{deferredPrompt.prompt(); deferredPrompt.userChoice.then(()=>{{deferredPrompt=null; document.getElementById('installBtn').style.display='none';}});}} else {{alert('Tap ⋮ Menu → Add to Home Screen');}}}}
    if('serviceWorker' in navigator){{navigator.serviceWorker.register('/sw.js');}}
    </script></body>"""

@app.route("/reports")
def reports():
    chk = need_login()
    if chk: return chk
    period = request.args.get("period", "week")
    try: offset = int(request.args.get("offset", "0"))
    except: offset = 0
    if offset < 0: offset = 0
    start, end, label = get_period(period, offset)
    data = report_data(start, end)
    p_start, p_end, p_label = get_period(period, offset+1)
    prev = report_data(p_start, p_end)
    diff = data["profit"] - prev["profit"]; diff_color = "#27ae60" if diff >= 0 else "#e74c3c"
    diff_text = f"{'📈 +' if diff>=0 else '📉 '}{diff:.0f} KES vs {p_label}"
    week_list = []
    for off in range(7, -1, -1):
        ws, we, _ = get_period("week", off); wd = report_data(ws, we)
        week_list.append((ws.strftime("%d %b"), wd["profit"], off==offset and period=="week"))
    week_chart = bar_chart(week_list, "Profit — Last 8 Weeks (Bar Chart)")
    month_list = []
    for off in range(5, -1, -1):
        ms, me, mlabel = get_period("month", off); md = report_data(ms, me)
        month_list.append((ms.strftime("%b"), md["profit"], off==offset and period=="month"))
    month_chart = bar_chart(month_list, "Profit — Last 6 Months (Bar Chart)")
    gb_rows = ""
    for gb in GB_LIST:
        d = data["gb"][gb]
        if d["buy_qty"]==0 and d["sell_qty"]==0: continue
        gb_rows += f"<tr><td><b>{gb}GB</b></td><td>{d['buy_qty']} pcs<br><small>{d['buy_amt']:.0f} KES</small></td><td>{d['sell_qty']} pcs<br><small>{d['sell_amt']:.0f} KES</small></td><td style='color:{'#27ae60' if d['profit']>=0 else '#e74c3c'};font-weight:bold'>{d['profit']:.0f}</td></tr>"
    if not gb_rows: gb_rows = "<tr><td colspan='4' style='text-align:center'>No Smartphone activity</td></tr>"
    ic_rows = ""
    for k, d in data["ic"].items():
        ic_rows += f"<tr><td><b>{k}</b></td><td>{d['buy_qty']} pcs / {d['buy_amt']:.0f}</td><td>{d['sell_qty']} / {d['sell_amt']:.0f}</td><td style='color:{'#27ae60' if d['profit']>=0 else '#e74c3c'};font-weight:bold'>{d['profit']:.0f}</td></tr>"
    if not ic_rows: ic_rows = "<tr><td colspan='4' style='text-align:center'>No 64GB+ IC sales</td></tr>"
    kab_rows = ""
    for k in KABAMBE_LIST:
        d = data["kab"][k]
        if d["buy_qty"]==0 and d["sell_qty"]==0: continue
        kab_rows += f"<tr><td><b>{k}</b></td><td>{d['buy_qty']} pcs<br><small>{d['buy_amt']:.0f} KES</small></td><td>{d['sell_qty']} pcs<br><small>{d['sell_amt']:.0f} KES</small></td><td style='color:{'#27ae60' if d['profit']>=0 else '#e74c3c'};font-weight:bold'>{d['profit']:.0f}</td></tr>"
    if not kab_rows: kab_rows = "<tr><td colspan='4' style='text-align:center'>No Kabambe activity</td></tr>"
    b_rows = ""
    for d, typ, gb, sub, qty, buy_pp, total in data["boards"]:
        lab = f"{gb}GB" + (f" {sub}IC" if sub in ["2","3"] else "") if typ=="Smartphone" else f"Kabambe {sub}"
        b_rows += f"<tr><td>{d}</td><td>{lab}</td><td>{qty}</td><td>{buy_pp}</td><td>{total}</td></tr>"
    if not b_rows: b_rows = "<tr><td colspan='5' style='text-align:center'>No purchases</td></tr>"
    s_rows = ""
    for d, typ, gb, sub, qty, unit, pp, total in data["sales"]:
        lab = f"{gb}GB" + (f" {sub}IC" if sub in ["2","3"] else "") if typ=="Smartphone" else f"Kabambe {sub}"
        s_rows += f"<tr><td>{d}</td><td>{lab}</td><td>{qty} {unit}</td><td>{pp}</td><td>{total}</td></tr>"
    if not s_rows: s_rows = "<tr><td colspan='5' style='text-align:center'>No sales</td></tr>"
    nav = f"""<div style="text-align:center;margin-bottom:12px"><a href="/reports?period=week&offset=0" style="display:inline-block;padding:10px 14px;margin:3px;border-radius:8px;text-decoration:none;font-weight:bold;background:{'#00e676' if period=='week' and offset==0 else 'white'};color:black;border:2px solid #00e676">📊 This Week</a><a href="/reports?period=week&offset=1" style="display:inline-block;padding:10px 14px;margin:3px;border-radius:8px;text-decoration:none;font-weight:bold;background:{'#e8f5e9' if period=='week' and offset==1 else 'white'};color:black;border:2px solid #00e676">Last Week</a><a href="/reports?period=month&offset=0" style="display:inline-block;padding:10px 14px;margin:3px;border-radius:8px;text-decoration:none;font-weight:bold;background:{'#2979ff' if period=='month' and offset==0 else 'white'};color:{'white' if period=='month' and offset==0 else 'black'};border:2px solid #2979ff">📅 This Month</a><a href="/reports?period=month&offset=1" style="display:inline-block;padding:10px 14px;margin:3px;border-radius:8px;text-decoration:none;font-weight:bold;background:{'#e3f2fd' if period=='month' and offset==1 else 'white'};color:black;border:2px solid #2979ff">Last Month</a></div><div style="text-align:center;margin-bottom:12px"><a href="/reports?period={period}&offset={offset+1}">⬅️ Older {period}</a> &nbsp; | &nbsp; <a href="/reports?period={period}&offset={max(0,offset-1)}">Newer {period} ➡️</a></div>"""
    return f"""
    <head><meta name="viewport" content="width=device-width, initial-scale=1">{PWA_HEAD}<style>body{{font-family:Arial;background:#f0f0f0;padding:12px;max-width:800px;margin:auto}} .card{{background:white;padding:15px;border-radius:10px;margin-bottom:15px}} .stat{{display:inline-block;background:white;padding:12px;border-radius:10px;margin:5px;width:45%;text-align:center;box-sizing:border-box}} table{{width:100%;font-size:13px}} td,th{{padding:6px;border-bottom:1px solid #eee;text-align:left}} button{{width:100%;padding:12px;background:#00e676;border:none;border-radius:8px;font-weight:bold;margin-top:10px}} @media print{{.no-print{{display:none}}}} </style></head>
    <body><h1>📊 {BUSINESS_NAME} Report</h1><p style="text-align:center"><a href="/">← Back to Dashboard</a></p>
    <div class="no-print">{nav}</div>
    <div class="card"><h2 style="text-align:center">{'📊 WEEKLY REPORT' if period=='week' else '📅 MONTHLY REPORT'}</h2><h3 style="text-align:center">{label}</h3><p style="text-align:center">{start} to {end} | {data['count_b']} purchases | {data['count_s']} sales</p></div>
    <div class="stat"><h3>💰 Profit</h3><h2 style="color:{'#27ae60' if data['profit']>=0 else '#e74c3c'}">{data['profit']:.0f} KES</h2><p style="color:{diff_color};font-weight:bold">{diff_text}</p></div>
    <div class="stat"><h3>💸 Spent / Earned</h3><h2>{data['spent']:.0f} / {data['earned']:.0f}</h2><small>Previous: {prev['profit']:.0f} profit</small></div>
    <div class="stat"><h3>📱 Smartphone</h3><h2>{data['smart_qty']} boards</h2><small>Spent {data['smart_spent']:.0f} / Earned {data['smart_earned']:.0f} / Profit {data['smart_earned']-data['smart_spent']:.0f}</small></div>
    <div class="stat"><h3>🔘 Kabambe</h3><h2>{data['button_qty']} boards</h2><small>Spent {data['button_spent']:.0f} / Earned {data['button_earned']:.0f} / Profit {data['button_earned']-data['button_spent']:.0f}</small></div>
    {week_chart}
    {month_chart}
    <div class="card"><h3>📱 Smartphone by GB</h3><table><tr><th>GB</th><th>Bought</th><th>Sold</th><th>Profit</th></tr>{gb_rows}</table></div>
    <div class="card"><h3>🧠 Smartphone 64GB+ by IC (2IC / 3IC)</h3><table><tr><th>Group</th><th>Bought</th><th>Sold</th><th>Profit</th></tr>{ic_rows}</table></div>
    <div class="card"><h3>🔘 Kabambe — Original / Black / China</h3><table><tr><th>Type</th><th>Bought</th><th>Sold</th><th>Profit</th></tr>{kab_rows}</table></div>
    <div class="card"><h3>📦 All Purchases in Period</h3><table><tr><th>Date</th><th>Group</th><th>Qty</th><th>Price</th><th>Total</th></tr>{b_rows}</table></div>
    <div class="card"><h3>💰 All Sales in Period</h3><table><tr><th>Date</th><th>Group</th><th>Qty</th><th>Price</th><th>Total</th></tr>{s_rows}</table></div>
    <div class="no-print"><button onclick="window.print()">🖨️ Print / Save as PDF</button><p style="text-align:center"><a href="/">← Back</a></p></div></body>"""

@app.route("/prices", methods=["GET","POST"])
def prices_page():
    chk = need_login()
    if chk: return chk
    prices = load_prices()
    if request.method == "POST":
        for k in list(prices["buy"].keys()):
            if f"buy_{k}" in request.form:
                prices["buy"][k] = int(request.form[f"buy_{k}"] or 0); prices["sell"][k] = int(request.form[f"sell_{k}"] or 0)
        save_prices(prices); return redirect("/")
    rows = ""
    labels = {"Smartphone_4": "📱 Smartphone 4GB", "Smartphone_8": "📱 Smartphone 8GB", "Smartphone_16": "📱 Smartphone 16GB", "Smartphone_32": "📱 Smartphone 32GB","Smartphone_64_2": "📱 64GB — 2 IC", "Smartphone_64_3": "📱 64GB — 3 IC","Smartphone_128_2": "📱 128GB — 2 IC", "Smartphone_128_3": "📱 128GB — 3 IC","Smartphone_256_2": "📱 256GB — 2 IC", "Smartphone_256_3": "📱 256GB — 3 IC","Button_Original": "🔘 Kabambe — Original", "Button_Black": "🔘 Kabambe — Black", "Button_China": "🔘 Kabambe — China"}
    for k in ["Smartphone_4","Smartphone_8","Smartphone_16","Smartphone_32","Smartphone_64_2","Smartphone_64_3","Smartphone_128_2","Smartphone_128_3","Smartphone_256_2","Smartphone_256_3","Button_Original","Button_Black","Button_China"]:
        b = prices["buy"].get(k,0); s = prices["sell"].get(k,0)
        rows += f"<tr><td><b>{labels[k]}</b><br><small>Profit/pc: {s-b} KES</small></td><td><input name='buy_{k}' type='number' value='{b}'></td><td><input name='sell_{k}' type='number' value='{s}'></td></tr>"
    return f"""<head><meta name="viewport" content="width=device-width, initial-scale=1">{PWA_HEAD}<style>body{{font-family:Arial;max-width:600px;margin:auto;padding:15px;background:#f0f0f0}} .card{{background:white;padding:15px;border-radius:10px}} input{{width:100%;padding:10px;border:1px solid #ddd;border-radius:8px;box-sizing:border-box}} button{{width:100%;padding:14px;background:#00e676;border:none;border-radius:8px;font-weight:bold;font-size:16px}} table{{width:100%}} td{{padding:6px}}</style></head><body><h1>⚙️ Price Settings</h1><p>Set BUY and SELL price for each group. Auto-fills when you buy/sell.</p><div class="card"><form method="POST"><table><tr><th>Group</th><th>Buy</th><th>Sell</th></tr>{rows}</table><button>💾 Save All Prices</button></form><p style="text-align:center"><a href="/">← Back</a></p></div></body>"""
@app.route("/add-board", methods=["POST"])
def add_board():
    chk = need_login()
    if chk: return chk
    qty = int(request.form["qty"]); buy_pp = float(request.form["buy_pp"]); total = qty * buy_pp; typ = request.form["type"]
    if typ == "Button": gb = "0"; sub = request.form.get("kab","Original"); return_url = f"/?type=Button&kab={sub}"
    else:
        gb = request.form.get("gb","64"); sub = request.form.get("ic","0")
        if gb in ["4","8","16","32"]: sub = "0"
        return_url = f"/?type=Smartphone&gb={gb}" + (f"&ic={sub}" if sub in ["2","3"] else "")
    with open(BOARDS_FILE, "a") as f: f.write(f"{date.today()}|{typ}|{gb}|{sub}|{qty}|{buy_pp}|{total}\n")
    return redirect(return_url)
@app.route("/add-sale", methods=["POST"])
def add_sale():
    chk = need_login()
    if chk: return chk
    qty = float(request.form["qty"]); pp = float(request.form["pp"]); total = qty * pp; typ = request.form["type"]
    if typ == "Button": gb = "0"; sub = request.form.get("kab","Original"); unit = request.form.get("unit2","pcs"); return_url = f"/?type=Button&kab={sub}"
    else: gb = request.form.get("gb","64"); sub = request.form.get("ic","0"); unit = request.form.get("unit","pcs")
    if typ != "Button" and gb in ["4","8","16","32"]: sub = "0"
    if typ != "Button": return_url = f"/?type=Smartphone"
    with open(SALES_FILE, "a") as f: f.write(f"{date.today()}|{typ}|{gb}|{sub}|{qty}|{unit}|{pp}|{total}\n")
    return redirect(return_url)
@app.route("/receipt/board/<int:i>")
def receipt_board(i):
    chk = need_login()
    if chk: return chk
    boards = load_boards_safe()
    if not (0 <= i < len(boards)): return redirect("/")
    d, typ, gb, sub, qty, buy_pp, total = boards[i]
    label = f"{gb}GB" + (f" / {sub} IC" if sub in ["2","3"] else "") if typ=="Smartphone" else f"KABAMBE - {sub.upper()}"
    return f"""<head><meta name="viewport" content="width=device-width, initial-scale=1">{PWA_HEAD}<style>body{{font-family:Arial;max-width:600px;margin:auto;padding:20px}} .r{{background:white;padding:20px;border:2px dashed #333}} button{{width:100%;padding:12px;background:#00e676;border:none;border-radius:8px;font-weight:bold;margin-top:10px}} @media print{{.no-print{{display:none}}}} </style></head><body><div class="r"><h1 style="text-align:center">{BUSINESS_NAME}</h1><h3>🧾 BOARD RECEIPT - BRD-{1000+i}</h3><p>Date: {d} | Type: <b>{typ}</b></p><p>Group: <b>{label}</b><br>Qty: <b>{qty}</b><br>Price: {buy_pp} / board</p><h2>TOTAL: {float(total):.0f} KES</h2></div><div class="no-print"><button onclick="window.print()">🖨️ Print / PDF</button><p style="text-align:center"><a href="/">← Back</a></p></div></body>"""
@app.route("/receipt/sale/<int:i>")
def receipt_sale(i):
    chk = need_login()
    if chk: return chk
    sales = load_sales()
    if not (0 <= i < len(sales)): return redirect("/")
    d, typ, gb, sub, qty, unit, pp, total = sales[i]
    label = f"{gb}GB" + (f" / {sub} IC" if sub in ["2","3"] else "") if typ=="Smartphone" else f"KABAMBE - {sub.upper()}"
    return f"""<head><meta name="viewport" content="width=device-width, initial-scale=1">{PWA_HEAD}<style>body{{font-family:Arial;max-width:600px;margin:auto;padding:20px}} .r{{background:white;padding:20px;border:2px dashed #333}} button{{width:100%;padding:12px;background:#00e676;border:none;border-radius:8px;font-weight:bold;margin-top:10px}} @media print{{.no-print{{display:none}}}} </style></head><body><div class="r"><h1 style="text-align:center">{BUSINESS_NAME}</h1><h3>🧾 SALE RECEIPT - SALE-{2000+i}</h3><p>Date: {d} | Type: <b>{typ}</b></p><p>Group: <b>{label}</b><br>Qty: <b>{qty} {unit}</b> @ {pp}</p><h2>TOTAL: {float(total):.0f} KES</h2></div><div class="no-print"><button onclick="window.print()">🖨️ Print / PDF</button><p style="text-align:center"><a href="/">← Back</a></p></div></body>"""
@app.route("/del-board/<int:i>")
def del_board(i):
    boards = load_boards_safe()
    if 0 <= i < len(boards):
        boards.pop(i)
        with open(BOARDS_FILE, "w") as f:
            for b in boards: f.write("|".join(b)+"\n")
    return redirect("/")
@app.route("/del-sale/<int:i>")
def del_sale(i):
    sales = load_sales()
    if 0 <= i < len(sales):
        sales.pop(i)
        with open(SALES_FILE, "w") as f:
            for s in sales: f.write("|".join(s)+"\n")
    return redirect("/")
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5003))
    app.run(host="0.0.0.0", port=port, debug=True)
