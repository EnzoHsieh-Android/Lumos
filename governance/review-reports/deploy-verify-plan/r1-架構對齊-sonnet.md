severity: major

這次只讀了計劃快照和鄰居程式碼,沒有跑任何實驗。依派工單,我沒有建臨時目錄,所以不需要跑刪除指令。

**1. 分層與依賴方向:大致對齊**
- 鉤子只用標準庫做字串預篩,中了就交給可信來源解析出來的 lumos 子指令判斷。這跟 `stop-lint-hook.py` 一樣:預篩,再呼叫可信 lumos 的 `lint-new`,鉤子不匯入主程式(`scripts/hooks/claude/stop-lint-hook.py:6-9`,`scripts/lumos:45899`)。
- 可信來源解析是逐字複本、`__main__` 包 `_hookevent.guard`、註冊點照 `回合結束寫法檢查` 逐項補。這些都跟鄰居一致。
- 掛 `PostToolUse` 是這個槽 2026-08-21 撤過一次之後的重新使用(`scripts/merge-claude-settings.py:256-259`)。計劃自己已寫明並附 REVISIT,不算不一致。
- 沒有跨層直呼。

**2. 命名與錯誤處理:大致對齊,有兩處缺口**
- 對齊的部分:
  - 設定鍵 `deploy_verify.gate` 跟 `security_evidence`、`note_lint` 同樣是蛇底線加 `gate`(`scripts/lumos:9356`、`scripts/lumos:13236`)。
  - 閘名 `deploy-verify` 用短橫線,跟 `lint-new`、`android-e2e` 一樣,並登記進 `_KNOWN_GATES`(`scripts/lumos:18722`)。
  - `.lumos/deploy-checks.json` 跟 `.lumos/lint.json`、`.lumos/security-tools.json` 同層同命名。
  - `--waive --note` 跟 `lint-new` 的放行寫法相同(`scripts/lumos:47185`)。
- 缺口一:擋下事件不進治理帳。鄰居在擋下後用 `--record-stop-block` 記 `stop-lint`(`scripts/lumos:46861`),計劃只在放棄指令記帳。
- 缺口二:去重標記和待驗收、收據的存放位置與誰負責寫,計劃沒說清楚。

**3. 第二種做法:有一處 major**
- 指令解析:計劃把 kubectl/helm 的指令解析(`-n`、`-k`、`-f`、`--dry-run`、`--context`、`--kube-context`、複合指令)放進 lumos 主程式的 `--record-hook`。
- 現有做法:`bypass-ask-hook.py` 已有完整的 Bash 解析,包括 `_split_cmdsubs`、`_tokens`、導向與分隔符處理(`scripts/hooks/claude/bypass-ask-hook.py:485`、`:546`)。
- 計劃沒有提它,也沒有說為什麼要另寫一套。⚠ 鄰居本身不統一:`check-graph-sync.py:621` 另有一個簡易 `_tokens_of`,所以專案裡沒有「唯一解析器」可對。但新增第三套且不交代,仍是第二種做法,交編排者裁。
- 待驗收與收據的本機快取:`~/.cache/lumos/<名>` 配 `_home_cache_write` 是專案既有做法(`scripts/lumos:76534`)。計劃只寫「本機快取」,沒說用這套,也沒定目錄名。
- 收據格式:既有收據慣例是 `.lumos/e2e-records/`,進版控,推送檢查會讀(`scripts/lumos:51142`)。計劃的收據不進版控,理由說得通。但這是另一種收據位置,⚠ 建議計劃明寫為什麼不同。
- 預設行為:鄰居是專案先宣告才啟動(`ci-status-hook.py:13` 的「總開關」、`stop-lint-hook.py` 靠 `.lumos/lint.json` 預篩)。計劃的鉤子是全域的,只要 Bash 命令含 kubectl 就記錄,`gate` 預設 `block`,沒有「未宣告就靜默」這一關。

**4. 落點:大致合理**
- 每支鉤子各有一個家:`stop-lint-hook.py` 在 `Systems/回合結束寫法檢查`,`bypass-ask-hook.py` 在 `代理繞閘字樣問人`。新鉤子另開 `Systems/部署後驗收` 符合這個慣例,不該併進既有那篇。
- 兩條判讀規則也寫在新節點內,沒有問題。
- `scripts/hooks/claude/deploy-verify-hook.py` 和 `.lumos/deploy-checks.json` 的位置都合既有慣例。
- 註冊點清單應連結到 `回合結束寫法檢查` 的〈登記點〉,不要在新節點另抄一份。

**Findings**

severity: major
blocking: 是
引句:「判斷是不是部署指令、記待驗收」
file: `scripts/hooks/claude/bypass-ask-hook.py:546`
說明:在 lumos 主程式新增第三套 Bash 指令解析,沒說明為何不沿用或抽出 `bypass-ask-hook.py` 那套。

severity: minor
blocking: 否
引句:「同一回合同一個指紋只擋一次」
file: `scripts/hooks/claude/stop-lint-hook.py:384`
說明:鄰居由鉤子自己用 `_claim_mark` 佔名額(`scripts/hooks/claude/_hookshared.py:145`),lumos 只負責判定。計劃寫「交給 `--stop-hook` 判斷要不要擋」,去重標記與批次指紋由誰寫、放哪個目錄沒說清楚。

severity: minor
blocking: 否
引句:「有治理帳的專案記一筆(閘名 `deploy-verify` 登記進已知閘名全集)」
file: `scripts/lumos:46861`
說明:鄰居在擋下後呼叫 `--record-stop-block` 記帳。計劃的 REVISIT 要數「驗收擋下收工的次數」,但只有放棄指令會記帳,擋下不記就數不到。

severity: minor
blocking: 否
引句:「`deploy_verify.gate` 可設 `block`(預設)、`warn`(只印不擋)、`off`」
file: `scripts/hooks/claude/ci-status-hook.py:13`
說明:鄰居是未宣告就完全靜默(零侵入)。新鉤子全域生效、預設擋。⚠ 這可能是刻意設計,鄰居也有全域生效的(`bypass-ask-hook.py`),請編排者裁。

不對齊共 4 條,其中 major 1 條
