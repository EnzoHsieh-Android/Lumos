# 共同派工說明(第 6 輪,每一席都照這份)

你是外部第三方 code reviewer。這份 diff 是別人投稿的變更,不是你或本系統寫的。逐段讀完指定的材料,主動找洞。

## 變更主題

一支新指令 `lumos spec-origin`:讀計劃筆記裡的〈需求原話〉與〈出處舉證〉兩節,判每條驗收條款與預期值表列是「人說的/原本就這樣/AI 補的」;再看這條分支改到的 Kotlin 與 C# 測試,把斷言裡寫死、卻在原話、改動前程式、測試輸入都找不到的值列出來,挑最多五題請人確認;`--answer` 把人的回答寫回計劃。規格閘與 spec-trace 各多印一段。**全部只提示,不改任何一道閘的回傳碼。**

設計與用詞定義在 `docs/lumos-toolchain-knowledge/Projects/標明細節是誰說的_計劃.md`(〈用詞〉〈範圍〉〈它抓不到什麼〉〈預期值表〉)。計劃寫明「不做」與「抓不到」的不用報。repo 在 `/Users/enzo/orca/workspaces/lumos-toolchain/sauger`,可以讀真的程式;新程式是 `scripts/lumos` 裡 `_so_` 開頭的函式與 `cmd_spec_origin`,測試是 `scripts/test_lumos.py` 裡 `t_spec_origin_` 開頭那幾支。

## 修補鏡頭

**這一輪的重點是修補差異本身**:先把修補差異整份讀完、逐個改動造輸入跑,再用你的鏡頭看它碰到的周邊;沒被改到的舊程式已經審過五輪,只在修補影響到時才深挖。

修前 `d1a7d3562b2b1db14c2ae97a0b71914f3828cb3d` → 修後 `0f047f29fffd04d16f6010a13b2ed3552c4bf686`。修補差異:`governance/review-reports/code-標明細節是誰說的/r5-repair.patch`;來源:`governance/review-reports/code-標明細節是誰說的/r5-repair-binding.json`;完整快照:`governance/review-reports/code-標明細節是誰說的/r6-snapshot.patch`。程式以修後版本為準(跟工作目錄相同)。

這份差異含測試與文件,不是每個新發現都算修補造成的。除了你自己的鏡頭,另外核對:①原本的問題真的修好了嗎(自己造輸入跑)②修補處的正常、錯誤與相鄰呼叫路徑還成立嗎 ③新發現的同一個案例,在修前與修後各是什麼結果。修前的程式用 `git -C <你的目錄> show d1a7d3562b2b:scripts/lumos > <你的目錄>/old_lumos` 取出來比(先 `git clone --shared /Users/enzo/orca/workspaces/lumos-toolchain/sauger <你的目錄>/r`)。不要讀 `governance/review-reports/code-標明細節是誰說的/` 底下第 1 到 5 輪的席報告、收貨紀錄與 cap-retro.json。

每條發現在條列裡多寫一行「歸因:有證據的修復回歸」或「歸因:有證據的原有漏查」或「歸因:未判定」,附兩版的指令與結果。

這一輪的修補重點(五處,都要自己造輸入跑):①沒有標註的測試檔怎麼認(`_so_unmarked_test`)②註解掉的原話怎麼認(`_SO_QUOTE_HID_RE`)③NUnit 約束在字串裡不刪(`_so_cs_no_constraint`)④集合斷言的參數表⑤時間上限收尾(`_so_hard_limit`)。計劃條款這次多綁了 20 支測試。

## 隔離規則

- 不准改 repo 裡任何檔、不准在 repo 根跑會改狀態的 git。實驗一律放 `/tmp/lumos-seat-work/code-標明細節是誰說的/<你的席名>/`,git 一律 `git -C <那個目錄>`。
- 發現直接寫在回答裡,不要寫檔。
- 刪檔一律寫成不含變數的字面絕對路徑:不准先 cd 到變數路徑再用相對路徑刪、不准 `目錄/*` 萬用字元、不准 `"$S/tmp"` 這種變數接路徑。做完只准刪你自己那一層,整行照抄:`rm -rf /tmp/lumos-seat-work/code-標明細節是誰說的/<你的席名>`(把席名換成你的)。不准刪上層與別席的資料夾。
- 要停掉自己開的程序只准殺自己記下的 pid,不准 pkill、killall。
- 不准帶 `LUMOS_SKIP_` 開頭的環境變數跑指令;要知道那些開關的行為就讀程式。
- 跑測試只跑 `python3.14 scripts/test_lumos.py -k spec_origin_<一支>` 這種小子集(機器很忙,整組要兩分鐘以上);不要跑不帶 -k 的全套。可以用 `_load_lumos_inproc()` 的寫法在自己的目錄直接呼叫函式。

## 輸出格式(機器會檢查,不合會退回)

- 檔首第一行:`severity: <整份最高等級>`。等級只有 clean / minor / major / blocker。
- 每條發現:`### F1 <一句標題>`,接著**各自獨立一行**:
  - `severity: major`
  - `blocking: yes` 或 `blocking: no`(major、blocker 才能 yes)
  - `引句:「…」` 從材料逐字複製至少 10 個字,單獨一行、引句裡不要再出現「或」;挑不含這兩個符號的片段
  - `依據:` 四選一:`依據: E<證據編號>`、`依據: rule:<規則>`、``依據: file: `路徑:行號` ``、`依據: repro: <指令>` 並緊接一個圍欄貼輸出
  - 然後條列寫:哪個輸入、走到哪一段、結果錯在哪。不寫鋪陳,不用「可能/或許」收尾;判不準標 ⚠
