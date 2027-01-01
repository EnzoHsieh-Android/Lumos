severity: major

## F1 — 回合結束那一道看不到提示
severity: major
blocking: 是
引句:「推送前與回合結束呼叫同一支函式。」
佐證 file: `scripts/hooks/claude/stop-lint-hook.py:540`
- 輸入:本回合新增一處 `items(list) { }`,沒給識別值,其他乾淨。
- 經過:提示移出 `new` 後,`lint-new --worktree` 回 0。掛鉤遇到 `rc != 1` 直接 `return 0`。子程序的 stderr 被 `communicate` 收走,只有 rc 2 的幾種情況會讀它。
- 結果:回合結束完全沒有輸出。S1 要求「推送前與回合結束…逐筆印出」做不到。
- 缺口:共用函式只能分流,不能讓掛鉤印字。spec 沒寫要改掛鉤和 `--json` 欄位,也沒寫用哪個通道讓 AI 看到(不擋停時 stderr 通常到不了模型)。

## F2 — 不帶 `--rule` 就能繞過「真的:/假的:」
severity: major
blocking: 是
引句:「這八條的理由一定要用這兩個詞之一開頭,不然不收。」
佐證 file: `scripts/lumos:127523`、`scripts/lumos:58541`
- 輸入:`lumos lint-waive <指紋> --note "先放著之後再看這一筆"`,不帶 `--rule`。
- 經過:`--rule` 是選填。指紋是雜湊,推不回規則。`_lint_waive_prep` 原樣放行。帶錯的 `--rule` 也一樣過。
- 結果:收下、之後不再提示、沒有真假判定。統計裡也歸不到任何規則,S3「應拒收」失效。
- spec 要寫明工具怎麼從指紋認出這八條,例如查提示帳;查不到時怎麼辦也要寫。

## F3 — 「判過」和「提示」取自兩個母體,數字會錯
severity: major
blocking: 是
引句:「判過的筆數從放行檔數。」
佐證 file: `scripts/lumos:62149`、`scripts/lumos:2033`
三個具體輸入:
- **回合結束就判掉**:AI 在回合結束看到提示後立刻判「真的:」。推送時它已不再提示,提示帳沒有這筆,放行檔有。結果判過 1、提示 0。這是最常見的流程。
- **舊放行**:這八條 2026-11-05 起一直會擋,既有放行檔裡同規則的舊紀錄沒有「真的:/假的:」開頭。照字面數放行檔,它們全算「判過」,卻從沒被提示過。
- **換機器或工作樹**:放行檔進版控;提示帳若放本機帳,分子會大於分母。

RETIRE-IF 和恢復擋靠這些數字。應定義為:判過 = 提示過的指紋集合與「理由帶固定開頭的放行」取交集。回合結束的提示也要記帳,或明寫不算。

另外,同一檔兩行內容完全相同、同一規則時指紋相同:只算 1 筆提示,判一次兩處都消失,即使一真一假。spec 至少要寫明這個限制。

## F4 — 雲端只查步驟字樣,純文件推送時雲端可能根本不跑
severity: major
blocking: 是
引句:「被推那一版的雲端檢查檔裡有起點檢查那一步。沒有的話,跳過就等於兩邊都沒跑。」
佐證 file: `scripts/new_project.py:351`
- 輸入:消費專案的 `ci.yml` 保留起點檢查那一步,但 `on: push:` 加了很常見的 `paths-ignore: ['docs/**', '**.md']`(範本註解明寫這支檔之後歸專案)。然後只改 README 推送。
- 同類輸入:`branches: [main]` 下推功能分支;提交訊息帶 `[skip ci]`;該步驟被註解掉或設 `if: false`(只比字樣仍算有)。
- 結果:本機跳過,雲端整個不觸發,畫面卻印「雲端會跑」。這正是 spec 自己說的「兩邊都沒跑」。
- 要嘛條件 5 一併檢查觸發條件(判不出就照跑),要嘛把這個殘留寫明、畫面改口。

## F5 — 有提示時仍寫「沒有新增的告警」
severity: minor
blocking: 否
引句:「移到「提示」那一格,不進會擋的那一格。」
佐證 file: `scripts/lumos:62305`、`scripts/lumos:62405`、`scripts/lumos:55889`
- 只有八條命中時 `new` 是空的,狀態為 `clean`。
- 原因寫「沒有新增的告警」,帳記 `passed` 加同一句,`lint-new` 印「✓ …沒有新增的告警(狀態 clean)」,JSON 是 `total: 0`。
- spec 應指定 clean 但有提示時這幾處的措辭和欄位。

