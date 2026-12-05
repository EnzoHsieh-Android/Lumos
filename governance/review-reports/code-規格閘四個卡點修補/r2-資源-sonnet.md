severity: clean

沒有發現。資源鏡頭下我找不到能走到特定行的失敗輸入。

## 已驗主張(證據)

**C1:修補後 new 把所有 --code 都跑完,成本沒有明顯增加(關於 `_about_code_path_kind`)**
- input:3000 個 `--code src/missingN.py`(都不存在)加合法 `--responsibility`,放進臨時 repo 跑 `lumos new system`。
- expected:時間大致線性,不爆。
- case_source:我自己補的案例,不在 r2-behavior-cases.md。
- before/after:修前(2431062dd)1.19s user、總計 1.37s;修後(e7db3e69c)1.16s user、總計 1.33s。
- comparison/attribution:兩版時間幾乎一樣。找不到的路徑在 `is_file()` 為假就返回,不走 `_disk_spelling` 的目錄列舉。修後 stderr 為 3002 行、約 269KB,隨 `--code` 數線性增長,沒有上限但很少會到這個量,所以不標。
- 缺口:我沒在大目錄裡量「存在但要比對大小寫」的路徑。這條路修前就會對每支存在的檔跑一次,修補沒有改它。

**C2:`_sh_quote` 每次呼叫都 import 的成本可忽略**
- 依據:`import shlex` 命中 `sys.modules`,而且 `_sh_quote` 是修前就有的函式。
- 修後 new 的重下指令每支 `--code` 呼叫一次。上面的 3000 支只花了 0.1 到 0.2 秒。

**C3:`low-after-impl` 事件重跑會讓帳逐次增加,但這是設計,不是洞**
- input:`lumos spec-gate` 在實作後、沒有相符留痕時重跑多次。
- expected:每擋一次記一筆。
- case_source:t_sgfix_low_not_red_stub_value_hint 的 ⑤,測試明寫「再擋一次再記一筆(回頭條件數不同計劃份數,不靠去重)」。
- after:該測試修後通過。修前沒有這個事件,所以沒有修前基準。
- attribution:每筆事件大小有界,note 內容截到 300 字,nodes 只有一個。沒看到會被大輸入撐大的路徑。`_gate_event_or_warn` 寫不進帳時只印警告,不改判定,rc 仍是 1。
- 缺口:這不是新增缺陷,但整本帳長期增長取決於人重跑的次數,我沒去量。

**C4:新測試的時長與暫存沒有殘留**
- input:`python3.14 scripts/test_lumos.py -k sgfix`,TMPDIR 指向我的臨時目錄。
- after:38 項全過,總計約 28 秒。最慢是 t_sgfix_new_code_missing_teaches_order,14.5 秒,餘裕 12 倍。
- 跑完 TMPDIR 底下是空的,沒有遺留現場。
- 缺口:我沒有執行修前版本的 sgfix 測試,所以沒有對照的時長。

**C5:append 的提早 return 在錯誤路徑上沒有洩漏**
- 範圍:`_append_about_code_value` 回 None 後,`_cmd_append_locked` 直接 `return 2`。
- 判斷:整條路徑沒有開檔或起子程序,鎖由外層 `with _vault_write_lock` 管,離開時釋放。
- 缺口:這是讀碼判斷,我沒有實際製造例外去看鎖。

**C6:cmd_new 的 `_cmd_new_code_blocked` 錯誤路徑沒有把手或子程序**
- 判斷:全部是 print 加 `shlex.quote`。`code` 在 `bad` 非空時一定非 None。
- 缺口:同樣是讀碼判斷。

## 未驗範圍
- **lint-new rc0**:我沒有跑專案自己的 `lint-new`。直接用 ruff 掃整檔會出 1248 筆舊帳,不能代表 diff 新增的部分。
- **其他旗標被丟棄**:重下指令只保留 `--code` 與 `--responsibility`,其他旗標不會重印。我沒有找到 system 型 new 還有別的旗標需要保留。
- **併發**:依派工詞,不在範圍內。

## 三問
1. **原問題的修復效果有何行為證據?** 見 C1、C4。測試 ⑤b、⑤c、⑤d、⑤e 在修後通過,3000 支缺檔的案例顯示一次講完且重下指令能產出。修前的紅輸出在 r1-repro.txt,我依派工詞沒有讀。
2. **修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?** 目錄、圖譜資料夾、大小寫、絕對路徑、跑出 repo、事故節點等相鄰路徑,測試 ⑥ 到 ⑨ 修後通過。append 的錯誤路徑見 C5。
3. **新發現的同一案例在修前、修後各是什麼結果?** 我自己補的只有 C1:修前修後時間相同(1.37 秒對 1.33 秒),輸出都是逐支印出「找不到」。差別只在修後多印先規格那句和重下指令。

## 固定席判定
這次沒附固定席節點(手跑固定席只是參考)。我只對照了本席能驗的部分:
- **lumos-cli-write 與 lumos-cli-read**:改動只在 `_about_code_path` 家族、`cmd_new`、`cmd_append` 的錯誤訊息與回傳碼。search 預設與 rc 優先序沒碰。
- **guard-kill 的 rc 優先序與 `--json` stdout 恰一行**:新增輸出都走 stderr,spec-gate 的 rc 仍是 1。判斷不影響。
- **測試假綠形態**:翻紅釘必須配前置斷言。我沒逐支檢查這批新測試的前置斷言,留作未驗。
- **其餘席(bound-tests-gate、lifecycle、design-loop 處置閘、pitfalls-code-loop)**:本席未驗,依派工詞不補算。

最嚴重 severity:clean;blocking 共 0 條
