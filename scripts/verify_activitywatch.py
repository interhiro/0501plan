#!/usr/bin/env python3
"""Day 1 の計測疎通検証。

朝夜スロットのデータが ActivityWatch から本当に取れるかだけを確かめる。
LLM は使わない。依存ライブラリもない（標準ライブラリのみ）。

    python3 scripts/verify_activitywatch.py
    python3 scripts/verify_activitywatch.py --slot night --target docs.google.com
    python3 scripts/verify_activitywatch.py --date 2026-08-17
"""

import argparse
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import date, datetime, time, timedelta, timezone

JST = timezone(timedelta(hours=9))

SLOTS = {
    "morning": (time(6, 0), time(7, 0)),
    "night": (time(21, 0), time(22, 0)),
}

WINDOW_TYPES = {"currentwindow"}
WEB_TYPES = {"web.tab.current"}
AFK_TYPES = {"afkstatus"}


class NotReachable(Exception):
    pass


def api_get(base, path, params=None):
    url = f"{base}/api/0{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(url, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        raise NotReachable(str(exc.reason)) from exc
    except OSError as exc:
        raise NotReachable(str(exc)) from exc


def parse_ts(raw):
    """ActivityWatch の ISO8601 タイムスタンプを aware datetime にする。"""
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    return datetime.fromisoformat(raw)


def overlap_seconds(ev_start, ev_duration, win_start, win_end):
    """イベントとスロットの重なりを秒で返す。

    ActivityWatch はスロットに少しでも掛かるイベントを丸ごと返してくるので、
    はみ出した分を切り落とさないと分数が過大になる。
    """
    ev_end = ev_start + timedelta(seconds=ev_duration)
    start = max(ev_start, win_start)
    end = min(ev_end, win_end)
    return max(0.0, (end - start).total_seconds())


def domain_of(url):
    try:
        host = urllib.parse.urlparse(url).netloc
    except ValueError:
        return "(不明)"
    return host[4:] if host.startswith("www.") else (host or "(不明)")


def collect(base, buckets, win_start, win_end):
    """スロット内の実測を集計する。

    アプリ別・ドメイン別・タイトル別は「同じ実時間」を別の watcher が
    別角度から見たもの。合算すると二重計上になるため、集計表そのものを
    watcher ごとに分けて持つ。
    """
    by_app = defaultdict(float)
    by_domain = defaultdict(float)
    by_window_title = defaultdict(float)
    by_web_title = defaultdict(float)
    active_seconds = 0.0

    params = {
        "start": win_start.isoformat(),
        "end": win_end.isoformat(),
        "limit": 10000,
    }

    for bucket_id, meta in buckets.items():
        btype = meta.get("type", "")
        if btype not in WINDOW_TYPES | WEB_TYPES | AFK_TYPES:
            continue

        events = api_get(base, f"/buckets/{urllib.parse.quote(bucket_id)}/events", params)
        for ev in events:
            secs = overlap_seconds(parse_ts(ev["timestamp"]), ev.get("duration", 0.0),
                                   win_start, win_end)
            if secs <= 0:
                continue
            data = ev.get("data", {})

            if btype in WINDOW_TYPES:
                by_app[data.get("app", "(不明)")] += secs
                if data.get("title"):
                    by_window_title[data["title"]] += secs
            elif btype in WEB_TYPES:
                by_domain[domain_of(data.get("url", ""))] += secs
                if data.get("title"):
                    by_web_title[data["title"]] += secs
            elif btype in AFK_TYPES and data.get("status") == "not-afk":
                active_seconds += secs

    return by_app, by_domain, by_window_title, by_web_title, active_seconds


def show(label, table, limit=8):
    print(f"\n{label}:")
    if not table:
        print("    (データなし)")
        return
    for name, secs in sorted(table.items(), key=lambda kv: -kv[1])[:limit]:
        print(f"  {secs / 60:6.1f}分  {name}")


