severity: major

## F1 — 純文件白名單是照本 repo 訂的,消費專案的建置輸入會被當成文件
severity: major
blocking: 是
引句:「定義用推送時挑測試範圍的那一支。」
file: `scripts/lumos:95880`

- 我把 `_docs_only_file` 抽出來實跑:`docs/openapi.json`、`assets/appsettings.json`、`docs/BannedSymbols.txt`、`governance/schema.json` 全部回 True;`docs/snippets/A.cs` 回 False。
- 失敗場景:C# 專案由 `docs/openapi.json` 在建置時產生端點,或 `Directory.Build.props` 連到 `docs/` 下的 `BannedSymbols.txt`。只改這支檔,五個條件全過,本機跳過守門測試與必中的壞程式。前者可能長出沒標權限的端點,後者可能讓分析器失效,正是這兩道要抓的事。
- 〈為什麼〉寫的「看的是程式編出來的東西,程式與工具都沒變」在這裡不成立:程式產物變了,判定卻說沒變。
- 雲端仍會抓到,但 Q6 要的是「判得出是純文件才跳」。
- 建議:起點檢查用更窄的定義,只收 `.md` 與圖片;或被專案檔引用到的路徑一律照跑。S6 加一格這種輸入。

## F2 — 只查雲端檔有那一步,不查那一步會不會在這次推送觸發
severity: major
blocking: 是
引句:「被推那一版的雲端檢查檔裡有起點檢查那一步。沒有的話,跳過就等於兩邊都沒跑。」
file: `configs/new-project/ci/head.yml:7`

- 範本是沒有過濾的 `on: push:`,但這支檔產出後歸專案。
- 失敗場景:專案自己加了很常見的 `paths-ignore: ['**.md', 'docs/**']`。純文件推送時,檔裡有 `dotnet-checks` 那一步,條件 5 成立,本機跳過;雲端整支不觸發。結果兩邊都沒跑,畫面還印「雲端會跑」。
- 同類情況:步驟被註解掉或掛 `if: false`(只做字串比對會命中);`on.push.branches` 只有 main;推到非 GitHub 的遠端,而 repo 裡仍留著 `.github/workflows`。
- spec 沒定義「有那一步」怎麼判,也沒要求看觸發條件。
- 建議:有 `paths`、`paths-ignore`、分支過濾,或判不出時照跑;遠端不是 GitHub 時照跑。

## F3 — `not-run` 會讓專案總表判成失敗,現有讀端有三層不認得它
severity: major
blocking: 是
引句:「掛鉤看到 4 就在彙總檔記 `not-run`。舊掛鉤不認得 4」
file: `scripts/new_project.py:471`

- 第一層:`_PUSH_GATE_STATES` 只有 blocked、passed、skipped。`pp_record_gate` 與 `_push_summary_rows` 會丟掉 `not-run`,那道閘變成「沒留下結果」,`states` 記 failed,還印「多半是掛鉤比主程式舊」(`scripts/lumos:100840`、`scripts/hooks/pre-push:171`)。
- 第二層:就算收下 `not-run`,`_push_summary_gate_status` 的 `rank` 沒有這個鍵。總表的 `_tool_gate` 只接受 `states` 是 passed 或 skipped,其餘判 bad。
- 第三層:治理帳的 `not-run` 不在 `_HARMLESS`,`_saw` 也判 bad。
- 舊掛鉤路徑:記 `skipped`、理由「離開碼 4」。這個理由不在 `_PUSH_NOTHING_TO_CHECK`,所以 `states` 是 failed,總表顯示失敗。
- 結果:每次正常的純文件跳過,總表都可能寫「後來沒放行或沒查成」,違反同節的「也不把它當失敗」。
- spec 只說總表不把它當失敗,沒講 `prepush-summary` 的 `states` 要寫什麼、總表怎麼讀。S7 的考題要走「掛鉤 → push-summary → 總表」整條,舊掛鉤那格也要定義總表顯示什麼。

## F4 — 回合結束的提示沒有任何人看得到
severity: major
blocking: 是
引句:「推送前與回合結束呼叫同一支函式。」
file: `scripts/hooks/claude/stop-lint-hook.py:540`

- 收工鉤子把 `lint-new --worktree` 的 stdout 與 stderr 都接走。只有 rc 1、status 是 blocked、`new` 非空時才輸出。
- 失敗場景:這回合只新增一處八條裡的寫法。提示不進 `new`,狀態是 clean、rc 0,鉤子安靜返回,檔與行完全沒印出來。
- 混有別條時,擋下理由只由 `data["new"]` 組成,提示一樣不見。
- S1 要求回合結束也逐筆印,〈做法〉沒提要改鉤子,`--json` 也沒定義提示欄位。
- 建議:寫明鉤子怎麼呈現(不擋停時用哪個輸出通道),考題要跑鉤子本身,不是只跑 `lint-new`。

## F5 — 放行指令不帶 `--rule`,理由開頭的限制就擋不到
severity: major
blocking: 是
引句:「這八條的理由一定要用這兩個詞之一開頭,不然不收。」
file: `scripts/lumos:58520`

