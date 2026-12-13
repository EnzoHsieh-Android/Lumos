severity: major
重判結果:F1 引入了鄰居沒有的第二條鉤子輸出管道,照嚴重度錨是 major,所以 blocking 改為「是」。兩欄現在一致。檔首與最後一行總結不變。F1 說明行有一句「所以標 blocking 否」,跟新判定矛盾,我只改了那一句。

severity: major

我只讀、查,沒有新增或修改檔案,所以沒有暫存要清。

## 1. 分層與依賴方向:大致對齊,有兩處沒講清楚

對齊的部分:
- 一支鉤子檔用 `hook_event_name` 分流多個事件,跟 `stop-lint-hook.py` 一樣(`scripts/hooks/claude/stop-lint-hook.py:545-552` 分流 `UserPromptSubmit` 與 `Stop`)。
- Stop 事件各自獨立登記一筆,不併進別人的。`scripts/merge-claude-settings.py:272-293` 的 `check-graph-sync.py` 與 `stop-lint-hook.py` 就是這樣。
- 鉤子不匯入主程式,擋下後才呼叫可信 lumos 記帳。對照 `stop-lint-hook.py:68` 的 `_trusted_lumos` 與主程式 `scripts/lumos:18745` 的 `lint-new --record-stop-block`。
- 預篩排在匯入共用模組和任何寫檔之前,對照 `stop-lint-hook.py:545-551`。
- 預算函式、可信來源解析、`_clean_path_env` 沿用逐字複本加守衛。對照 `stop-lint-hook.py:126-174`、`bypass-ask-hook.py:46-94`、`ci-status-hook.py:153-201`。
- `_Normalizer` 另放一份複本,延續「hook 之間 import 不到,用複本加守衛」的做法(`bypass-ask-hook.py:329`)。
- 主程式端寫快取用 `_home_cache_write` 與 `_home_cache_append_line`(`scripts/lumos:76533`、`76557`),鉤子端目錄用 `_cache_dir_under_home`(`_hookshared.py:27`)。

沒講清楚的部分:
- 鉤子端怎麼附加寫入待驗收檔,沒指名用哪個函式,見 F2。
- 擋下名額的佔位函式要複製還是抽成共用,見 F4。
- 沒有發現跨層直呼:鉤子沒有 import 主程式,主程式也沒有 import 鉤子。

## 2. 命名與錯誤處理:大致對齊

- 吞掉的逾時與失敗用 `_hookevent.mark` 記一筆,對照 `stop-lint-hook.py:198-207`。
- 錯誤分類(結束碼 1、2、3)是新子指令自己的事,鄰居沒有同類子指令可對。
- 子指令旗標 `--record-stop-block` 對照 `scripts/lumos:94190`。
- 閘名分 `deploy-stop` 與 `deploy-verify`,跟 `stop-lint` 與 `lint-new` 分開記的做法一致(`scripts/lumos:18722` 的 `_KNOWN_GATES`)。
- 有一處不一致:找 repo 根的起點,見 F5。

## 3. 第二種做法:有一條 major

- 放行時給使用者的提示用 `systemMessage`,是鄰居沒有的第二種鉤子輸出管道。`scripts/hooks/claude/` 裡沒有任何一支用過這個欄位。
- 鄰居擋下用 `{"decision":"block","reason"}`(`stop-lint-hook.py:516`、`check-graph-sync.py:1128`)。
- 給人看的提示走 stderr,例如 `stop-lint-hook.py:465`、`496`、`501`。
- 注入內容走 `hookSpecificOutput.additionalContext`(`ci-status-hook.py:251`)。
- 計劃自己也承認「還沒在真會談驗過會不會顯示」(REVISIT:2027-01-31),所以引入這條管道是有意的。
- 另外兩處可能是第二種做法,但設計沒講死,各列一條 minor:鉤子端附加寫入(F2)、port-forward 收程序群組(F3)。

## 4. 落點:大致合理

