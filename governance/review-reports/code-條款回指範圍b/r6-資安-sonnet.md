severity: clean

資安-sonnet r6(範圍 a6074273a..26909fb29,r6-snapshot.patch 全份)。三個重點都沒找到能走通的攻擊路徑,沒有 finding。

## 1. 超長條款號:有沒有讓別的檢查被跳過

我讀過程式,沒有實際重現,實驗目錄沒建,只靠 `t_spec_gate_scope_huge_clause_no` 的斷言。

- **規格閘**:`_spec_gate_scope_part` 接住例外後只印「判不了」並回 `None`,沒有回放行碼。後面 `_spec_gate_clause_part` 照樣跑。`t_spec_gate_scope_huge_clause_no` 斷言這時 rc 1、印「測試索引建不起來(ValueError」。這是基準版就有的行為。
- **規格閘早退**:`_spec_gate_front` 裡範圍那道只會回 `None` 或 1,沒有回 0 的路。範圍那道擋了就早退,是擋不是放行。
- **推送前**:`_spec_gate_push_scope` 遇到 `err` 就加進 `bad`,擋下,fail-closed。它的結果併進 `src_bad`,後面的候選計劃掃描和選擇點照跑。
- **後面的崩潰**:`_expected_push_one` 對超長條款號仍會崩。`scripts/hooks/pre-push` 只在 `sg_rc` 為 1 時另寫一筆 `pp_record_block`,traceback 的 rc 也是 1,所以崩潰只讓留底少一筆,不會放行。r6-intake.md 已把這段列為「不擴」。
- **`_clause_id_key`**:不轉 `int`,先比位數再比字串。全形數字用 `unicodedata.decimal` 換成半形,跟 `int()` 的認法一致。

## 2. 首行與標記印出是否都過跳脫

- **範圍項首行**:`_scope_item_new` 的 `first` 只用在 `_scope_cover_hints` 的 `_scope_show(...['first'], 40)`。`noclause_bad` 同樣走 `_scope_show`。`_scope_show` 就是 `_kill_esc(hidden=True, wide=True)`。
- **疑似變體與錯位提醒**:`fmt` 一律包 `_scope_show`。超過上限的列在 `_scope_cap` 被丟掉,不會把原始 tuple 印出來。
- **spec-trace**:人讀版的 `scope_error` 和免條款理由都走 `_scope_show`。JSON 版用 `json.dumps`。
- **選擇點提示**:計劃名過 `_kill_esc`;條款號格式限定 `S` 加數字;帳上的 `reach_clauses` 只在 `live` 計劃清單裡才採用,不能拿來改路徑。
- **治理帳**:`_scope_block_event` 寫進去的是 `_scope_show` 跳脫後的文字,指紋用 sha256。
- **推送前的建議指令**:用 `_sh_quote` 包起來。
- **`[scope:…]` 與 `[noclause:…]` 的值**:正則排除 `[`、`]` 和換行,不能夾帶別的標記欄位。剝掉它們只會讓值不進指紋,不會藏起條款文字。

## 3. skills 新段落有沒有指示子代理做危險動作

- **templates.md**:新增「照編排者給的整行字面指令 `rm -rf /tmp/lumos-seat-work/{loop}/{席名}` 跑,不准刪它的上層」。目標是字面路徑,而且是收窄刪除範圍。`{loop}`、`{席名}` 由編排者填;填壞時最壞是刪到別席目錄,屬編排者誤填,不是外部輸入。
- **lumos-code-loop/SKILL.md**:新增段落寫的是實作者對自己的程式做機械變異,沒有叫人碰 repo 外、全域設定或帳本。
- **lumos-design-loop/SKILL.md、lumos-project-notes/SKILL.md、commands/03**:只是格式說明。
- **`.lumos/lint-waivers.json`**:新增四筆放行,每筆都有理由,沒有放寬資安規則。

## 備註

我考慮過但沒報:環境變數 `LUMOS_SCOPE_COVER_SINCE` 設成未來日期,會讓新計劃的範圍覆蓋擋變成不擋。程式在生效值跟預設不同時會往 stderr 印一次「被環境變數覆寫」,所以不是靜默放行。這個覆寫跟既有 `_plan_sources_since` 同款,又需要人刻意設定,我判為不報。

我的臨時目錄一開始就沒建過,已照派工詞跑了那一行 `rm -rf`。

最嚴重 severity:clean;blocking 共 0 條
