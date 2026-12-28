severity: major

**F1 入口沒有自己去找 3.14,`python3` 低於 3.14 時功能完全不作用,而且沒有任何提示**
severity: major
blocking: 是
引句:「Python 是 3.14 以上時,讀 `MAIN` 同資料夾的啟動檔、當場編譯執行」
- 輸入:用 `/usr/bin/python3`(3.9.6)執行入口,例如 GUI、cron、ssh 非互動,或 `python3` 是 3.13、另裝了 `python3.14` 的 Linux。
- 走到哪:入口直接換成原檔。原檔的 `_py_floor_gate` 再用 3.14 重跑原檔,不經過入口,所以每次照舊整份編譯。
- 壞在哪:需求要的省時落空。設計沒寫入口第一行用哪支 Python(原型是 `#!/usr/bin/env python3`),也沒要求入口去找 3.14。
- 重現:拿原型 stub 加真的主程式,隔離家目錄跑 `--help`。

| 跑法 | rc | `~/.cache/lumos/build` 的份數 |
|---|---|---|
| `/usr/bin/python3`(3.9.6) | 0 | 0 |
| `env -i PATH=/usr/bin:/bin` | 0 | 0 |
| `python3.14` | 0 | 1 |

- file: `scripts/lumos:248`(`_py_floor_gate` 直接 `os.execv(path, argv)`,目標是原檔)

**F2 清單上的查詢在瘦身過的工作區會開 git,也會寫檔,S3 與依據不成立**
severity: major
blocking: 是
引句:「應不寫任何檔、不開任何程序;`context` 與 `show` 只准在用量檔加一行。」
- 原因:每支子指令執行前都先過 `_evidence_gate`。`search` 不在 `EVIDENCE_NEEDS`,但參數值裡只要帶 `review-reports` 路徑,就會補取證據。
- 重現:臨時 repo 提交 `governance/review-reports/L1/a.md`,裝上 `post-checkout`,跑 `lumos evidence slim`,再用 audit hook 攔。
  - `lumos stats`:開出 `git rev-parse` 等子程序。
  - `lumos search "governance/review-reports/L1/"`:寫 `.git/lumos-evidence.pending.new`、改名、刪除,印「[證據補取] 1 份…放回」,`L1/a.md` 回到工作樹。
- 壞在哪:
  - `search` 在清單上寫「不寫」,實際改了工作樹與稀疏取出設定,違反 Q2。
  - `handoff` 因為會叫 git 被排除,清單上的指令在這種工作區也會叫。
  - S3 用臨時專案(非稀疏),測不到這條路。
  - 本專案的新工作區會自動瘦身,所以這是常態路徑。
- 行為跟跑原檔相同,錯的是清單的收錄判準、條款與依據。要嘛讓這類參數不走清單,要嘛明寫准許哪些寫入與子程序,並在 S3 加瘦身過的工作區。
- file: `scripts/lumos:121078`(`_evidence_gate`)、`scripts/lumos:122810`(所有子指令都先過)

**F3 漏了整份測試時間與斷言數的條款**
severity: minor
blocking: 否
引句:「啟動時間與整份測試時間有改前改後數字(本機與雲端都量)」
- S1 到 S18 沒有任何一條量整份測試時間。Q3 的「任何測試結果或斷言數不同就不合」「判不出算沒過」也沒有條款承接。
- 照條款全過,任務卡的完成條件仍缺一項數字。
- ⚠ 若主張這幾項只屬前兩段,計劃沒寫明。

**F4 啟動檔不進簽章清單**
severity: minor
blocking: 否
引句:「這份計劃不動那兩張清單,不會撞同一行。」
- 啟動檔是每一次 `lumos` 呼叫最先執行的 repo 程式,也包括 `signoff`、`code-loop pass`、`anchor verify` 這些不在清單上的指令。它決定要不要跑原檔。
- 同樣被自動載入的 `shared_build.py` 在清單裡,理由是改壞會跑錯程式。新檔改壞了 `anchor verify` 一句話都不說,與 Q11 的不變鬆相衝。
- file: `scripts/lumos:48719`