- `Systems/部署後驗收` 新開一篇是對的。對照 `回合結束寫法檢查` 自成一篇,其 `about_code` 只列鉤子與 `_hookshared.py`。
- `hook逾時預算`(逾時表)、`hook信任邊界`(逐字複本守衛)、`codex-harness`(S18 跳過)、`代理繞閘問人`(補連結)都是它們各自管的東西。
- 漏了一篇,見 F6。

## Findings

**F1**
severity: major
blocking: 是
引句:「輸出給使用者的提示,一行列出筆數與每組的」
file 佐證與說明:`scripts/hooks/claude/` 下沒有任何一支用過 `systemMessage`。鄰居的 Stop 擋下走 `decision/reason`(`stop-lint-hook.py:516`),給人看的提示走 stderr(`stop-lint-hook.py:465`、`496`)。計劃在〈依據來源〉列了官方文件並設了 REVISIT:2027-01-31,但這確實是第二條鉤子輸出管道,照嚴重度錨 major 與 blocking 兩欄一致,標 blocking 是。要沿用鄰居的管道,還是把這條納為專案的第二種做法並寫進 `Systems/部署後驗收`,由編排者決定。

**F2**
severity: minor
blocking: 否
引句:「附加一行用附加模式單次寫入」
file 佐證與說明:`_hookshared.py` 沒有「附加一行」的函式,只有 `O_EXCL` 佔名額的 `_claim_mark`(`_hookshared.py:145`)。主程式端用的 `_home_cache_append_line`(`scripts/lumos:76557`)靠 `_regular_own_fd` 擋捷徑與別人的檔。同一個待驗收檔會被鉤子與主程式兩邊附加。鉤子端要自己寫一套,還是抽進 `_hookshared.py`,計劃沒講。⚠ 鄰居裡鉤子端本來就有自己寫檔的先例,如 `stop-lint-hook.py:249` 的暫存加 `os.replace`,所以交編排者判。

**F3**
severity: minor
blocking: 否
引句:「正常結束、例外、收到 SIGTERM 都在 finally 與訊號處理裡收掉整個群組」
file 佐證與說明:主程式已有 `_kill_proc_group`(`scripts/lumos:29555`),還有 SIGTERM 時收群組的先例(`scripts/lumos:46513`、`46574`)。計劃只描述行為,沒說沿用這支。實作若自己寫 `killpg`,就成了第二套。

**F4**
severity: minor
blocking: 否
引句:「佔名額照 [[Systems/回合結束寫法檢查]] 的寫法」
file 佐證與說明:佔名額函式 `_claim` 是 `stop-lint-hook.py:383-398` 自己的函式,不在 `_hookshared.py`。新鉤子要用同樣的 `stop-block` 目錄與 `MAX_BATCHES`,就會多一份複本,或要改動 `_hookshared.py`。計劃沒講要選哪一種,也沒說前綴 `.deploy-` 與 `.lint-` 如何避免互相計數。

**F5**
severity: minor
blocking: 否
引句:「從事件的 cwd 找 git 根,根目錄沒有」
file 佐證與說明:鄰居的起點是 `CLAUDE_PROJECT_DIR` 優先、其次 `payload.cwd`(`stop-lint-hook.py:547-548`)。工具呼叫後事件取 cwd 有理由,因為部署當下的目錄才對,但計劃沒寫為什麼跟鄰居不同。⚠ 不算結構問題,列出供編排者決定要不要補理由。

**F6**
severity: minor
blocking: 否
引句:「新鉤子的登記點照 [[Systems/回合結束寫法檢查]]〈登記點〉那張清單逐項補」
file 佐證與說明:`lands_in` 沒有 `Systems/回合結束寫法檢查`,但這份計劃要沿用它的 `stop-block` 目錄,可能動到它的 `_hookshared.py`(`about_code` 見該節點開頭),還要加三條 `deploy-` 前綴的標記檔。若 `_hookshared.py` 或該目錄的說明有改,那篇現況筆記也要更新。

不對齊共 6 條,其中 major 1 條
