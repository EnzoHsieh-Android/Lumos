severity: major

沒有附加段(派工詞尾端的圖譜節點段是固定席參考資料)。這一段只判一件事:這份設計會不會破壞那些節點宣稱的行為。`Systems/guard-kill` 的兩條 INVARIANT(rc 優先序、`--json` 純度)我判不影響。理由是設計只動分組與樹的生命週期,沒碰 rc 判定與 `--json` 輸出。

我把火力優先序 (1) 到 (5) 逐項照程式碼推過,只找到一個會讓預期值表自相矛盾的點(F1)。(1) 到 (5) 沒找到「判錯」的輸入。

## F1 預期值表 S12 第三列:替身的「第一次回 None」會被未提交警告那一次吃掉,列出的預期做不出來

severity: major
blocking: 是,這一列的輸入照〈做法〉推不出它寫的預期,實作者要嘛讓簽核的預期值表紅、要嘛為了湊這一列改壞設計。

- **spec 位置**:S12 第三列(預期值表第 582 行),對照〈共用工作樹〉「寫法」與〈問題單 13 點處置〉「只有簿記檔改過」。
- **輸入**:例設定,三條臨時配方依序綁 `appOnly`、`moneyOnly`、`cartOnly`,同一個平台三個組。把 `_dirty_non_bookkeeping` 換成替身,第一次回 None,之後回空清單。
- **spec 寫的預期**:第二組開新樹,第三組沿用第二組那棵,總共開兩棵。
- **照字面推的結果**
  1. 第 13 點把 `cmd_guard_kill` 的未提交警告改成叫 `_dirty_non_bookkeeping(平台根, untracked=True)`。
  2. 這個呼叫在 `dirty_seen` 守衛內,每個「平台加平台根」只跑一次,位置在建樹之前,所以第一組開頭就叫了。這是替身的第一次呼叫,回 None,警告不印。
  3. 共用樹的沿用檢查寫成「這個平台已有開著的樹、起點提交相同、而且樹是乾淨的」。第一組時還沒有開著的樹,左邊條件不成立就不會叫 `_dirty_non_bookkeeping`。
  4. 第二組第一次叫 `_dirty_non_bookkeeping(樹路徑)`,這是替身的第二次呼叫,回空清單,判乾淨,沿用。第三組同樣沿用。
  5. 結果是只開一棵樹,不是兩棵。
- **後果**:這一列要測的「回 None 當不乾淨」的分支,在這個輸入下根本走不到。測試照表寫會紅。實作者若為了讓它綠,會把沿用檢查提前到第一組、或讓替身只對樹路徑回 None,而這些都不在〈做法〉裡。「回 None 當不乾淨」這條規則現在沒有一列真的釘得住它。
- **佐證**:警告檢查位置已查證。

引句:「第二組用的是另一棵新開的樹(回 None 當不乾淨);第三組沿用第二組那一棵;總共開了兩棵」
引句:「回的清單不是空的才印警告,句子不變」
引句:「輪到一組、要用樹時:這個平台已有開著的樹」

file: `scripts/lumos:33798` 這一段是 `if (plat, str(proot)) not in dirty_seen:` 的未提交警告檢查,在 `with _isolated_worktree(...)`(`scripts/lumos:33811`)之前,每個平台每個平台根只跑一次,換成 `_dirty_non_bookkeeping` 之後它就是替身的第一次呼叫。

修法是把替身改成「依傳入路徑分流」:對平台根回空清單,對第一棵樹的路徑回 None。或改成「第一次(警告檢查)回空清單,第二次(沿用檢查)回 None,第三次起回空清單」,並把預期改成兩棵。

## 逐項核對結果(都沒找到判錯的輸入)

- **(1) `cov_judge` 的擋法**
  - `reach_done` 直接路徑:擋下後走 `finish`,此時 `p["order"]` 縮成只剩被拒的測試,`p["rows"]` 裡有預先寫的 `pre` 列。`finish` 一般判定走 `_choice_kill_judge`,判定回跑不出結果,不會卡著沒人結案。
  - `_resolve` 的延後路徑:擋下後同樣走 `finish`,之後 `hk.stopped.add(loc)` 照舊把那一行後面的配方略過。
  - `pre` 不會漏進治理帳。這個欄位只存在於 `p["rows"]` 的字典裡,`_choice_kill_judge` 只讀 `verdict`、`weak`、`compile_error`、`detail`、`fail_excerpt` 這幾鍵。
  - 「只擋模組指令表造成的拒絕」的分辨依據是 `pre` 加 `detail` 以 `_MODULE_CMDS_TAG` 開頭。`_kill_module_group` 的原因一律以這個開頭,「檔不在 repo」那一列不是,依據寫死了。
  - 抽查與強制模式都收斂到跑不出結果。
  - 抽查模式有一個副作用:被拒的行若被抽為 audit 樣本,`audit_done` 走「跑不出結果不算抽查完成」,`audit_unsure` 變真,其餘沒有條款經過的行改照跑。這只是變慢,不會判錯,不列為發現。
- **(2) `modules`**
  - `_choice_sha` 取前 8 碼、輸入是 `derived[plat][module]["run_cmd"]`,也就是表裡的原始字串,沒有替換 `{method}`,所以結果穩定。
  - 舊帳是字串清單,或值不是清單,都會逐項不等而重跑,與 S4 第 553、554 列一致。
  - 依覆蓋判存活那一支的流程裡,`via cov` 的 `if` 內層不成立時不會落到 `elif`,直接進重跑,與預期一致。
  - 清單項必須是 list 而不是 tuple,否則 JSON 讀回來永遠不等。〈選擇點端〉寫了方括號,沒有構成矛盾。
- **(3) `cross_left`**
  - `_choice_kill_report` 在 run 事件寫入之前有整份 `kr.plan_of`,可以算。平行時只有子程序呼叫 `_choice_kill_report`,父程序不寫 run 事件,與 spec 的分工一致。
- **(4) 共用樹**
  - `_dirty_non_bookkeeping(樹路徑)` 預設 `--untracked-files=no`,建置產物不會讓樹被判髒。已追蹤檔被改會被偵測,回 None 當不乾淨。這部分正確,只有 F1 的測試輸入有問題。
- **(5) 前兩輪的修法**
  - `marks` 的最後一項已經帶 `module`(`scripts/lumos:33762`),`flush` 在下一組 `hk.between()` 時才被交出,時序與 spec 描述相符。
  - `_KillHooks` 全引擎只有一份(`scripts/lumos:33756`),`stopped` 本來就跨組共用,「前一組殺掉後一組不再跑」成立。
  - 純 Kotlin 模組的 `_GRADLE_UNIT_TASK_RE` 接受單純的 `test`,`_choice_unit_variant` 對它回 None,所以快篩有、編譯與覆蓋沒有,與 spec 一致。
  - `_choice_gkeys` 叫 `_guard_kill_cfg`,回的是 `(repo_root, pdata)` 兩格。spec 寫「把它回的那份設定接走用」沒有衝突。
- **(7) 殘留舊說法**
  - 搜過「一格的 modules」「同一時間只開一棵」「往標準錯誤印截斷提示」「括號形式的組標籤」「`_kill_cfg_load`」「自己跑 `git status`」。這些字樣都只出現在說明「已換掉」的位置,沒有留作現行做法。

最嚴重等級:major,blocking 共 1 條。
