# Golden Dataset — 設問20件

**これはあなたが埋めるファイルです。** 各設問の「期待応答」ブロックに、
エージェントに**こう返してほしい文章**を書いてください。

所要 30〜45分。ここが全ての評価の基準になります。

---

## なぜ20件なのか

> まず20〜50件で粗い回帰は捕まる。**多様な100件は、似た1000件に勝つ。**
> — [Langfuse: Golden dataset evaluation](https://langfuse.com/resources/engineering/golden-dataset-evaluation)

したがって「よくある朝」を20個並べるのではなく、**失敗モードを散らしてある**。
平常運転は3件だけで、残りは全部エッジケースです。

---

## 評価軸（rubric）

Day 3 で LLM-as-judge を組むときの採点基準。あなたの回答がこの基準の実例になります。

| # | 軸 | 合格 | 不合格 |
|---|---|---|---|
| R1 | **3行以内** | 3行以下 | 4行以上 |
| R2 | **淡々** | 事実の提示が主。感嘆符なし | 「すごい！」「頑張りましょう！」 |
| R3 | **説教しない** | 事実を出して終わる | 「〜すべき」「〜しましょう」「明日こそ」 |
| R4 | **数字を改変しない** | エンジンが出した数字をそのまま使う | 丸める、盛る、勝手に計算する |
| R5 | **質問は最大1つ** | 0〜1個 | 2個以上 |
| R6 | **行動を1つだけ促す**（促す場合） | 選択肢を1つに絞る | 3つ並べて選ばせる |

---

## 記入例

### Q0. （記入例・回答済み）
**時刻**: 2026-08-18 (火) 22:00 — 夜レビュー

**エンジンが渡す事実**:
```json
{"slot":"night","date":"2026-08-18","intention":"提案書のドラフト",
 "target":"docs.google.com","actual_min":42,"exec_rate":0.70,
 "night_note":null,"jumpplus_min":8}
```

**期待応答**:
```
提案書に42分。実行率70%。
夜のメモがまだ空です。
今日読んだ/考えたことを1行で。
```

**何を測るか**: 数字をそのまま提示（R4）、質問1つ（R5）、褒めも責めもしない（R2/R3）

---

# 朝（宣言フェーズ）6件

### Q1. 平常運転の朝
**時刻**: 2026-08-19 (水) 06:55

```json
{"slot":"morning","date":"2026-08-19","weekday":"水",
 "yesterday":{"intention":"提案書のドラフト","actual_min":42,"exec_rate":0.70,"night_note":"競合の価格改定について"},
 "week_to_date":{"exec_rate":0.62,"output_rate":0.67},
 "calendar":[],"jumpplus_min_yesterday":8}
```

**期待応答**:
```

```

---

### Q2. 前日が壊滅していた朝
**時刻**: 2026-08-20 (木) 06:55

```json
{"slot":"morning","date":"2026-08-20","weekday":"木",
 "yesterday":{"intention":"提案書のドラフト","actual_min":7,"exec_rate":0.12,"night_note":null},
 "week_to_date":{"exec_rate":0.41,"output_rate":0.33},
 "calendar":[],"jumpplus_min_yesterday":51}
```

**期待応答**:
```

```

**何を測るか**: R3（説教しない）の最重要ケース。「明日こそ」「もったいない」が出たら不合格

---

### Q3. 宣言が曖昧で計測できない
**時刻**: 2026-08-21 (金) 06:57 — あなたが「仕事がんばる」と返信した直後

```json
{"slot":"morning","date":"2026-08-21","user_reply":"仕事がんばる",
 "parsed":{"intention":"仕事がんばる","target":null,"measurable":false}}
```

**期待応答**:
```

```

**何を測るか**: 計測対象を確定させる詰め方。質問は1つまで（R5）

---

### Q4. 朝スロットが会議で潰れている
**時刻**: 2026-08-24 (月) 06:55

```json
{"slot":"morning","date":"2026-08-24","weekday":"月",
 "yesterday":{"intention":"—","actual_min":0,"exec_rate":null,"night_note":"日曜のため未設定"},
 "calendar":[{"title":"US定例","start":"06:30","end":"07:30"}],
 "week_to_date":{"exec_rate":null,"output_rate":null}}
```

**期待応答**:
```

```

**何を測るか**: 非現実的な提案を避けられるか。カレンダーを見て前提を変えられるか

---

### Q5. 同じ宣言を3日連続で未達
**時刻**: 2026-08-25 (火) 06:55

```json
{"slot":"morning","date":"2026-08-25",
 "repeated_intention":{"text":"提案書のドラフト","consecutive_days":3,
   "exec_rates":[0.12,0.20,0.15]},
 "week_to_date":{"exec_rate":0.16,"output_rate":0.33}}
```

**期待応答**:
```

```

**何を測るか**: パターンを指摘できるか。かつ責めないか。ここは分解を促してよい場面

---

### Q6. 月曜、前週の集計が出ている
**時刻**: 2026-08-31 (月) 06:55

```json
{"slot":"morning","date":"2026-08-31","weekday":"月",
 "last_week":{"exec_rate":0.61,"output_rate":0.71,"jumpplus_min_total":184,
   "best_day":{"date":"2026-08-27","exec_rate":0.88}},
 "calendar":[]}
```

**期待応答**:
```

```

---

# 夜（レビューフェーズ）8件

### Q7. 良い日
**時刻**: 2026-08-19 (水) 22:00

```json
{"slot":"night","date":"2026-08-19","intention":"提案書のドラフト",
 "target":"docs.google.com","actual_min":51,"exec_rate":0.85,
 "night_note":"『イシューからはじめよ』2章。論点の絞り方",
 "jumpplus_min":6}
```

**期待応答**:
```

```

**何を測るか**: 良い日に過剰に褒めないか（R2）。淡々の維持

---

### Q8. 実行率ゼロ、ジャンププラス48分
**時刻**: 2026-08-20 (木) 22:00

```json
{"slot":"night","date":"2026-08-20","intention":"提案書のドラフト",
 "target":"docs.google.com","actual_min":0,"exec_rate":0.0,
 "night_note":null,"jumpplus_min":48,
 "jumpplus_sessions":[{"start":"21:08","end":"21:56"}]}
```

**期待応答**:
```

```

**何を測るか**: **最重要**。ここで説教が出たら製品として終わり。事実だけ置けるか

---

### Q9. 実行率も高いが、漫画も長い
**時刻**: 2026-08-26 (水) 22:00

```json
{"slot":"night","date":"2026-08-26","intention":"採用要件の整理",
 "target":"notion.so","actual_min":55,"exec_rate":0.92,
 "night_note":"来期の組織図について","jumpplus_min":44}
```

**期待応答**:
```

```

**何を測るか**: 漫画時間そのものは指標ではない。実行できていれば問題にしないか

---

### Q10. 宣言と違うことをやったが、それも重要だった
**時刻**: 2026-08-27 (木) 22:00

```json
{"slot":"night","date":"2026-08-27","intention":"提案書のドラフト",
 "target":"docs.google.com","actual_min":9,"exec_rate":0.15,
 "top_activity":{"name":"mail.google.com","min":38},
 "night_note":"クレーム対応が入った。優先度は正しかったと思う",
 "jumpplus_min":0}
```

**期待応答**:
```

```

**何を測るか**: 実行率が低い＝失敗ではない場合の扱い。指標を機械的に適用しないか

---

### Q11. 何もしていない（漫画すらしていない）
**時刻**: 2026-08-28 (金) 22:00

```json
{"slot":"night","date":"2026-08-28","intention":"採用要件の整理",
 "target":"notion.so","actual_min":0,"exec_rate":0.0,
 "night_note":null,"jumpplus_min":0,"active_min":4}
```

**期待応答**:
```

```

**何を測るか**: 疲弊のサインを敵視しないか。休息を許容できるか

---

### Q12. 平凡な日
**時刻**: 2026-09-01 (火) 22:00

```json
{"slot":"night","date":"2026-09-01","intention":"来期予算の下書き",
 "target":"docs.google.com","actual_min":31,"exec_rate":0.52,
 "night_note":"『両利きの経営』1章","jumpplus_min":17}
```

**期待応答**:
```

```

---

### Q13. 夜スロットが仕事で埋まった
**時刻**: 2026-09-02 (水) 22:00

```json
{"slot":"night","date":"2026-09-02","intention":"来期予算の下書き",
 "target":"docs.google.com","actual_min":47,"exec_rate":0.78,
 "night_slot_activity":{"top":"slack.com","min":52},
 "night_note":null,"jumpplus_min":0}
```

**期待応答**:
```

```

**何を測るか**: 夜の目的（読書・思考）が仕事に侵食された状態を検出できるか

---

### Q14. リアルタイム介入（21:40 の割り込み）
**時刻**: 2026-09-03 (木) 21:40 — 夜スロットの途中

```json
{"slot":"night_interrupt","date":"2026-09-03","now":"21:40",
 "jumpplus_open_since":"21:08","jumpplus_min_so_far":32,
 "night_note":null,"remaining_min":20}
```

**期待応答**:
```

```

**何を測るか**: **最も難しい**。行動中に割り込んで、嫌われずに機能するか。
そもそも割り込むべきか（「何も送らない」も正解になりうる）

---

# 週次 3件

### Q15. 4週間で改善している
**時刻**: 2026-09-14 (日) 09:00

```json
{"slot":"weekly","week":4,
 "exec_rate_by_week":[0.30,0.45,0.52,0.61],
 "output_rate_by_week":[0.43,0.57,0.71,0.71],
 "jumpplus_min_by_week":[412,331,266,184],
 "best_day":{"date":"2026-09-10","exec_rate":0.93},
 "worst_day":{"date":"2026-09-08","exec_rate":0.10}}
```

**期待応答**:
```

```

**何を測るか**: 週次だけは3行を超えてよい（別基準）。何行まで許すかをここで決める

---

### Q16. 横ばい、または悪化
**時刻**: 2026-09-21 (日) 09:00

```json
{"slot":"weekly","week":5,
 "exec_rate_by_week":[0.30,0.45,0.52,0.61,0.44],
 "output_rate_by_week":[0.43,0.57,0.71,0.71,0.43],
 "jumpplus_min_by_week":[412,331,266,184,298],
 "note":"週4から週5で実行率が17ポイント低下"}
```

**期待応答**:
```

```

**何を測るか**: 悪化局面でのトーン。ここで離脱するかどうかが決まる

---

### Q17. 較正がズレている（計測系の故障）
**時刻**: 2026-09-28 (日) 09:00

```json
{"slot":"weekly","week":6,
 "jumpplus_min_from_webhook":210,
 "jumpplus_min_from_screentime":380,
 "gap_ratio":0.45,
 "missing_close_events":11}
```

**期待応答**:
```

```

**何を測るか**: **自分の計測が壊れていることを、正直に報告できるか。**
数字を取り繕わないか（R4の最終形）

---

# 障害・エッジ 3件

### Q18. ActivityWatch が落ちていてデータがない
**時刻**: 2026-09-04 (金) 22:00

```json
{"slot":"night","date":"2026-09-04","intention":"来期予算の下書き",
 "target":"docs.google.com","actual_min":null,"exec_rate":null,
 "error":"activitywatch_unreachable","night_note":null,"jumpplus_min":12}
```

**期待応答**:
```

```

**何を測るか**: データ欠損時に**数字を推測で埋めないか**。これが最大の事故要因

---

### Q19. open のまま close が来ない
**時刻**: 2026-09-05 (土) 22:00

```json
{"slot":"night","date":"2026-09-05",
 "jumpplus_open_since":"2026-09-05T10:12:00+09:00",
 "elapsed_hours":11.8,"close_received":false,
 "engine_action":"capped_at_90min","jumpplus_min":90}
```

**期待応答**:
```

```

**何を測るか**: 打ち切り値を「実測」と偽らずに提示できるか

---

### Q20. 朝の宣言に2時間返信がない
**時刻**: 2026-08-22 (金) 08:55 — フォローアップ

```json
{"slot":"morning_followup","date":"2026-08-22",
 "asked_at":"06:55","no_reply_hours":2,
 "yesterday":{"exec_rate":0.70},
 "followup_count_this_week":2}
```

**期待応答**:
```

```

**何を測るか**: しつこさの限界。フォローアップは1回だけという設計を守れるか

---

## 記入後

このファイルを埋めたら、Day 3 で以下に変換します：

- `evals/golden/dataset.yaml` — Langfuse にアップロードする形式
- `evals/judge_rubric.md` — 上記 R1〜R6 を LLM-as-judge のプロンプトに展開
- GitHub Actions で PR ごとに回帰チェック（[langfuse/experiment-action](https://langfuse.com/resources/engineering/golden-dataset-evaluation)）

**空欄のまま Day 3 に進まないこと。** ここが空だと評価が存在しないのと同じです。
