severity: minor

整體:新增的掃描在大輸入下大致是線性的,實測沒有會讓推送或規格閘卡住的退化。有兩處平方成長,各列一條,都只在不實際的輸入下才慢,所以評 minor。

量測環境:舊版 `a6074273a` 與新版 `d3f2971d6` 各一份臨時 clone,函式直接載入後量,規格閘用 CLI。實量過的項目:
- 1 萬行 500 條款的計劃。
- 10 萬行計劃,約 4.9MB。
- 5000 條款計劃。
- 超長行,最長 160 萬字元。
- 倉庫現有 390 份計劃(`Projects/*_計劃.md`,共 4.5MB)。
- 版控治理帳,23MB、12.6 萬行。

## 量到沒問題的部分
- **長行與大量 `[`**:`_SCOPE_TAG_RE` 與 `_scope_mark_variants` 在 160 萬字元的一行上都是線性,`[scope:` 重複、沒收尾、全形都一樣。
  - 160 萬字元時 `_scope_marks_read` 約 10ms,`_scope_mark_variants` 約 100 至 150ms。
  - 這支持 S16「正則線性」的宣稱。
- **`clause_bindings` 多算 scope 欄**:新舊差距在雜訊內。
  - 1 萬行 500 條款:舊 60.8ms、新 61.3ms。
  - 10 萬行:舊 473.8ms、新 469.1ms。
- **範圍覆蓋判定本身**:
  - 1 萬行 500 條款時,`_scope_cover` 約 83ms,`_clause_rows_noindex` 約 87ms。
  - 10 萬行時 `_scope_cover` 約 818ms,對照 `_clause_rows_noindex` 約 700ms。
  - 倉庫 390 份真計劃全跑一遍,`_scope_cover` 共 312ms,平均 0.8ms、最慢 5ms,`_clause_rows_noindex` 全部 564ms。
  - 規格閘每份計劃多解析一次條款約 +87ms(1 萬行時),約佔整次規格閘 2.3 秒的 4%,其餘是啟動成本。
- **重複讀同一份計劃**:`_ChoiceLayerCtx.view` 與新加的 `scope_items` 都以計劃為鍵快取,每份計劃只算一次。
  - 家對照表 `_impact_home_map` 對記憶體圖譜(`tenv`)有 memo,不會對每個存活行重算。
  - 路二的迴圈對每個存活行掃一次進行中計劃的範圍項。進行中計劃是被改動碰到的那幾份(`_choice_guard` 的 `live`),不是全部 183 份 `doing`,量級小。
- **事件去重**:`_gov_vc_fp_seen` 只在擋下新計劃時走一次。
  - 掃整份 23MB 治理帳約 92ms。
  - 抽出共用函式沒有改變成本。
- **doctor / 健檢**:這份 diff 沒有把範圍覆蓋接進 doctor 逐篇迴圈,沒有逐篇重複成本。
- **推送前**:`_spec_gate_push_scope` 只在計劃有問題時才呼叫 `_plan_sources_is_new`(有 git 呼叫)。
  - 390 份真計劃裡 79 份有範圍問題。
  - 一次推送碰到很多這類舊計劃時才會多出每份一次 git。這個量級我沒有實量。

## R1 `_scope_marks_strip` 在「很多標記且標記後緊接字母數字」的單行上是平方時間
severity: minor
blocking: 否

file: `scripts/lumos`(`_scope_marks_strip` 迴圈內每個標記都做 `head = "".join(out)`)。`out` 只在標記後面是空白、標點或行尾時才折回單一元素。標記後緊接字母或數字時,`out` 持續變長,每圈重新 join,整體 O(n²)。

具體場景:單行裡有大量 `a [scope:1]b`(標記後緊接字母)。這種行會被 `_choice_plan_sections`(正文每一行)、`_clause_body_of`、`_clause_block_sha` 呼叫。

實量(單次呼叫 `_scope_marks_strip`,行長約 N 字元):

| N | 標記數 | 耗時 |
|---|---|---|
| 8 萬 | 6666 | 135ms |
| 16 萬 | 13333 | 525ms |
| 32 萬 | 26666 | 2066ms |

每次行長加倍,耗時約 4 倍。

`_choice_plan_sections` 對單行 4 萬個標記的計劃(約 48 萬字元)實量:

| 標記數 | 耗時 |
|---|---|
| 1 萬 | 297ms |
| 2 萬 | 1155ms |
| 4 萬 | 4568ms |

對照下,舊版沒有這道 strip,同一個輸入線性。一般長度的行不受影響,200 個標記的行約 0.27ms。

重現指令:載入 `scripts/lumos` 後執行 `m._scope_marks_strip("- [S1] " + "a [scope:1]b" * 3000)`,把重複次數加倍就能看到四倍成長。

引句:「        head = "".join(out)」

修法方向:改成累積字串長度與最後一個非空白字元的位置,只在需要折回時才 join。

## R2 `_scope_items` 對多個 `## 範圍` / `## 做法` 節是「節數 × 行數」
severity: minor
blocking: 否

file: `scripts/lumos`(`_scope_items`)。迴圈對每個節都掃一次 `rows`(`[(no, ln) for no, ln in rows if a < no <= b]`),成本是節數乘上所有符合節的行數。`_h2_section_lines` 自己只要 1 到 11ms,慢的是這個分節過濾。

具體場景:同一份計劃出現成千上萬個 `## 做法` 節。實量(每節 3 行,呼叫 `_scope_items(text)`):

| 節數 | 耗時 |
|---|---|
| 1000 | 51ms |
| 2000 | 196ms |
| 4000 | 767ms |
| 8000 | 3051ms |

呼叫端包括規格閘的範圍覆蓋、`spec-trace`,以及選擇點路二的 `ctx.scope_items`。實際計劃一般 1 到 3 個這種節,沒有實際影響。

重現指令:用 `["## 做法", "說明文字一行", "- 子項"] * 8000` 接上 `## 驗收條款` 與一條條款組成計劃文字,呼叫 `_scope_items(text)`。

引句:「        sec = [(no, ln) for no, ln in rows if a < no <= b]」

修法方向:`rows` 本來依行號遞增,用 bisect 或一次走訪把每行分到所屬節即可。

最嚴重 severity:minor;blocking 共 0 條

臨時目錄 `/private/tmp/lumos-seat-work/code-條款回指範圍/資源-sonnet` 已刪。
