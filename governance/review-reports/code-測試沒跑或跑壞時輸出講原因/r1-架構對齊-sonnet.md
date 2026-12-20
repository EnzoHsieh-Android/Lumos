severity: minor

整體結構對齊既有做法,沒有引入第二種做法,也沒有跨層直呼。有兩條命名與錯誤處理上的小不一致。

**1. 分層與依賴方向:對齊**
- 新函式 `_kill_fail_why`、`_kill_no_tests_line`、`_kill_why_lines` 放在 `_kill_gradle_tests_hint` 旁邊(file: `scripts/lumos:33344`),寫法相同:剝 `_SS_ANSI_RE`、逐行看、不跑跨行正則。
- 呼叫方向是單向往下:`_run_no_result_why`、`_kill_base_red_hint`、`_choice_base_red_seg` 呼叫 `_kill_fail_why`,`_kill_fail_why` 再呼叫既有的 `_kill_mask_paths`、`_kill_fail_excerpt`、`_kill_esc`。沒有反向依賴。
- `_bound_modules_line` 由 `cmd_bound_tests` 與 `_cl_say_bound` 共用,印字函式不碰判定邏輯,跟原本合約測試閘「判定在 `_bound_tests_check`、印字在兩個呼叫端」的分法一致。
- `_bound_log_fit` 是把原本寫在 `_bound_tests_log` 裡的截長度邏輯抽出來,仍呼叫既有的 `_gate_event_fit_drop`(file: `scripts/lumos:2321`)。沒有另寫一套截法。
- `_gradle_ran_nothing` 掛在 `_run_no_result` 的 `_INIT_GRADLE_PROFILES` 分支(file: `scripts/lumos:45041`),跟既有 Python、C# 分支同一個形狀。

**2. 命名與錯誤處理:大致對齊,兩條 minor**
- 命名對齊:`_kill_*` 屬於殺傷力那一族,`_bound_*` 屬於合約測試閘,`_cl_say_*` 屬於 code-loop 印字,`_choice_*` 屬於選擇點。常數也沿用 `_KILL_EXCERPT_MAX` 那種全大寫加前綴的寫法。
- 治理帳新欄位 `base_red_why` 照 `_GOV_FIELD_TYPES` 登記型別,跟 `killing_module` 同一個辦法。
- 掛鉤的 `_cl_ok_forward_re` 加詞跟既有寫法一致。
- 外來文字都經 `_kill_esc` 或 `_out_clean`,跟 `_run_no_result_why` 一致。

severity: minor
blocking: 否
引句:「shown = " ⏎ ".join(_kill_esc(ln)[:200] for ln in lines) or "(沒有輸出)"」
file: `scripts/lumos:91803`
說明:`_run_no_result_why` 自己用 `_ANSI_RE`(只剝 `m` 結尾的顏色碼)去色,同一函式新加的那兩行卻走 `_kill_fail_why`,後者用 `_SS_ANSI_RE`。同一個說明字串裡的兩段文字剝色碼的範圍不同。游標移動碼只會漏在原本的最後 3 行裡。結構是對的,只是去色碼規則在同一函式內不一致。

severity: minor
blocking: 否
引句:「print(f"  提醒:受波及合約測試另有 {len(bt['not_run'])} 支沒跑——{bt.get('not_run_reason', '')}", file=fh)」
file: `scripts/lumos:107137`
說明:`cmd_bound_tests` 裡同一句已經存在,diff 在 `_cl_say_bound_extra` 又寫了一份。兩處字串現在一致,但是複製而不是共用。`_bound_modules_line` 是共用的,這句不是,同一件事用了兩種做法。

**3. 第二種做法:沒有 major**
- 沒有新的 HTTP client、DI 或狀態管理。摘錄、消毒、截長度、帳本記帳都重用既有函式。
- 新增的 `_kill_fail_why_line`(接兩段成一行)、`_gradle_has_result_line`、`_choice_base_red_why` 是新功能本身需要,鄰居裡沒有同功能的。
- ⚠ `_choice_base_red_why` 的「依組分段、放不下就接『另有 N 組』」是新的截斷法。鄰居的做法是 `[:N]` 硬截,或 `_gate_event_fit_drop` 丟清單尾端。這裡的需求是逐組各留一段原因,硬截會讓整組消失,所以它可能合理。專案裡沒有現成的「分段截」可對照,不硬判,交編排者。

不對齊共 2 條,其中 major 0 條。

鎖檔 `/Users/enzo/.cache/lumos/dispatch-lens/856a81597757a3aed1d459858cb67df5b0dde4b379eb5f56f8cc9490c20364d4.json.warming` 檢查時不存在,不用處理。我沒有建臨時目錄,所以沒有執行 `rm -rf`。
