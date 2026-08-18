# セットアップ：ActivityWatch（PC側の自動計測）

主指標である **実行率**（朝に宣言した「重要な2割」を何分やれたか）を測る層。

所要時間：15分程度。

---

## 1. インストール

[activitywatch.net](https://activitywatch.net/) または
[GitHub Releases](https://github.com/ActivityWatch/activitywatch/releases) から
OS に合ったものを入れる。

| OS | 方法 |
|---|---|
| macOS | `brew install --cask activitywatch` または dmg |
| Windows | インストーラ（起動時に自動起動を有効にする） |
| Linux | tarball を展開して `aw-qt` を起動 |

起動すると以下が同時に立ち上がる：

- `aw-server` — ローカル REST API（**ポート 5600**）
- `aw-watcher-window` — アクティブなアプリ名とウィンドウタイトル
- `aw-watcher-afk` — キーボード/マウスの活動（離席検出）

---

## 2. ブラウザ拡張を入れる（重要）

**これが無いと「Chrome を42分使った」までしか分からず、
「docs.google.com を42分」が分からない。**

朝の宣言（例：「提案書のドラフト」→ `docs.google.com`）を計測するには必須。

- Chrome: [ActivityWatch Web Watcher](https://chromewebstore.google.com/detail/activitywatch-web-watcher/nglaklhklhcoonedhgnpgddginnjdadi)
- Firefox: [aw-watcher-web](https://github.com/ActivityWatch/aw-watcher-web)

インストール後、拡張のアイコンが緑（サーバー接続OK）になっていることを確認する。

---

## 3. 動いているか確認

ブラウザで http://localhost:5600 を開く。ダッシュボードが出れば成功。

API を直接叩いて確認する場合：

```bash
curl -s http://localhost:5600/api/0/buckets/ | head -c 500
```

`aw-watcher-window_<ホスト名>` のようなキーが並んでいれば OK。

---

## 4. 朝夜スロットのデータが取れるか検証する

**Day 1 の本題はここ。** LLM を一切使わずに、計測が成立するかだけを確かめる。

```bash
python3 scripts/verify_activitywatch.py
```

依存ライブラリなし（Python 標準ライブラリのみ）。

### 出力例

```
ActivityWatch: http://localhost:5600  ✅ 接続OK

検出したバケット:
  aw-watcher-window_macbook        (currentwindow)
  aw-watcher-afk_macbook           (afkstatus)
  aw-watcher-web-chrome            (web.tab.current)

──────────────────────────────────────────────
朝スロット  2026-08-18 06:00–07:00 (Asia/Tokyo)
──────────────────────────────────────────────
アプリ別:
   28.4分  Google Chrome
   11.2分  Visual Studio Code
    3.1分  Slack

ドメイン別:
   19.7分  docs.google.com
    6.0分  github.com
    2.7分  mail.google.com

活動時間（非AFK）: 42.7分 / 60分
```

### 特定の対象だけ測る

朝の宣言で決まる「今日の計測対象」を指定して確認できる：

```bash
python3 scripts/verify_activitywatch.py --target docs.google.com
```

```
対象 "docs.google.com" の実測: 19.7分 / 60分  → 実行率 33%
```

### 過去日を見る

```bash
python3 scripts/verify_activitywatch.py --date 2026-08-17 --slot night
```

---

## 5. Day 1 の合格条件

以下が満たせたら、Day 2（エンジン実装）に進んでよい。

- [ ] `verify_activitywatch.py` がバケットを検出できる
- [ ] 朝スロット・夜スロットの両方で**アプリ別の分数**が出る
- [ ] ブラウザ拡張が入っていて**ドメイン別の分数**が出る
- [ ] `--target` で特定ドメインを指定したとき、体感と大きくズレない

**ここが崩れたら設計ごと変わる。** 先に進まずに報告すること。

---

## トラブルシューティング

| 症状 | 対処 |
|---|---|
| `Connection refused` | ActivityWatch が起動していない。`aw-qt` を起動する |
| ドメイン別が空 | ブラウザ拡張が未インストール、または拡張がサーバーに繋がっていない |
| 分数が体感より少ない | AFK 検出が働いている。離席扱いの閾値は ActivityWatch 側の設定 |
| ポートが 5600 でない | `--port` オプションで指定する |

---

## 補足：Android について

ActivityWatch は [Android アプリ](https://play.google.com/store/apps/details?id=net.activitywatch.android)
も提供している。ただし公式が「開発初期段階でバグの可能性あり」と明記している。

本プロジェクトでは **iPhone/iPad が対象端末**のため使わない。
iOS 側は [setup-ios-shortcuts.md](setup-ios-shortcuts.md) を参照。