**F5 全新安裝遇到掛鉤同步失敗,以及「同步成功」沒有定義**
severity: minor
blocking: 否
引句:「同步成功才寫新入口;沒成功就保留捷徑,並照現在的方式講掛鉤沒裝好。」
- 全新機器沒有捷徑可保留。照字面做可能完全不建 `lumos` 指令;現在的程式是先建捷徑、再同步掛鉤。
- `_sync_global_hooks` 回多種狀態,沒裝 Codex 會回 `absent`。若實作成「兩家都要 ok」,沒裝 Codex 的機器永遠拿不到新入口。
- S13 說的「掛鉤資料夾寫不進去」,現況是 `copy2`、`mkdir` 直接丟 `OSError`,不會回狀態。設計沒說要接。
- file: `scripts/lumos:47645`

**F6 `shared_build.py` 多了第二個使用者,它的說明、筆記與 `lands_in` 都沒改**
severity: minor
blocking: 否
引句:「直接用 [[Systems/測試共用主程式]] 已有的函式。」
- 該支開頭寫「只給工具鏈本體用」「提交、推送、線上檢查直接跑的主程式完全不受影響」。該節點的 `responsibility` 也只講測試。
- `lands_in` 沒列 `Systems/測試共用主程式`。
- 之後有人為了測試改 `_pick`、`_key`、`_Runpy`,不會知道使用者的查詢靠它,而且啟動檔出錯會安靜改跑原檔,看不出壞了。
- file: `scripts/shared_build.py:6`

**F7 比對「跟直接執行相同」的測試,在全套與分片跑法下會被測試共用機制污染**
severity: minor
blocking: 否
引句:「全域名稱與已載入的模組,應跟直接執行原檔相同。」
- 全套與分片預設帶 `PYTHONUSERBASE`,子程序裡的「直接跑原檔」走共用那條路。已知差異是模組多一個 `usercustomize`、追蹤多一段、遞迴深度少一層。
- S10、S12 的測試若沒清掉這個變數,`-k` 單跑會綠(不開共用),全套才紅;或兩邊一起被污染而比不出差異。設計沒寫要清。
- file: `docs/lumos-toolchain-knowledge/Systems/測試共用主程式.md`(〈已知跟直接執行不同的地方〉)

**F8 「捷徑/symlink」的舊說法,改寫範圍漏了幾處**
severity: minor
blocking: 否
引句:「手冊與說明一起改:`skills/lumos-project-notes/reference.md`」
- 漏掉的地方:
  - `skills/lumos-project-notes/commands/07-安裝維運.md:9`
  - `ARCHITECTURE.md:30`
  - `ONBOARDING.md:105`
- S18 的人工驗收只讀手冊與兩個指令的說明,這幾處會留著舊說法。

**F9 回退後用舊版解除安裝,新入口會留下來**
severity: minor
blocking: 否
引句:「整台機器:還原功能提交後跑」
- 舊版 `cmd_uninstall` 把一般檔一律當「非 lumos 安裝物」保留。
- 主目錄切到舊提交後跑 `uninstall`,或用消費專案裡舊的複本跑 `teardown`,入口與快取都留著。
- 〈回退〉只寫了 `install --force` 這條路。
- file: `scripts/lumos:44953`

**附帶筆記逐條判**
- `Systems/lumos-cli-lifecycle` 的 re-inject 合約:不受影響,設計不碰紀律區塊的注入。
- `Systems/hook信任邊界`:方向上沒破壞。掛鉤回原檔並重驗擁有者與權限;六份逐字複本由既有守衛盯著。實作要保留函式結尾的 `return None`,守衛靠它抽函式。標記要明定只認第二行,因為主程式自己也會含那個標記字串。
- `Systems/測試共用主程式`:見 F6、F7。另外 `t_shared_build_only_inside_run` 要求 `scripts/lumos` 裡 `shared_build` 字樣剛好出現一次,入口內容或安裝程式的註解提到它就會紅。file: `scripts/lumos_tests/test_shared_build.py:488`

**查過而沒有發現的**
- 精簡版:產生器不保留 `install`、`uninstall`;精簡版裝的是一般檔,兩邊的解除安裝互不誤刪。
- `doctor`、`enforcement`、`update`、情境探針、`mods/`:沒找到假設全域指令是捷徑的地方。
- 既有安裝、解除安裝測試:讀到的幾支照設計不會紅(沒有實跑)。
- 查詢清單日後加參數:沒列的參數預設跑原檔,不會放行錯的東西。
- 清理:我的臨時目錄 `/tmp/lumos-seat-work/唯讀查詢讀編好的主程式/整合-sonnet` 已刪,沒有改 repo 任何檔。

最嚴重是 major,blocking 2 條(F1、F2)。
