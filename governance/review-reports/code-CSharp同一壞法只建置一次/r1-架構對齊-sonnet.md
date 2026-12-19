severity: minor

## 五問

1. 開關放法：大致成立，只是略新。專案裡的 `LUMOS_SKIP_*` 開關都是在指令入口函式或 `_choice_kill_body` 裡讀（`os.environ.get("LUMOS_SKIP_CHOICE_MERGE")` 在 `scripts/lumos:102249`，`LUMOS_SKIP_CHOICE_INFECT` 在 `:102251`）。`LUMOS_KILL_TIMEOUT_FLOOR` 是 `cmd_guard_kill` 本體在 `:35003` 直接讀的，不是在類別建構子。這個開關在 `_ChoiceCsRun.__init__`（`:34757`）讀，是第一個在類別建構子讀環境變數的 `LUMOS_SKIP_*`。不過 `_ChoiceCsRun` 只在 `cmd_guard_kill` 裡建（`:35111`），所以讀的時機與讀的地方跟 floor 實質相同。作者的理由有兩點：直接呼叫執行核心時開關要生效，加旗標要動位置參數鏈。這兩點都成立，所以不算第二種做法，只列一條 minor。
2. 七格回傳與物件屬性：是既有的一種。`_ChoiceCsRun` 本來就把現場放在屬性裡（`warm`、`info`），`_KillMerge` 也是一堆屬性（`unclean`、`kinds`、`whys` 等）。`run` 回五格、`baseline` 回四格，`run_mut` 照這個習慣往後多接格子，沒有造出新形狀。`mut_timeout` 是「上一次的值放物件屬性」的同一種寫法。
3. 認 `dotnet test` 的樣式：用 `_DOTNET_CMD_RE.pattern` 接字串，專案裡有先例（`:5030` 的 `_RREF_AFTER_DATE_RE`、`:24545` 的 `_REVIEW_BASIS_ID_RE`、`:15465` 的清單）。我搜過 `scripts/lumos`，沒有已經存在的「找 dotnet test」函式，所以沒有重寫。後界另寫只收空白、tab、結尾，沒用 `_CHOICE_CS_OPT_R`，作者寫明理由是「判錯的方向是少省」，這個取捨成立。`--no-build` 字面抽成 `_CHOICE_CS_NO_BUILD`，開跑前檢查與插入共用同一個常數，方向正確。
4. `m_halt = False`：寫在 `if cr is None` 之前，兩條路徑都先有初值；C# 路徑再由 `run_mut` 回傳覆寫。這個迴圈既有的 `m_cut`、`m_res` 是在 `cr is None` 那一支給初值、C# 那一支由呼叫回傳，所以位置略有不同，但語意一致。派工詞說「非 C# 路徑多了一行」，實際位置在分支之前，沒有影響。`m_timeout = cr.mut_timeout` 是照 `warm`、`info` 的讀屬性寫法，一致。
5. 測試輔助：同一種寫法。`_csrb_repo`、`_csrb_recipes`、`_csrb_gk` 都是薄包裝，分別呼叫既有的 `_csr_repo`、`_csr_recipes`、`_csr_gk`（`test_lumos.py:185886`、`:185897`、`:185948`），沒重造。`_csrb_seq` 用既有 `_CsrBox.dotnet()` 和 `.log()`（`:185907` 一帶），沒有另寫讀紀錄的工具。假 dotnet 沒有另寫第二支：`_CSR_RUNNER`、`_CSR_DOTNET` 只加了 `CSR_NB` 與 `CSR_BUILD_STATE`，並預設關閉，既有測試的行為不變。測試檔裡 `_csr_ck` 照舊被沿用，沒有 `_csrb_ck`。

## a1 開關在類別建構子讀環境變數，跟同族開關放的層級不同
severity: minor
blocking: 否 理由成立、功能上等價，只是專案裡第一個在類別建構子讀 `LUMOS_SKIP_*` 的例子，屬位置上的小差異。
引句:「self.built, self.reuse, self.mut_timeout = None, os.environ.get("LUMOS_SKIP_CHOICE_CS_REUSE") != "1", None」
- 既有做法：`LUMOS_SKIP_CHOICE_MERGE` 與 `LUMOS_SKIP_CHOICE_INFECT` 在入口函式讀（`/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:102249`、`:102251`）；`LUMOS_KILL_TIMEOUT_FLOOR` 在 `cmd_guard_kill` 本體讀（`:35003`）。這份 diff 改在 `__init__` 讀，離這幾處比較遠。
- 建議：把讀值挪到 `cmd_guard_kill` 建 `_ChoiceCsRun` 的那一行（`:35111`），改成建構子參數。這樣開關仍在執行核心層，讀值位置也跟 floor 一致，同時不用動位置參數鏈。這只是整齊度的建議，不改也不影響正確性。

圖譜鏡頭：派工詞尾端沒附固定席節點（鏡頭計算超時），無節點可逐條判，這部分略過。