def main():
    ap = argparse.ArgumentParser(description="朝夜スロットの計測が取れるか検証する")
    ap.add_argument("--date", default=None, help="対象日 YYYY-MM-DD（既定: 今日）")
    ap.add_argument("--slot", choices=["morning", "night", "both"], default="both")
    ap.add_argument("--target", default=None,
                    help="計測対象（ドメイン/アプリ名の部分一致）。実行率を出す")
    ap.add_argument("--host", default="localhost")
    ap.add_argument("--port", type=int, default=5600)
    args = ap.parse_args()

    base = f"http://{args.host}:{args.port}"
    target_day = date.fromisoformat(args.date) if args.date else datetime.now(JST).date()

    try:
        buckets = api_get(base, "/buckets/")
    except NotReachable as exc:
        print(f"❌ ActivityWatch に接続できない: {base}\n   理由: {exc}\n\n"
              "   ActivityWatch が起動しているか確認する（aw-qt を起動）。\n"
              "   ポートが違う場合は --port で指定する。", file=sys.stderr)
        return 1

    print(f"ActivityWatch: {base}  ✅ 接続OK")

    print("\n検出したバケット:")
    for bucket_id, meta in sorted(buckets.items()):
        print(f"  {bucket_id:<40} ({meta.get('type', '?')})")

    has_window = any(m.get("type") in WINDOW_TYPES for m in buckets.values())
    has_web = any(m.get("type") in WEB_TYPES for m in buckets.values())

    if not has_window:
        print("\n⚠️  ウィンドウ watcher のバケットがない。aw-watcher-window が動いていない。")
    if not has_web:
        print("\n⚠️  ブラウザ拡張のバケットがない。ドメイン別の分数が出ないため、\n"
              "    朝の宣言（例: docs.google.com）を計測できない。拡張を入れること。\n"
              "    → docs/setup-activitywatch.md の手順2")

    slots = ["morning", "night"] if args.slot == "both" else [args.slot]
    results = {}

    for slot in slots:
        s, e = SLOTS[slot]
        win_start = datetime.combine(target_day, s, tzinfo=JST)
        win_end = datetime.combine(target_day, e, tzinfo=JST)
        span_min = (win_end - win_start).total_seconds() / 60

        label = "朝" if slot == "morning" else "夜"
        print("\n" + "─" * 58)
        print(f"{label}スロット  {target_day} "
              f"{s.strftime('%H:%M')}–{e.strftime('%H:%M')} (Asia/Tokyo)")
        print("─" * 58)

        try:
            by_app, by_domain, by_win_title, by_web_title, active = collect(
                base, buckets, win_start, win_end)
        except NotReachable as exc:
            print(f"❌ イベント取得に失敗: {exc}", file=sys.stderr)
            return 1

        show("アプリ別", by_app)
        show("ドメイン別", by_domain)
        print(f"\n活動時間（非AFK）: {active / 60:.1f}分 / {span_min:.0f}分")

        if args.target:
            needle = args.target.lower()

            def matched_in(table):
                return sum(secs for name, secs in table.items() if needle in name.lower())

            # 各表は同じ実時間を別 watcher が見たもの。合算せず、最も長く捉えた1つを採る。
            per_source = {
                "アプリ": matched_in(by_app),
                "ドメイン": matched_in(by_domain),
                "ウィンドウタイトル": matched_in(by_win_title),
                "タブタイトル": matched_in(by_web_title),
            }
            source, matched = max(per_source.items(), key=lambda kv: kv[1])
            rate = matched / 60 / span_min * 100 if span_min else 0
            hit = f"（{source}で一致）" if matched > 0 else "（一致なし）"
            print(f'\n対象 "{args.target}" の実測: '
                  f"{matched / 60:.1f}分 / {span_min:.0f}分  → 実行率 {rate:.0f}% {hit}")

        results[slot] = (by_app, by_domain, active)

    print("\n" + "═" * 58)
    print("Day 1 合格条件")
    print("═" * 58)
    checks = [
        ("バケットを検出できる", bool(buckets)),
        ("ウィンドウ watcher が動いている", has_window),
        ("ブラウザ拡張が入っている（ドメイン別が出る）", has_web),
        ("いずれかのスロットでアプリ別の分数が出る",
         any(r[0] for r in results.values())),
        ("いずれかのスロットでドメイン別の分数が出る",
         any(r[1] for r in results.values())),
    ]
    for text, ok in checks:
        print(f"  [{'x' if ok else ' '}] {text}")

    if all(ok for _, ok in checks):
        print("\n✅ 全項目クリア。Day 2（エンジン実装）に進んでよい。")
        return 0

    print("\n⚠️  未達の項目がある。ここが崩れると設計ごと変わるので、\n"
          "    先に進まずに docs/setup-activitywatch.md を確認すること。")
    return 2


if __name__ == "__main__":
    sys.exit(main())
