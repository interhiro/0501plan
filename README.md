# 朝夜ガーディアン (Morning-Night Guardian)

朝と夜の各1時間で、**「今日の重要な2割」を決めて実際に手を動かせたか**を計測するシングルエージェント。

自己申告ではなく、**実測**で測る。

---

## なぜ作るのか

朝1時間・夜1時間、合計 **週14時間 / 年間約700時間** が意図しない使い方に溶けていた。
これはフルタイム労働の17.5週間分に相当する。

既存の習慣アプリでは解決しなかった。理由は調査で判明している：

> チェックボックスを押すだけのアプリは、証拠・公開報告・自動データ取得を求めるアプリより劇的に効果が低い
> — [Sahha: health app churn](https://sahha.ai/blog/health-app-churn-retention/)

ヘルスアプリのDay-1リテンションは20〜30%。AIアプリは非AIアプリより **30%速く解約** される
（[TechCrunch, 2026-03](https://techcrunch.com/2026/03/10/ai-powered-apps-struggle-with-long-term-retention-new-report-shows/)）。

したがってこのプロジェクトは、最初から次の3点を設計に組み込む：

1. **自動データ取得** — PCの作業時間は ActivityWatch で実測する
2. **証拠** — 夜の成果は1〜3行のメモとして残す
3. **公開報告** — 週次の実測値をこのリポジトリに公開する

3つ目は宣伝ではなく機能である。社会的アカウンタビリティを持つアプリは月次チャーンが
20〜35%低い（[Mindster](https://mindster.com/mindster-blogs/fitness-app-user-retention/)）。

---

## 計測する4つの数字

| # | 指標 | 定義 | 取得方法 | 精度 |
|---|------|------|----------|------|
| 1 | **実行率**（主指標） | 朝に宣言した「重要な2割」の実測分 ÷ 60分 | ActivityWatch | 自動・高 |
| 2 | **産出率** | 夜スロットで成果物メモが残った日の割合 | 手動1行 | 証拠ベース |
| 3 | **離脱分数** | 朝夜スロット内のジャンププラス滞在分数 | iOSショートカット → Webhook | 半自動・中 |
| 4 | **較正値** | 週次スクリーンタイム合計 | 週1回手動 | 週次・取りこぼし検出用 |

### 主指標の肝

**朝の宣言が、その日の計測ルールを定義する。**

```
朝 06:55  Agent「今日の重要な2割は？」
          → 「提案書のドラフト」
          Agent「計測対象は？」
          → docs.google.com
          ↓ エンジンが「本日の対象 = docs.google.com」を記録

夜 22:00  ActivityWatch で実測
          → 「朝スロット60分中、42分。実行率 70%」
```

汎用のカテゴリ分類では成立しない。宣言が毎日ルールを作るから成立する。

### #4 が #3 を検証する

Webhook が取りこぼしたイベントは、週次スクリーンタイムの実数と突き合わせれば検出できる。
**計測系そのものに回帰テストが入っている。**

---

## アーキテクチャ

```
┌─ 決定論エンジン（Python + SQLite）── 算術を全所有 ──────┐
│  events / sessions / intentions / actuals / weekly      │
│  JSON契約 {"action": "...", "payload": {...}}            │
│  LLM はここで一切計算しない                              │
└────────────────────┬─────────────────────────────────────┘
                     │
         ┌───────────┴───────────┐
         │  LangGraph 単一ループ  │  ← LLM は文章生成のみ
         └───────────┬───────────┘
                     │ 6 tools
   ┌─────────┬───────┼─────────┬──────────┬──────────┐
   ▼         ▼       ▼         ▼          ▼          ▼
get_pc_   get_phone_ read_log write_log send_slack get_
activity  events                                    calendar
(aw local)(Slack ch)(SQLite)(SQLite+Notion)(DM)   (GCal)
```

設計の詳細と、そう決めた理由は [docs/architecture.md](docs/architecture.md) を参照。

---

## セットアップ

| 手順書 | 内容 |
|--------|------|
| [docs/setup-activitywatch.md](docs/setup-activitywatch.md) | PC側の自動計測 |
| [docs/setup-ios-shortcuts.md](docs/setup-ios-shortcuts.md) | iPhone/iPad側のイベント送信 |

計測が本当に取れるかを、LLMを一切使わずに検証するスクリプト：

```bash
python3 scripts/verify_activitywatch.py
```

依存ライブラリなし（標準ライブラリのみ）。

---

## 開発状況

| Day | 内容 | 状態 |
|-----|------|------|
| 1 | 計測の疎通検証 / Golden 20 / 設計doc | 🔄 進行中 |
| 2 | 決定論エンジン（SQLite + JSON契約 + pytest）。**LLMなし** | ⬜ |
| 3 | LangGraph 単一ループ + 6ツール + Langfuse評価 | ⬜ |
| 4 | Notionミラー + cron + 週次公開 → **4週間の本番運用開始** | ⬜ |

Day 1 で LLM を1行も書かないのは意図的。計測が崩れたら設計ごと変わるため。

---

## 既知の限界（正直に）

1. **iOSのスクリーンタイムAPIからはデータを取り出せない。**
   Apple のサンドボックスにより、`DeviceActivityReportExtension` の外にデータを出せない
   （[Apple Developer Forums](https://developer.apple.com/forums/thread/816561)）。
   ネイティブアプリを書いても解決しない。だから iOS ショートカット経由にしている。

2. **iOSの個人用オートメーションは取りこぼす。**
   再起動後やオフライン時にイベントが飛ばないことがある。だから週次較正が必須。

3. **Safari で読まれた分は捕捉できない。**
   ショートカットはアプリ単位でしかトリガーを張れない。

4. **4週間の結果はハネムーン期のもの。**
   AIによるナッジは30〜60日は効くが、長期の行動変容では人間のコーチに劣るという研究がある。
   したがって **8週目に再測定** し、その結果も公開する。

---

## 技術選定

| 層 | 選定 | 理由 |
|----|------|------|
| 計測 | [ActivityWatch](https://github.com/ActivityWatch/activitywatch) | ⭐18.6k / MPL-2.0 / ローカルREST API |
| 状態 | SQLite | エンジンが全算術を所有する |
| 表示 | Notion（ミラー） | 既存の習慣面。計算には使わない |
| エージェント | LangGraph（単一ReActループ） | 本番デフォルト |
| モデル | Claude Sonnet 4.6 | 差し替え可能な前提 |
| 観測+評価 | Langfuse | Golden dataset → CI回帰まで一本 |
| 対話面 | Slack DM | 既存 |
| 実行 | ローカル cron + GitHub Actions（評価CIのみ） | ActivityWatch はローカルにしか無い |

**採用しなかったもの**：階層型マルチエージェント、常時稼働インフラ（Aegra等）、
Notion を計算エンジンに使う構成、自己申告のみの記録。理由は
[docs/architecture.md](docs/architecture.md) に記載。

---

## 週次ログ

4週間の実測値をここに公開する（Day 4 以降）。

- `logs/` — 週次の実測データと振り返り

---

## License

MIT
