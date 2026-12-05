severity: clean

我把收斂 spec(〈做法〉1–4、S1–S10、〈預期值表〉、〈落點〉、〈不做〉)逐條對照 `r1-snapshot-code.patch`,沒有縮水、未實作或多做的條目。我沒跑任何測試或改壞實驗,判定都來自讀 diff,另用 `git show` 抽查了 `scripts/lumos` 的呼叫端。

**〈做法〉與驗收條款**

- **[S1][S2] choice-layer 模式互斥:已實作。**
  - `_CHOICE_LAYER_MODES`、`_CHOICE_LAYER_READS`、`_choice_layer_mode_conflict` 的讀取表與 spec〈做法〉1 的四個模式逐項一致。
  - 結果檔加 `--part` 時訊息含「--part 是印材料用」。
  - 結果檔加 `--template` 時兩條路都給(拿掉 `--template`、拿掉結果檔)。
  - 取份帶 `--diff`、`--branch`、`--redo` 時在標準錯誤印「取份照清單 <編號>,這次的 --diff/--branch/--redo 不看」。
  - 「給了」照 `is not None` 判,`--part 0`、空字串都算。
- **[S3] 逾時列多 `timeout_s`:已實作。**
  - `cmd_guard_kill` 用 `math.ceil(m_timeout)` 進位,detail 以「逾時:壞版測試跑超過時限 N 秒」開頭。
  - `_kill_timeout_field` 同時進了 `_KillHooks.flush` 的 on_row、`result_out["rows"]`、`_kill_log_rows` 三處,docstring 的欄位清單也補了。
  - 沒有 `gradle` 欄。
- **[S4] choice-kill 逾時訊息:已實作。**
  - `_CHOICE_TIMEOUT_WHY` 放在 `_CHOICE_BASE_RED` 旁,判定與統計共用。
  - `_choice_kill_judge` 多回第六個元素(逾時那一列),摘錄只用 `fail_excerpt`,不退回 detail。
  - `_choice_kill_reason` 輸出「原因:上限 N 秒:輸出摘錄:…」,空摘錄寫「(沒有輸出)」,列沒帶 `timeout_s` 時不寫秒數。
  - 非逾時的原因字串與改前相同。
  - 唯一呼叫端 `finish` 已改成六元素解包。
- **[S5] Gradle 提示:已實作。**
  - `finish` 取逾時列的 `platform`,查 `guard["pdata"]["platforms"]` 的 `run_cmd`,經 `_gradle_task_list` 判斷。
  - 提示行的字面與 spec 一致,含 IdlingPolicies 與 LUMOS_KILL_TIMEOUT_FLOOR。
- **[S6] 存活分兩句:已實作。**
  - 真跑過的存活印 `len(p['order']) - len(aborted)` 支。
  - 依覆蓋判的 `cov_judge` 那句沒動。
  - 帳上 verdict 沒動。
- **[S7][S8] 邊界互換優先:已實作。**
  - `CHOICE_FIRST_CAND` 四列與 spec〈用詞〉逐字相同。
  - `choice_tables` 交出的表多了 `first` 鍵。
  - `_choice_pick_iter` 與 `_choice_pick` 都多了 `first=None`,`_choice_file_points` 的 `functools.partial` 帶了 `first=tables.get("first")`。
  - 邊界候選要 `_choice_identity` 不是 None 才排第一,其餘候選保留打亂順序。
  - `first` 為 None 或空字典時,走的是改前的路徑。
  - 類別三級先後沒動。
- **[S9] 自檢:已實作。** `_choice_first_cand` 放在讀完列之後。只有表裡有、類別是 ROR 的鍵才驗值,值不在候選裡就整張表判壞。表裡沒有的鍵和不是 ROR 的鍵不回報也不起作用。
- **[S10] 已處置行不重跑:沒有改 `_choice_disposition`、`_choice_cov_sha`,合 spec。** 驗證只靠測試 `t_choice_pick_boundary_first_keeps_disposed`。

**〈預期值表〉各列與測試輸入**

這幾列我都對到測試裡真的有那個輸入與預期,沒有縮水:

- S1 一列、S2 三列。
- S3、S4 兩列、S5 兩列(非 Gradle 那列由端到端測試加函式層測試覆蓋)。
- S6、S7 三列(C-1 十個行指紋、C-2 到 C-4、跨行重複那案)。
- S8、S9 三列。
- S10 四行。

**〈落點〉與〈不做〉**

- 四篇 Issue 都改 done,第 4 篇記了人裁的另一個做法與成本。
- 第 2 篇 Issue 的字樣改成「上限 N 秒」,並附理由。
- `改動選擇點都要有需求守住_計劃` 的 S9 列已同步改字樣。
- `Systems/規格閘`、`Systems/guard-kill`、`Systems/kotlin規則包` 都補了 WHY,型錄也補了一句。
- 〈不做〉各條都沒被違反:逾時仍是 `timed_out_weak`,上限算法、「一行一個壞法」、三級類別先後都沒動。

**觀察,不算 finding**

- S5 預期值表的 `cd app && ./gradlew test` 案,只由 `_choice_timeout_gradle` 的函式層測試驗證。端到端的印出行只測了 `./gradlew test`。我講不出具體的改壞場景,所以不報。
- 既有釘值測試是用 `first=None` 保留原釘值,另加 `_crb_pin_first_check`,不是直接改寫釘值。這和 spec〈實作測試〉「找出來一起改」的精神一致,不算縮水。

縮水+未實作共 0 條

總結:整份最高等級 clean,blocking 共 0 條

臨時目錄已用派工詞給的字面指令 `rm -rf /tmp/lumos-seat-work/code-選擇點變異回報修補/spec-conformance-sonnet` 刪除。
