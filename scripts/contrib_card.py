"""잔디 + 기여 수 카드(contrib.svg) 생성. 외부 패키지 없이 동작."""
import re, sys, html, datetime as dt, urllib.request

USER = sys.argv[1] if len(sys.argv) > 1 else "yeeeehs"
OUT = sys.argv[2] if len(sys.argv) > 2 else "contrib.svg"
SRC = sys.argv[3] if len(sys.argv) > 3 else None  # 테스트용 로컬 HTML

PALETTE = ["#ebedf0", "#c2cdd6", "#85a1b7", "#507a9b", "#3a607e"]
FONT = "-apple-system, 'Segoe UI', 'Noto Sans KR', 'Malgun Gothic', sans-serif"


def fetch():
    if SRC:
        return open(SRC, encoding="utf-8").read()
    req = urllib.request.Request(f"https://github.com/users/{USER}/contributions",
                                 headers={"User-Agent": "contrib-card"})
    return urllib.request.urlopen(req, timeout=30).read().decode("utf-8")


def parse(page):
    ids = {}
    for m in re.finditer(r'<td[^>]*ContributionCalendar-day[^>]*>', page):
        tag = m.group(0)
        d = re.search(r'data-date="([\d-]+)"', tag)
        i = re.search(r'id="([^"]+)"', tag)
        lv = re.search(r'data-level="(\d)"', tag)
        if d and i:
            ids[i.group(1)] = [d.group(1), int(lv.group(1)) if lv else 0, 0]
    for m in re.finditer(r'<tool-tip[^>]*for="([^"]+)"[^>]*>\s*([^<]*)</tool-tip>', page):
        if m.group(1) in ids:
            n = re.match(r'\s*(\d[\d,]*)', m.group(2))
            ids[m.group(1)][2] = int(n.group(1).replace(",", "")) if n else 0
    days = sorted((dt.date.fromisoformat(d), lv, c) for d, lv, c in ids.values())
    if not days:
        raise SystemExit("contribution data not found")
    return days


def streaks(days):
    counts = [c for _, _, c in days]
    longest = run = 0; best = (None, None); start = None
    for (d, _, c) in days:
        if c > 0:
            if run == 0: start = d
            run += 1
            if run > longest: longest, best = run, (start, d)
        else:
            run = 0
    # 현재 연속: 오늘 0이면 어제부터 셈
    i = len(days) - 1
    if counts[i] == 0: i -= 1
    cur = 0; cur_end = days[i][0] if i >= 0 else None
    while i >= 0 and counts[i] > 0:
        cur += 1; i -= 1
    cur_start = days[i + 1][0] if cur else None
    return cur, (cur_start, cur_end if cur else None), longest, best


def fmt(d):
    return d.strftime("%b %-d") if d else "-"


def level(c):
    # 기여 수에 따른 색 단계 (0~4)
    return 0 if c == 0 else 1 if c < 3 else 2 if c < 7 else 3 if c < 15 else 4


def build(days):
    total = sum(c for _, _, c in days)
    cur, (cs, ce), longest, (ls, le) = streaks(days)
    W, cell, gap = 984, 13, 3
    first = days[0][0]
    weeks = (days[-1][0] - first).days // 7 + 1
    grid_w = weeks * (cell + gap) - gap
    gx = (W - grid_w) / 2
    gy = 190
    H = gy + 7 * (cell + gap) + 52
    o = []
    o.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">')
    o.append(f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="12" fill="#ffffff" stroke="#d0d7de"/>')
    o.append(f'<g font-family="{FONT}">')
    # 통계 3칸
    stats = [(f"{total:,}", "Total Contributions", f"{fmt(first)} – Present", "#1f2328"),
             (f"{cur}", "Current Streak", f"{fmt(cs)} – {fmt(ce)}" if cur else "-", "#1f2328"),
             (f"{longest}", "Longest Streak", f"{fmt(ls)} – {fmt(le)}" if longest else "-", "#1f2328")]
    for k, (num, label, sub, col) in enumerate(stats):
        cx = W * (k * 2 + 1) / 6
        if k == 1:
            o.append(f'<circle cx="{cx}" cy="70" r="38" fill="none" stroke="#5b81bb" stroke-width="5"/>')
            o.append(f'<text x="{cx}" y="81" text-anchor="middle" font-size="30" font-weight="700" fill="{col}">{num}</text>')
            o.append(f'<text x="{cx}" y="134" text-anchor="middle" font-size="14" fill="#57606a">{label}</text>')
            o.append(f'<text x="{cx}" y="153" text-anchor="middle" font-size="11.5" fill="#8c959f">{html.escape(sub)}</text>')
        else:
            o.append(f'<text x="{cx}" y="82" text-anchor="middle" font-size="32" font-weight="700" fill="{col}">{num}</text>')
            o.append(f'<text x="{cx}" y="120" text-anchor="middle" font-size="14" fill="#57606a">{label}</text>')
            o.append(f'<text x="{cx}" y="140" text-anchor="middle" font-size="11.5" fill="#8c959f">{html.escape(sub)}</text>')
    for k in (1, 2):
        x = W * k / 3
        o.append(f'<line x1="{x}" y1="36" x2="{x}" y2="146" stroke="#d8dee4"/>')
    # 잔디
    first_sun = first - dt.timedelta(days=(first.weekday() + 1) % 7)
    last_month = None
    for d, lv, c in days:
        wk = (d - first_sun).days // 7
        dow = (d.weekday() + 1) % 7
        x = gx + wk * (cell + gap); y = gy + dow * (cell + gap)
        o.append(f'<rect x="{x:.1f}" y="{y}" width="{cell}" height="{cell}" rx="2.5" fill="{PALETTE[level(c)]}"><title>{d}: {c}</title></rect>')
        if d.day <= 7 and dow == 0 and d.month != last_month:
            last_month = d.month
            o.append(f'<text x="{x:.1f}" y="{gy-8}" font-size="11" fill="#57606a">{d.strftime("%b")}</text>')
    # 범례
    ly = gy + 7 * (cell + gap) + 16
    lx = gx + grid_w - 5 * (cell + gap) - 30
    o.append(f'<text x="{lx-8}" y="{ly+10}" text-anchor="end" font-size="11" fill="#57606a">Less</text>')
    for i, col in enumerate(PALETTE):
        o.append(f'<rect x="{lx+i*(cell+gap):.1f}" y="{ly}" width="{cell}" height="{cell}" rx="2.5" fill="{col}"/>')
    o.append(f'<text x="{lx+5*(cell+gap)+4:.1f}" y="{ly+10}" font-size="11" fill="#57606a">More</text>')
    o.append(f'<text x="{gx}" y="{ly+10}" font-size="11" fill="#8c959f">Updated {dt.date.today().isoformat()}</text>')
    o.append('</g></svg>')
    return "\n".join(o)


if __name__ == "__main__":
    svg = build(parse(fetch()))
    open(OUT, "w", encoding="utf-8").write(svg)
    print("wrote", OUT)