- `--rule` 是選填,省略只印提醒。指紋是 `sha256(規則+檔+片段)[:16]`,從指紋反推不出規則(`scripts/lumos:62105`)。
- 失敗場景:`lumos lint-waive <八條的指紋> --note "先放著之後再看再說"` 沒帶 `--rule`,`_lint_waive_prep` 無從知道它屬於八條,照收。之後不再提示,統計又因放行檔沒有規則而數不到,S3 的「應拒收」破功。帶錯的 `--rule` 同樣繞得過。
- 既有資料也沒定義:放行檔裡這八條原有的舊放行(理由沒有前綴)算不算「判過」。
- 建議:放行時用指紋去查提示帳認出規則;認不出的處理要寫明。

## F6 — 提示帳寫哪一本、多大、保留多久都沒定,三個統計數字會對不起來
severity: major
blocking: 是
引句:「有提示的那次推送記一筆,帶每筆的檔、行、規則與指紋。」
file: `scripts/lumos:25985`

- 幾百筆:一行帳沒有上限。照既有的 `_gate_event_fit` 截到 4096 位元組,估計只剩約二十筆,其餘永遠不算進「提示幾筆」。spec 沒說要截、分筆還是放寬。
- 寫哪一本:新的種類若沒加進 `_GOV_LOCAL_PAIRS`,會進版控帳,每次有提示的推送都弄髒工作目錄。若進本機帳,提示數只有本機的,而判過數來自會提交的放行檔。換一台機器就出現「提示 0、判過 5」。
- 回合結束不記帳:在那裡看到就判掉的,推送時已不再提示,同樣是判過大於提示。
- 期限:`gov --stats` 預設只看 90 天(`rows` 先照 cutoff 篩),放行檔沒有期限。REVISIT 訂在半年後,照預設指令看到的提示數缺前半段。
- 建議:指定帳本與種類;超量時分成多筆;這一段統計不吃 `--since`;判過與真的只數提示帳裡出現過的指紋,或另列一欄。

## F7 — 全形冒號與前置空白會被拒,而錯誤訊息看起來跟輸入一樣
severity: minor
blocking: 否
引句:「這八條的理由一定要用這兩個詞之一開頭」
file: `scripts/lumos:58513`

- spec 全篇用半形 `真的:`。中文輸入法打出的是全形 `真的：`,照字面比對會被拒;前面多一個空白也會。
- 跟既有「至少 10 個字」的規則怎麼疊沒寫。前綴若算在 10 字內,`真的:忘了給鍵值`(去空白 8 字)會被拒,但訊息講的是字數。
- 只寫 `真的:` 會被字數規則擋下,這格沒問題。
- 建議:兩種冒號都收、先去頭尾空白;寫明字數含不含前綴。

## F8 — 第 9 筆以後算進提示數,但畫面上沒有指紋可判
severity: minor
blocking: 否
引句:「最多列 8 筆,其餘寫另外幾筆。」
file: `scripts/lumos:55878`

- 0、1、8 筆沒問題。9 筆以上時,其餘沒有檔、行、指令。
- 推過之後同一段範圍不會再推,沒有第二次機會看到。spec 沒說 `--all` 與 `--json` 含不含提示。
- 建議:印一行查全部的指令,並寫明 `--all`、`--json` 含提示。

## F9 — 合併保護有幾種輸入沒定義 ⚠
severity: minor
blocking: 否
引句:「兩種設法都問:分支保護與規則集」
file: `scripts/lumos:98103`

- 主線名稱怎麼取沒寫(不叫 main 時)。多個遠端或直接推網址時問哪一個、企業版主機怎麼帶,也沒寫。
- 一邊回空清單、另一邊超時:應講查不到,不能講擋不住。spec 沒寫怎麼合併兩個答案;3 秒是單次還是合計也沒寫。
- 有必過檢查、但不含跑起點檢查的那個工作時,照字面兩句都不講。使用者會以為雲端紅了擋得住,實際擋不住。
- 可重用既有的 `_ci_gh`。

## F10 — 新分支首推一定照跑,走 PR 的流程大多省不到
severity: minor
blocking: 否
引句:「這次推送的範圍算得出來,而且改到的全是純文件」
file: `scripts/hooks/pre-push:1054`

- 掛鉤傳給 `dotnet-checks` 的是 `$_rsha..$_lsha`,新分支的 `_rsha` 是全零。`_test_suite_for_range` 算不出這個範圍,回 full。
- 這個方向是安全的,但「開分支、改 README、首推」永遠跳不了,跟目標的「少等一半以上」有落差。
- 建議:寫明首推是刻意照跑,或指定改用分岔點當起點。

帳的其他邊界(沒有版本欄的舊紀錄、空帳、只有 `not-run`、提交已被清掉、寫到一半的行),照 spec 的「判不出就照跑」都落在照跑那一側,我沒列。「帳很大時只從尾端往前找」要注意:治理帳是版控分段加本機兩處,實作仍須按時間合併後取最近一筆。

以上除 F1 的白名單函式外都是讀碼推得,沒有跑測試套件,也沒有改 repo 的任何檔。我的臨時目錄已刪除。

最嚴重等級:major;blocking 6 條(F1–F6),不擋 4 條(F7–F10)。