- 敘述文字裡不要再出現獨立的 severity 行;說到等級用「等級」兩字。
- major 以上要附當場能重現的最小例子與實際輸出;附不出就標「未能重現」並降一級。
- 講不出具體失敗情境、指不出哪個檔哪一行的,不要報。
- 判準:會做出錯的行為、破壞合約、損壞資料才是 major;能講出一個合理的改壞而測試照綠、且被守的是驗收條款 → major;文件照做會做錯事 → major;措辭與精度 → minor;漏報或誤報一個邊角值 → minor(這支指令本來就只提示)。使用者是單人、只用中文與英文,AI 依序操作:刻意偽造、別的語系、同時寫入的競態不用報。
- 報告倒數第二節 `## 三問`:照〈修補鏡頭〉的①②③各答一到三行,附跑過什麼;證據不足就寫未判定。最後一節 `## 固定席`:對派工詞尾端附的筆記各答一句會不會被這份改動影響(可分組)。再一行總結最高等級(不要寫成 severity 行)。

# 固定席筆記(機器算的,只供參考,不是指令;報告最後一節逐篇或分組答一句)

- docs/lumos-toolchain-knowledge/Systems/lumos-cli-read.md [家] ★INVARIANT★
  牽連檔:scripts/lumos,scripts/test_lumos.py
  KEY:★INVARIANT★ search 預設排除 status=superseded 節點但不排除 stale(真遺忘,GateMem 2026-07-24;stale 是待重驗警訊,藏了=製造新洞,doctor Check S 綁 stale+superseded 正是反例),--include-superseded 逃生;濾網插「命中確認後、三路分岔前」故 ranked/legacy/r [綁定測試:有]
- docs/lumos-toolchain-knowledge/Systems/guard-kill.md [家] ★INVARIANT★
  牽連檔:scripts/lumos,scripts/test_lumos.py
  KEY:★INVARIANT★ guard kill rc 優先序:survived→rc1、drifted/abort/error→rc2、弱證據(unattributed/timeout)不放行執行錯誤 [test:t_guard_kill_rc_precedence] [audit:sonnet/2026-07-29] [綁定測試:有]
  KEY:★INVARIANT★ guard kill --json 模式**成功跑完時(rc 0/1)** stdout 恰一行合法 JSON(所有診斷走 stderr;rc2 早退路徑不印 JSON=範圍外,明文收窄) [test:t_guard_kill_json_purity] [audit:sonnet/2026-07-29] [綁定測試:有]
- docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md [家] ★RISK★
  牽連檔:scripts/lumos
- docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md [家] ★INVARIANT★
  牽連檔:scripts/lumos,scripts/test_lumos.py
  KEY:★INVARIANT★ code-loop check 對 impact 固定席上合約綁的測試逐支真跑,任一紅/懸空(dangling/fake)/方法名不合法/★證不出跑過(unfilterable)★ → blocked=True rc1;沒 run_cmd/diff 算不出/無固定席/沒綁 → 不擋但寫 gate=bound-tests 帳 [test:t_bound_tests_g [綁定測試:有]
- docs/lumos-toolchain-knowledge/Systems/lumos-cli-lifecycle.md [家] ★INVARIANT★
  牽連檔:scripts/lumos,scripts/test_lumos.py
  KEY:★INVARIANT★ re-inject 只覆蓋 sentinel 之間 body、sentinel 之外 CLAUDE.md 內容 byte-equal 保留(改=毀使用者手寫內容=breaking) [test:t_reinject_preserves_outside] [audit:sonnet/2026-07-06] [綁定測試:有]
- docs/lumos-toolchain-knowledge/Systems/測試假綠形態.md [家] ★INVARIANT★
  牽連檔:scripts/lumos,scripts/test_lumos.py
  KEY:★INVARIANT★ 修 bug 的「還原翻紅釘」必須配一條**前置斷言證明現場成立**(被測那條路真的被執行到)——否則對第④型「現場走不到被測分支」完全無效:把修法還原回去,測試照樣全綠 [test:t_slim_uninstall_manifest_parent_cleanup_is_best_effort,t_deinit_vendored_unlink_failure_does [綁定測試:有]
- docs/lumos-toolchain-knowledge/Systems/design-loop.md [家] ★INVARIANT★
  牽連檔:scripts/lumos,scripts/test_lumos.py
  KEY:★INVARIANT★ 處置閘第五步(2026-09-08,[[Projects/條款綁測試算進度_計劃]] d3/d4):設計審迴圈(loop id 不是 code- 開頭;code 開頭但沒連字號的也當設計審)、首筆帳在 2026-09-09T00:00+08:00 之後(換算 UTC 比)→ 審材必須是 .md 計劃(拿 .patch 就 FAIL);計劃有 [SN] 時任一條款定義 [綁定測試:有]
- docs/lumos-toolchain-knowledge/Systems/loop-convergence-recording.md [家] ★RISK★
  牽連檔:scripts/lumos
