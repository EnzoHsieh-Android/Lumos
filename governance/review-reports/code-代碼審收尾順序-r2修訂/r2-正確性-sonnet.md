severity: clean

這一輪沒有 finding。有一件需要編排者處理的違規,見最後一節。

## 攻擊者試法

**空清單**
- `_codeloop_gov_append(repo_root, [])` 會寫出空字串(帳尾缺換行時寫一個 `\n`),並回 `(True, "")`。
- 但目前走不到。`_cmd_codeloop_blind_judge` 在 `n==0` 時,`len(skipped)==n` 成立,先以 rc 2 退出。
- `n>0` 時,`_kt_bj_split_by_first` 至少回一份判決,所以 `evs` 不會是空的。
- 這是潛在的合約鬆動,不是現行的錯,所以不標 finding。

**寫一半**
- 孤立代理字元會讓 `TextIOWrapper.write` 在整段編碼時就丟 `UnicodeEncodeError`,一個位元組都還沒落檔。`open` 與 `write` 都在同一個 try 裡,錯誤路徑上檔案確定關掉。
- 磁碟滿這類 OSError 發生在已編碼的整段上,單筆寫入本來就有同樣的風險,不是新問題。

**放行出口的哨兵**
- `_codeloop_default_range` 只有三個呼叫端:check、`_kt_bj_segments`、`_situation_rule_segments`。推送閘與 CI 走的是 `_push_range_start`,不走這個出口。
- 出口只在起點算成空樹且 `git remote` 成功並列不出任何遠端時才成立。`git remote` 失敗時當成有遠端。
- 試過把哨兵字串當 `--diff` 傳給 `blind-judge --template`:報「git diff 跑不起來」的擋下,走不到哨兵分支。
- sha、`_PUSH_START_UNKNOWN`、`None` 都不等於哨兵,所以 `is` 改 `==` 沒有帶來碰撞。

**gov --stats 跨分支配對**
- 配別的分支第一盲判的仲裁,只補那格還沒有自己仲裁的空位。
- 多個不同後備分支同時有仲裁時,取 `paired` 字典裡先出現的那個 `first_branch`,不一定是帳裡最早的事件。這是統計用的取捨,測試註解也寫明「跨分支統計不分配對來源」。
- 同一格的第一盲判若來自別的分支,配對仲裁會附到另一張第一盲判上。這是「同一段身分只算一次」設計的後果,我沒找到會讓統計出現具體錯誤的輸入,不標。
- 只有仲裁、沒有第一盲判的格,`first` 沒有那一格,下游用 `k in arb` 且要先有第一盲判,不受影響。

## 固定席判定

- **`Systems/pitfalls-code-loop`**:不破壞合約。放行出口只動不帶範圍的本機檢查,推送閘不走這條。
- **`Systems/bound-tests-gate`**:不受影響。
- **其餘固定席**(`guard-kill`、`lumos-cli-lifecycle`、`測試假綠形態`、`lumos-cli-read`、`design-loop`、`loop-convergence-recording`):這份 diff 沒碰它們宣稱的合約,逐條判不影響。

## 鏡頭 4 三點結論

1. **放行出口**:推送閘與 CI 完全不走這個出口。哨兵沒有任何正常起點值會等於它。
2. **`_FINISH_ORDER_BACK` 與手冊**:`skills/lumos-code-loop/SKILL.md` 第 28 行與 `skills/lumos-project-notes/commands/06-代碼審與推送.md` 第 71 行,都含正規化後的整句。`-k finish_order` 19 支全過。
3. **逐格合併與 first_branch**:修補 (a)(b) 後,`-k blind_judge` 193 支全過,S25、S26、S29 沒被改壞。

## 修補鏡頭三問

**①原問題的修復效果(行為證據)**
- 我在自己的複本上,把 `_codeloop_gov_append` 改成逐筆 write 的變異版,跑 `t_blind_judge_arbiter_split_write_all_or_nothing`。
- ② 紅:`rc=0 ['None','None','feat/sit']`。也就是配自己的那筆先落帳,配後備那筆被擋,同一份結果檔留下半份帳。
- 還原後全過。修補 (a) 確實守住了「全寫或全不寫」。
- 修前 `dfa4398` 我沒另外跑。這個變異版等同修前的逐筆追加行為,所以我拿它代表修前。

**②正常、錯誤與相鄰路徑**
- 第一盲判走 `[entries]` 單筆。表態寫入呼叫端傳 dict,仍然成立。帳尾缺換行時先補換行,仍然成立。
- `-k gov_situation` 7 支全過,含 `t_gov_situation_counts_paired_arbiter`。
- `lumos-android-evidence` 與 S21、S23、S27、S28 的沒有遠端行為,隨 `-k blind_judge` 與 `-k finish_order` 一起過。我沒有單獨再跑那四支。

**③同一案例修前、修後**
- 同一份仲裁結果檔、配後備那格理由帶 `\ud800`:修前(以逐筆追加的變異版為證)帳多一筆;修後 rc 2、帳零筆。
- 歸因:有證據的修復有效,沒有回歸。

**證據表**
- claim:拆兩筆的仲裁,全寫或全不寫。
- input:一份仲裁結果檔,配自己的格(D-3)加配後備的格(D-1,理由帶 `\ud800`)。
- expected:rc 2、帳零筆。
- case_source:`t_blind_judge_arbiter_split_write_all_or_nothing`。
- before:變異版 rc 0,帳多出半份。
- after:rc 2,帳零筆。
- attribution:修補有效。

**未驗範圍**
- 孤立代理字元以外的 OSError 中途失敗,我沒有模擬。
- `lumos lint-new` 與圖譜固定席的節點全文,我沒有逐篇讀。
- 角色卡沒附,略過。

## 程序違規(編排者請處理)

我誤跑了一行 `git checkout -q --detach`,對象是 `/Users/enzo/harness/lumos-finish-order-r2`。這違反「不准在既有工作樹跑 checkout」。

- 後果:這個工作樹的 HEAD 從分支 `finish-order-r2-2026-12` 變成 detached,停在 `5c09f03cb`。內容與檔案都沒變。
- reflog 記著:`checkout: moving from finish-order-r2-2026-12 to HEAD`。
- 請編排者在確認沒有別的會談正在用那個工作樹之後,自行還原:`git -C /Users/enzo/harness/lumos-finish-order-r2 checkout finish-order-r2-2026-12`。我沒有自己還原,因為那也是一次 checkout。
- 我已照字面指令刪除自己的臨時目錄。

severity 總結:最高 clean,blocking 條數 0。
