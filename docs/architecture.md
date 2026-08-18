# アーキテクチャと設計判断

このドキュメントは「何を選んだか」ではなく **「なぜそれを選び、何を捨てたか」** を記録する。

---

## 1. 調査した類似プロジェクト

実装前に既存のOSSを調査した。結論から言うと、**この2つを繋いだものが存在しない**。

| プロジェクト | ⭐ | 客観計測 | LLMコーチ層 | 評価/テスト |
|---|---|---|---|---|
| [ActivityWatch](https://github.com/ActivityWatch/activitywatch) | 18.6k | ✅ | ❌ | — |
| [ericblue/habit-sprint](https://github.com/ericblue/habit-sprint) | 13 | ❌ | ✅ | ✅ 889 tests |
| [kaymen99/personal-ai-assistant](https://github.com/kaymen99/personal-ai-assistant) | 178 | ❌ | ✅ | ❌ なし |
| [aegra/aegra](https://github.com/aegra/aegra) | 1.1k | — | — | — |
| [williamlmao/notion-journal-bot](https://github.com/williamlmao/notion-journal-bot) | 3 | ❌ | ❌ | ❌ |
| **このプロジェクト** | — | ✅ | ✅ | ✅ |

### 再利用した設計

**habit-sprint（決定論エンジン + LLM-as-UI）**

作者の原則をそのまま採用した：

> エンジンが全ての算術を所有する。LLM はスコアもストリークも計算しない。

これにより得られるもの：

- **再現性** — 同じアクションを2回呼べば同じ結果
- **監査可能性** — 全ての状態変更が SQLite に残る
- **幻覚の排除** — LLM がスキーマから逸脱できない
- **回復性** — LLM が会話の途中で落ちても、コミット済みの状態は無傷

`SKILLS.md` 相当の JSON 契約でアクションを定義する方式も踏襲する。

**ActivityWatch（ローカル REST API を読むだけ）**

改造しない。`http://localhost:5600/api/0` を読むクライアントとして扱う。
これで watcher のメンテナンス（Windows/macOS/Linux/Android、ブラウザ拡張）を
すべて上流に任せられる。

**openclaw accountability-coach（フォローアップ設計）**

- 2時間無返答ならフォローアップを1回だけ
- 連続ミス時にトーンを変える（ただし説教はしない）
- 確認は低摩擦に（チャット返信のみで完了する）

状態を `~/habits/log.json` に置く点は**採用しない**（並行書き込みで壊れる）。SQLite を使う。

### 採用しなかった設計と、その理由

**階層型マルチエージェント（kaymen99 型）**

Supervisor + 5サブエージェントの構成。**評価もテストも存在しない**。
エラーハンドリングとフォールバックの記述もない。

このプロジェクトは単一 ReAct ループで足りる。ツールは6個。
サブエージェントを足すのは、**失敗モードがそれを要求したときだけ**にする。

**Aegra / LangGraph Platform 相当の常時稼働インフラ**

FastAPI + PostgreSQL + Redis + OpenTelemetry。cron 内蔵で `SKIP LOCKED` による
多重起動防止まである。設計としては良い。

だが **1日2回・数百トークンの実行に対して明確に過剰**。
ローカル cron で足りる。多重起動防止の考え方だけ借りる（実行前にロックファイルを見る）。

**Notion を計算エンジンとして使う**

初期案ではこれを検討したが、却下した：

- Notion API はレイテンシが大きく、リトライ設計が必要になる
- 集計クエリが書きづらい
- LLM が Notion の行を読んで暗算する構造になり、habit-sprint の原則に反する

→ **SQLite が真実の源。Notion は書き込み専用のミラー（表示層）。**

**自己申告のみの記録**

最初の設計はこれだった。調査で棄却した。詳細は README「なぜ作るのか」を参照。

---

## 2. iOS の制約と、その回避策

### スクリーンタイム API は行き止まり

ネイティブアプリを書いても解決しない。Apple Developer Forums で確認済み：

> DeviceActivity の拡張機能はサンドボックス化されており、データを拡張機能の外で使えない。
> それを使っているアプリ本体からすら読めない。print でのデバッグも、通知送信も、
> API 呼び出しも、Core Data への保存もできない。

`react-native-device-activity` のようなラッパーが存在しても、この壁は越えられない。
**この経路は完全に捨てる。**

### 採用：iOS ショートカットの個人用オートメーション

[Apple 公式ドキュメント](https://support.apple.com/en-hk/guide/shortcuts/apdfbdbd7123/ios)で確認した事実：

- 「アプリが**開かれた**とき」と「アプリが**閉じられた**とき」の両方のトリガーが存在する
- 「即座に実行」＋「実行時に通知」オフにできる（毎回の確認タップが不要）
- `URL の内容を取得`（POST / JSON）で Webhook を叩ける

**open と close の両方が飛べば、滞在時間はサーバー側で計算できる。**

### Webhook の受け口：新規インフラをゼロにする

```
iPhone: ジャンププラスを開く / 閉じる
   ↓ ショートカット自動化（即座に実行・通知オフ）
   ↓ POST https://hooks.slack.com/services/...
Slack: #guardian-events（専用チャンネル）
   ↓ エンジンがチャンネルを読む
SQLite: open/close をペアリング → 滞在分数
```

Slack Incoming Webhook は **URL 1本・認証ヘッダ不要**。ショートカットから最も叩きやすい。
イベントは1日20件程度で、レート制限には全く触れない。

**Slack がイベントログを兼ねる。サーバーを1台も立てない。**

将来ズレたら Cloudflare Tunnel に差し替える。その時もエンジン側の
`get_phone_events` の実装を差し替えるだけで済むよう、ツール境界で分離しておく。

---

## 3. 指標の設計

### なぜ「漫画の分数」を主指標にしないのか

初期案の主指標は「漫画を何分減らしたか」だった。iOS の制約を調べた結果、
**逆に正しい指標に変わった。**

漫画の分数は iOS 側にあり、計測精度が中程度にしかならない。
一方 **「やりたかったことをやれた時間」は PC 側にあり、高精度で自動計測できる。**

さらに、負の指標（〜しなかった）より正の指標（〜できた）のほうが、
リテンション研究の言う「罪悪感ドリブンの復帰 → 離脱」パターンを避けられる。

### 主指標：実行率

```
実行率 = 朝に宣言した「重要な2割」の実測分 ÷ 60分
```

**朝の宣言が、その日の計測ルールを定義する。**

汎用のカテゴリ分類ルール（「このドメイン群＝仕事」）では成立しない。
「今日の重要な2割」は毎日変わるからである。

したがって朝のループは、宣言と同時に **計測対象（アプリ名 / ドメイン）を確定させる**
必要がある。これが本プロジェクトにおけるコンテキストエンジニアリングの中心課題になる。

### 夜：計測不能を証拠に変換する

夜の目的は「読書」と「会社のことを考える」。
**「考える」は原理的に計測できない。**

したがって成果物（proof）に変換する：夜スロットの終わりに 1〜3行のメモを残す。

これは調査で判明した「証拠を要求するアプリはチェックボックスより劇的に効果が高い」に
対応する。副次的に、このメモは90日分溜まると資産になる。

### 較正層が計測系の回帰テストになる

週次スクリーンタイムの合計値（手動入力・週1回）を、Webhook から計算した
滞在分数の合計と突き合わせる。

乖離が閾値を超えたら **計測系が壊れている** と判定する。
評価は LLM の出力だけでなく、**計測インフラ自体にも掛ける。**

---

## 4. 実行環境

ActivityWatch はローカルにしか存在しないため、GitHub Actions の cron からは届かない。

| 何を | どこで |
|---|---|
| 朝夜週次の本体実行 | ローカル cron / launchd |
| Golden dataset に対する評価 CI | GitHub Actions（[langfuse/experiment-action](https://langfuse.com/resources/engineering/golden-dataset-evaluation)） |
| 週次の公開ログ | エンジンが Markdown 生成 → git commit → push |

**動くのはローカル、成果物は公開。**

---

## 5. ツール境界（6個）

記事の指針「3〜7個の良いツール」に収める。

| ツール | 責務 | 副作用 |
|---|---|---|
| `get_pc_activity(date, slot, target)` | ActivityWatch から対象の実測分を返す | なし |
| `get_phone_events(date, slot)` | Slack チャンネルから open/close を読み、滞在分を返す | なし |
| `read_log(range)` | 過去の宣言・実績・一致率を返す | なし |
| `write_log(entry)` | SQLite に書き、Notion にミラー | あり |
| `send_slack(text)` | DM に送る | あり |
| `get_calendar(date)` | その日の予定を返す（非現実的な提案を避けるため） | なし |

副作用のあるツールは2つだけ。残り4つは読み取り専用。
これにより評価時に副作用をモックする範囲が小さくなる。

---

## 6. 評価

Langfuse の[ガイダンス](https://langfuse.com/resources/engineering/golden-dataset-evaluation)に従う：

> まず20〜50件で粗い回帰は捕まる。多様な100件は、似た1000件に勝つ。

Golden dataset は [evals/golden/questions.md](../evals/golden/questions.md) で構築する。
評価軸（rubric）も同ファイルに定義してある。

---

## 7. 意図的に作らないもの

- サブエージェント / マルチエージェント構成
- Web UI（Notion が表示層）
- 他人へのオンボーディング機構（Week 4 で3人配布するまで不要）
- ゲーミフィケーション、ストリーク演出
- モバイルアプリ
- SWE-bench 的なスコア追求

これらは **失敗モードが要求したときに初めて追加する。**