## F6 — 提示帳的閘名與種類沒定,照現況會讓專案總表誤報失敗
severity: minor
blocking: 否
引句:「有提示的那次推送記一筆,帶每筆的檔、行、規則與指紋。」
佐證 file: `scripts/new_project.py:524`、`scripts/lumos:2033`
- 若記成 `lint-new` 閘加一個新種類(不在 `_HARMLESS` 裡),總表的 `_saw` 判 `bad`,靜態檢查那列顯示「沒放行或沒查成」。
- 若沒加進 `_GOV_LOCAL_PAIRS`,每次推送都寫版控帳,弄髒工作目錄。
- spec 要寫明閘名、種類、進哪本帳。

## F7 — 判真假要提交放行檔,有兩個沒講的後果
severity: minor
blocking: 否
引句:「它本來就不擋,重複講沒有用處。」
佐證 file: `scripts/lumos:58546`
- 提示是在推送放行時印的。之後照指令判,會改到 `.lumos/lint-waivers.json`。
- 這支檔不是簿記檔:高風險分支在代碼審通過後提交它,留痕失效(`_lint_waive_done` 自己印了這句)。
- 它也不是純文件:下一次推送帶著它,C# 起點檢查不會跳。
- 「不擋、不用放行」的提示,要量數字卻得付放行的成本,spec 應寫明。

## F8 — `not-run` 在多個 ref 時怎麼合併沒定義
severity: minor
blocking: 否
引句:「推送彙總把它跟「沒有擋下」分開列;專案總表不把它當有跑,也不把它當失敗,看更早那次。」
佐證 file: `scripts/hooks/pre-push:172`、`scripts/lumos:100837`、`scripts/lumos:100862`
- 現況 `pp_record_gate` 只收 `passed`、`skipped`,其他值靜默丟掉;`_PUSH_GATE_STATES` 與 `rank` 也不認得 `not-run`。照字面只「記 `not-run`」,這一行會消失,彙總印「沒留下結果」,總表判失敗。
- 一次推兩個 ref,一個 `not-run`、一個 `passed` 時取哪個,spec 沒寫。取 `passed` 就把沒跑講成沒擋。
- 總表的 `hook_ok`(`scripts/new_project.py:511`)和 `_HARMLESS` 也要一起認得它。

## F9 — 「最近一次起點檢查」要讀兩本帳
severity: minor
blocking: 否
引句:「帳上最近一次起點檢查(不算「沒跑」)是完整通過」
佐證 file: `scripts/lumos:77019`、`scripts/lumos:2033`
- `passed`、`skipped` 進本機帳;`blocked`、`warned`、`not-scanned` 進版控帳。
- 〈實務隱患〉只寫「帳是本機的」。照此只讀本機帳,「先通過、後被擋」會看到舊的通過,違反預期值表「最近一次是擋下就照跑」。
- 要寫明兩本合併、按時間排。

## F10 — 有必過檢查,但不含起點檢查那個工作時,不會警告
severity: minor
blocking: 否
引句:「問 GitHub 主線有沒有「必過的檢查」(兩種設法都問:分支保護與規則集)」
佐證 file: `configs/new-project/ci/head.yml:9`
- 輸入:分支保護只要求另一支 workflow 的 `build`。
- 結果:兩句都不講,但起點檢查在雲端紅了照樣能合。
- 應比對必過清單有沒有那個工作,或把措辭講準。

## F11 — ⚠ 「純文件」的副檔名可能是 C# 建置的輸入
severity: minor
blocking: 否
引句:「而且改到的全是純文件(README、docs、assets 底下的文字與圖,或審查卷證這類紀錄)」
佐證 file: `scripts/lumos:95884`
- 輸入:專案檔用 `AdditionalFiles` 或內嵌資源引用 `docs/BannedSymbols.txt`、`assets/*.json`,只改這支檔。
- 結果:五個條件都成立而跳過,分析器或測試結果其實可能改變。雲端仍會跑。
- 我沒有查到消費專案真的這樣放,所以標 ⚠。

總結:最嚴重 `major`;blocking 4 條(F1–F4),minor 7 條。我沒有跑任何測試,也沒有建實驗目錄,所以沒有東西要清;F1–F4 是讀程式推得的,沒有實跑重現。