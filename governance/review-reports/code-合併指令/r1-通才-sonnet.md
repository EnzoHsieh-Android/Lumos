severity: major

通才席審查報告。範圍是 `45f84dd65..d79a1f4a1`,找到 2 條會擋的、5 條其他。最嚴重的一條是:流程檔只要多一個空行,後面的關卡就整批不跑,指令照樣說可以合。

## 發現

### G1 `run: |` 區塊開頭有空行時,後面的關卡與沒登記的新工作整批消失,照樣放行
severity: major
blocking: 是
引句:「body = body or _indent(ln)」
file: `scripts/merge_pr.py:85`
依據: repro: 暫存區寫小流程檔,`import merge_pr` 後呼叫 `red_step`
```
gates: 新關卡(run: | 後空一行,內容 exit 1)、原本的關卡(exit 1);另有一個沒登記的工作
  過 新關卡(0 秒)
red_step = None

真的 ci.yml 只在「自主迴圈測試」的 run: | 後加一行空行:
原檔               -> steps: 12
run 區塊開頭空一行 -> steps: 4(自主迴圈測試 run='\n',後 8 步不見)
同上再加沒登記工作 -> steps: 4(沒有丟 Stop)
```
敘述:
- 區塊第一行是空行時,`_indent("")` 是 0,於是輸出一行縮排為 0 的 `\0`。
- `_ci_split_jobs` 裡 `"\0".strip()` 不是空字串,縮排又是 0,所以判定 `jobs:` 區塊結束。
- 結果有三個:該步的內容變成空指令而判過;後面的 gates 步驟全部沒讀到;後面的新工作不會觸發「多了工作就判不出」。
- 開頭空行是合法 YAML,GitHub 會照跑。
- 讀真流程檔的測試只比對幾個步驟名。新關卡若加在 gates 最後、開頭又空一行,測試照綠,那道關卡在試算裡卻永遠不跑。
- 現有的 ②c 只測了區塊中間的空行。

### G2 凍結版本過不了簽章核對:改了推送前掛鉤、新增了測試分檔,兩者都沒簽
severity: major
blocking: 是
引句:「# test_merge_pr:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。改完要跑 lumos anchor approve。」
file: `scripts/lumos_tests/test_merge_pr.py:3`
依據: repro: 在 d79a1f4a 的複本跑 `python3.14 scripts/lumos anchor verify`
```
✗ anchor verify 失敗——驗證器(測試/檢查腳本)跟核可過的簽章對不上:
  scripts/hooks/pre-push(期望 ea0de0c4d7cda1af… 實際 61bee5fd2a978669…)
  沒簽過的檔:scripts/lumos_tests/test_merge_pr.py
```
敘述:
- 線上 gates 的 `Anchor verify` 步驟會紅,推送前掛鉤也會擋。
- 新指令自己試算這個合併請求時,也會擋在同一步。
- 簽章要使用者同意,可能是刻意留到審完才簽。但照現在這個版本推,一定紅。

### G3 GitHub 回「查詢可能逾時」的 GraphQL 錯誤時,指令斷言「沒有合」
severity: major
blocking: 否
引句:「if rc and re.search(r"GraphQL:|HTTP 4\d\d|is not mergeable", err):      # GitHub 明講拒絕才算沒合;逾時、斷線都不算」
file: `scripts/merge_pr.py:545`
依據: repro: 把 `_ci_gh` 換成回 rc=1 加下列錯誤字串、`_ask` 回 `OPEN`,呼叫 `do_merge`
```
(1) Stop GitHub 沒有合:GraphQL: Something went wrong while executing your query. This may be the result of a timeout, or it could be a GitHub bug.
```
敘述:
- 這句錯誤本身就表示結果不明,卻被 `GraphQL:` 這個前綴歸為「明講拒絕」,違反 S4「沒有明確結果的要講不知道合進去沒有」。
- ⚠ 要真的造成誤導,還需要合併在查詢之後才生效。GitHub 實際多常這樣,我沒有驗證。
- 改法是只認明確的拒絕訊息,其餘一律 `Sent`。

### G4 合併成功後印訊息失敗,結果變成「判不出,沒有合」
severity: minor
blocking: 否
引句:「_say(f"合進去了:{done}\n接下來等主線的檢查:\n    python3.14 scripts/lumos ci-wait --sha {done}")」
file: `scripts/merge_pr.py:551`
依據: repro: 讓 `_say` 在印「合進去了」時丟 `BrokenPipeError`,跑 `main(["7"])`
```
沒問題,正在合(這一步不能中斷)
判不出,沒有合:工具出錯 BrokenPipeError: [Errno 32] Broken pipe
(2) rc = 2
```
敘述:
- 這行在 `try` 外面,例外一路跑到 `main` 的通用處理,講成沒合。
- 觸發情境是輸出接到管道、而對方在合併那幾秒關掉了。情境很窄。
- 進入 `do_merge` 之後的任何例外都應轉成 `Sent`,或印訊息失敗時忽略。

