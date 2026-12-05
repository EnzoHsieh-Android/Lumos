severity: minor

整份看完,只交一條發現。

## 逐篇節點判定

- **guard-kill.md**:不影響,兩條 ★INVARIANT★ 都守住。
  - `t_guard_kill_rc_precedence`:真跑 4 passed。逾時列仍是 `timed_out_weak`,新增的 `timeout_s` 與 detail 只改字樣,不動 verdict 和 rc。
  - `t_guard_kill_json_purity`:真跑 6 passed。`--json` 的列只濾掉底線開頭的內部鍵,`timeout_s` 是整數,JSON 仍合法,一行輸出不變。
- **lumos-cli-read.md**:無交集。
- **bound-tests-gate.md**:無交集。
- **pitfalls-code-loop.md**:有交集的是 `CHOICE_FIRST_CAND` 與 `_choice_pick_iter`。只有一個呼叫端 `_choice_file_points` 傳 `first`,其他地方沒有繞過它重挑壞法。
- **測試假綠形態.md**:新測試都有前置斷言。
  - 前置斷言的例子:`S7 前置`、`S10 前置`、`S3` 對照組。
  - 我在副本上逐一改壞,全都翻紅:
    - 殺傷力帳本漏掉 `timeout_s`
    - `on_row` 漏掉 `timeout_s`
    - `result_out` 漏掉 `timeout_s`
    - `ceil` 改成 `int`
    - 存活印出的支數不扣掉基準不綠的
    - Gradle 判定恆回 False
    - Gradle 提示不印
    - 邊界候選不驗唯一
    - 自檢不看 ROR
    - choice-layer 的 `--part` 提示分支拿掉
  - 唯一沒翻紅的是 `_choice_pick_iter` 裡 `if row["category"]=="ROR"` 那道。
    - 原因:`_choice_first_cand` 已經先濾掉非 ROR 的鍵,正式路徑到不了這道,所以是重複防呆,不是缺測。
    - 跑了 `t_choice_pick`(45 passed)、`t_choice_tables_first`(8 passed)、`t_choice_points`(253 passed),都沒紅。
    - 我沒有把它當 finding。
- **loop-convergence-recording.md**:無交集。
- **design-loop.md**:無交集。
- **lumos-cli-lifecycle.md**:無交集。
- **只列名的節點**:無交集。
- **kotlin規則包.md**:讀完。
  - 新 WHY 行對得上程式:自檢放在讀完列之後,只驗表裡有而且是 ROR 的鍵,不是 ROR 的鍵不起作用。
  - `CHOICE_FIRST_CAND` 的四個映射跟型錄 C-1 到 C-4 一致:`>` 換 `>=`、`<` 換 `<=`、`>=` 換 `>`、`<=` 換 `<`。
  - 舊版規則包複本沒有 `first` 鍵時,`tables.get("first")` 回 None,行為退回原樣。
- **choice-layer 互斥**:我把九個選項鍵的一到三個組合全跑了一遍。
  - 讀表跟程式一致,沒有誤擋 `--template --diff/--branch/--redo`、`--part --list --template`、`--withdraw --reason --diff/--branch`。
  - 倉內所有手冊與提示列出的 choice-layer 用法都不會被新規則擋掉。

## 「這次新增的殘留」

沒有新增殘留。這份 diff 的 `docs/.governance-log.jsonl` 新增 8 行,全是 `spec-gate-record` 或 `design-loop converged`(兩筆,note 都是 `disposal gate PASS`)。沒有 `residual-ask` 列,也沒有判測不到的問答。這個範圍也沒動 `governance/residual-index.json`。所以不存在「換編號或改字重問」或「第二個代理是不是另一個代理」的對象。

## Findings

1. 一句舊字樣沒跟著改:`測試掛住` 這個跑不出結果原因已改成「壞版測試跑超過時限:上限 N 秒:…」,但有一篇筆記的 FACT 行還說舊的。

severity: minor

blocking: 否

file: `docs/lumos-toolchain-knowledge/Projects/選擇點變異加速第四段_計劃.md:43`。這行 FACT 還寫「逐支流程遇到單支逾時就判「跑不出結果:測試掛住」」。本 diff 把 `checks` 裡的標籤改成 `_CHOICE_TIMEOUT_WHY`,同一個提交也在 `改動選擇點都要有需求守住_計劃.md` 的 S9 列寫了「原「測試掛住」」,卻沒補這一行。接手的人照這行 grep `測試掛住` 會找不到。程式碼答得了這件事,這行也沒有 `RULE` 級的挑戰效力,所以只是措辭過期。`選擇點變異加速_計劃.md:233` 有同樣的舊字樣。

引句:「字樣 2026-12-05 由 [[Projects/選擇點變異回報修補_計劃]] 改(原「測試掛住」)」

總結:整份最高等級 minor,blocking 共 0 條。

我的臨時目錄已用編排者給的字面指令 `rm -rf /tmp/lumos-seat-work/code-選擇點變異回報修補/圖譜-sonnet` 刪掉。