### G5 步驟讀沒提供的 GitHub 內建環境變數時,安靜拿到空字串
severity: minor
blocking: 否
引句:「env = {"PATH": f"{self.bin}:/usr/bin:/bin", "HOME": str(self.dir / "home"), "TMPDIR": str(self.dir / "tmp"), "LANG": "en_US.UTF-8",」
file: `scripts/merge_pr.py:307`
依據: file: `.github/workflows/ci.yml:345`
敘述:
- 只提供 `GITHUB_REF`、`GITHUB_SHA`、`GITHUB_OUTPUT` 等幾個,流程檔的 `run` 原文也不檢查用了哪些變數。
- 以後若有步驟寫 `if [ "$GITHUB_EVENT_NAME" = push ]; then 檢查; fi`,試算會跳過檢查還顯示「過」,違反「認不得就判不出」。
- 若用到 `$RUNNER_TEMP` 或 `$GITHUB_ENV`,則會誤判成紅。
- 現在的 gates 步驟沒有用到這些變數。

### G6 中斷或逾時時,步驟裡另開 session 的子程序沒被收掉
severity: minor
blocking: 否
引句:「_load_lumos()._kill_proc_group(p)」
file: `scripts/merge_pr.py:321`
依據: repro: `STEP_LIMIT=3`,步驟用 `start_new_session=True` 開一個 `sleep 20`
```
Stop 「步驟」跑超過 0 分鐘
另開 session 的子程序還活著
```
敘述:
- 這違反 S7「開著的步驟應收掉」。殘留程序的暫存資料夾隨後會被刪掉。
- 既有的 `_kill_proc_group` 在程序物件帶 `_lumos_tree` 標記時,會收整棵子孫。這裡沒有設。
- 我沒有查現行 gates 步驟實際會不會另開 session。

### G7 承認沒驗到的事沒附回頭看的條件
severity: minor
blocking: 否
引句:「真的在 GitHub 上合:第一次實走是這支指令自己的合併請求。」
file: `docs/lumos-toolchain-knowledge/Verification/合併指令重放_2026-12-27.md:51`
依據: rule:CLAUDE.md 鐵則 4「承認風險要附回頭看的條件」
敘述:〈沒驗到的〉兩條都是會過期的話,沒有 `REVISIT:` 行。沒人會回頭確認第一次實走有沒有成功。

## 證據包與 pitfalls 逐筆
- 誤報: E2731d5a88ad1, Ea79c33f8e3c9, Ec0304f39a6e8 理由:三處的檔案都用 `with` 開,或是一次讀完,錯誤路徑會關。
- 誤報: E359a4dfc557b 理由:那是換停止信號的處理器,併發類在本 repo 屬範圍外。
- Efd5da2dd1c6e(事件迴圈)、Ef346573f6e5f(熱路徑):同意記不適用。
- Ec13ee3166176(平行):重放腳本已用有上限的執行緒池,沒有另外的問題。
- Eec3e726527a6(記憶體):輸出只讀尾端 64 KiB,同意。
- E876b46d7022a(外呼):表態寫 satisfied,但 G3、G4 顯示「送出之後不說沒合」還有兩個缺口,既有測試沒蓋到。
- 秘密掃描是「沒檢查」,這份報告也沒有替它做。

## 固定席節點
- `bound-tests-gate`、`測試假綠形態`、`code-loop守衛main-direct盲區`:掛鉤只多印兩行提示,不改任何判定,不影響。
- `anchor-integrity`:合約本身沒被破壞,守衛照常抓到沒簽的改動(G2)。
- `授權與歸屬`:兩支新的 `scripts` 檔案都有 SPDX,沒有進安裝白名單,不影響。
- `測試執行器`、`test-quality-handbook`、`arch-alignment-lens`:沒改執行器或判準,不影響。測試涵蓋缺口見 G1。

## 其他核對
- 驗證紀錄的數字(38 次、2 紅、11 次落後、檔案樹全同、兩列耗時)跟 jsonl 一致。
- 沒有跑 `test_lumos.py`,也沒有對真的合併請求做任何操作。
- 我的暫存 `/tmp/lumos-seat-work/code-合併指令/通才-sonnet` 已刪。
