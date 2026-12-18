preflight-4: ran

# 第一輪收貨紀錄(子資料夾裡的 Gradle 根,設計審)

## 前掃(2026-12-18,一席 sonnet,唯讀)

四項:沒定義的詞、壞引用、範圍自相矛盾(含逐列重推預期值)、現況描述對照程式驗語意。

- 壞引用:0。
- 沒定義的詞:8 組(實機驗收與整套驗收、範本腳本與開跑前檢查、設定檢查、e2e 段的鍵、健檢與宣告有 kt 棧、選指令、前半與第六批)。處置:在〈名詞〉各補一條。
- 範圍自相矛盾:2 處,都直接修。
  - 預期值表 S1 第一列的順序。改前:「順序是根的兩支、版本目錄、App 的建置檔(跟改之前相同)」。改後:「順序是根的 build.gradle.kts、settings.gradle.kts、app/build.gradle.kts、gradle/libs.versions.toml(跟改之前相同:後兩支同在第一層,照路徑排)」。原因:現行程式與〈掃描〉第 4 步都是(層數、路徑)排序,App 的建置檔路徑排在版本目錄前面;表上原本的順序改前改後都不成立。連帶把第 4 步「截斷時留下的是各建置根的根建置檔與版本目錄」改成照實寫(版本目錄與第一層模組同層、照路徑排;先丟的是離建置根最遠的模組),250 支那一列補上為什麼留得下來。
  - 〈同步清單〉標題寫「範圍 5 併在 4」,範圍只有四項。改成「範圍 4」。
- 語意類(現況描述對照程式):全部對得上,沒有要改的。前掃沒查完的兩處由編排者補查:
  - 其餘四個子指令是否都只做 Path(root).resolve():開檔看 `_e2e_select_cmd`、`_e2e_history_cmd`、`_e2e_waive_cmd`、`_e2e_coverage_cmd` 開頭,四支都是。HIT。
  - 推送前掛鉤的目前資料夾:git 文件(githooks)寫明非裸倉庫的掛鉤在工作樹最上層執行;計劃那一句補上這個依據,並把「在 git 根跑」改成「傳的是它們自己算出的 repo 根」。改前:「(直接叫 _e2e_gate_evaluate,而且在 git 根跑)」。改後:「(直接叫 _e2e_gate_evaluate,傳的是它們自己算出的 repo 根;git 執行推送前掛鉤時目前資料夾固定在工作樹最上層)」。
- 沒有動到核心裁定(〈需求原話〉三項代裁、〈不做〉)。

## 排乾

- refcheck:對得上 1、不存在 0。
- prose-lint:沒掃到。
- pitfalls --check:有節。
- spec-gate:風險高;範圍覆蓋 ✓;依據來源 ✓ 5 列;預期值表 ✓ 25 列。

## 收貨(四席:正確性、邊界、整合、架構對齊;都是 sonnet)

- 四份報告全部交回後才一次存進卷證(從逐字稿取)。邊界、整合兩席第一版沒有引句行,退回原席補引句(只補格式,內容與嚴重度沒動);邊界席另把開頭一句提到更高等級字樣的總結改寫。
- 機械三道:四份 report-normalize 已正規化;quote-check 四份全數錨定;refcheck 四份 missing 0。seat-check 只觀測(報告沒寫出快照路徑字樣)。
- 收貨後 git status:工作樹除了卷證與兩本帳沒有別的改動。席位臨時目錄已刪。

## 逐條重現與處置

編號:a=架構對齊、c=正確性、b=邊界、i=整合。

| id | 等級 | 發現 | 重現 | 處置 |
|---|---|---|---|---|
| a1 | major | 站錯資料夾的檢查放進分派那支,這一帶是各指令函式自己驗前提 | HIT:開檔看 `_android_e2e_dispatch` 只拆參數;`_guard_dispatch` 的說明寫明 android-e2e 那支「沒有共用的例外接法」;六支 `_e2e_*_cmd` 各自 resolve、各自 `_say_block` | 折:改成六支各接一行 `_e2e_wrong_root_blocked`,測試逐個子指令守 |
| a2 | minor | 名詞說沿用建置根定義,掃描卻只認設定檔那一種、沒有 buildSrc | HIT:`gradle模組認法` 那一節確實列三種 | 折:〈名詞〉寫明只用設定檔那一種與理由;預期值表加 buildSrc 一列 |
| c1 | minor | git 根專案有巢狀設定檔時「跟現在一樣」不成立 | HIT:照規則推,`build-logic/settings.gradle.kts` 會歸零、多走三層、排序往前 | 折:〈掃描〉加「跟不開時比」(超集)、預期值表加 build-logic 一列、〈回退〉改寫 |
| b4 | minor | 同 c1 | HIT(同上) | 折(同 c1) |
| c2 | minor | `code-loop check --repo <子資料夾>` 同樣安靜判成不用驗 | HIT:開檔看 `cmd_code_loop`,帶 `--repo` 時原樣當 repo 根 | 放行:列進〈不做〉並開 Issue。理由:站錯資料夾時那支指令每一道的範圍都錯,不是實機驗收這一道能補的 |
| b3 | minor | 同 c2 | HIT(同上) | 放行(同 c2) |
| c3 | minor | 規則寫明漏了 `macrobench_cmd`、`results_dirs` | HIT:範本腳本 `step` 以專案根當工作目錄、`macrobench_cmd` 原樣執行 | 折:〈規則寫明〉補兩個鍵 |
| c4 | minor | 平台根是 `.`、git 根是純 JVM、另有獨立 Android 建置根時,`test` 被誤擋 | HIT:開檔看 `_gradle_blocked_tasks`,沒有模組前綴的 `test` 對平台根整棵掃、任一支命中就擋 | 折:新掃法改成只給提醒用(參數預設不開),選指令與 init 維持原樣;預期值表加 S7 三列 |
| i4 | minor | 同 c4 | HIT(同上) | 折(同 c4) |
| c5 | minor | 預期值表兩列的輸入不完整(250 支那列沒寫根建置檔與版本目錄;符號連結那列測不到比對) | HIT:讀表確認 | 折:兩列重寫,符號連結拆成兩列 |
| b1 | minor | S5 的手動步驟缺流程檔、缺提交、路徑寫死 | HIT:實驗專案本身沒有 `.lumos`、`.maestro`;開跑前檢查會擋沒提交的改動 | 折:預期值表 S5 加準備步驟一列,寫明沒有那個專案時的替代 |
| b2 | minor | 站錯資料夾的判定式沒寫用存在還是一般檔、沒寫解碼 | HIT:規格原文確實沒寫 | 折:寫明一般檔、`os.fsdecode` 解碼去換行;預期值表加設定檔是資料夾的兩列與路徑含空白中文一列 |
| b5 | minor | 效能沒有條款、數字懸空 | HIT:原本只寫「見實作紀錄」 | 折:加 S8(人工量、5 秒內、數字寫進實作紀錄),〈實務隱患〉寫入席位量到的數字 |
| b6 | minor | 設定檔是符號連結時也算建置根,跟前半的定義不同 | HIT:`os.path.isfile` 會跟著連結走 | 折:規則改成一般檔而且不是符號連結;預期值表加一列 |
| i1 | minor | 規則寫明沒講 `android/` 底下的建置檔要逐檔歸類,下次改到會被推送前擋 | HIT:這是前半上線的規則(帶 App 的建置根的建置檔逐檔明列才免除) | 折:〈規則寫明〉加第四點;S5 加一列驗這件事 |
| i2 | minor | init 換成 Android 骨架後指令在平台根找不到 gradlew | HIT:骨架指令寫 `./gradlew`、平台根預設 `.` | 折:init 維持原樣;第六批補項寫明這一塊 |
| i3 | minor | 同步清單漏了同篇的 WHY、總路線三處、另一篇計劃兩處 | HIT:逐處打開,行號對得上 | 折:〈同步清單〉補上;另一篇計劃那兩句講的是選指令(這份沒改),寫成打開確認 |
| i5 | minor | `macrobench --check-config` 在子資料夾回合格 | HIT:席位實跑;我在 2026-12-18 的實驗也看到同一句 | 放行:列進〈不做〉並開 Issue。理由:它有講出「沒有 .lumos/macrobench.json」,不是安靜,範本腳本下一步會擋 |

架構對齊席另有一條沒標等級的待判(問 git 根用哪支輔助函式):實機驗收這一帶問 git 都走 `_nodehome_git`,照鄰居;計劃已寫明理由。不算發現。

席位的觀察與判準分開驗:c4、i4 兩席量到的現象(會誤擋)我照程式重推成立,但它們只要求「把後果寫清楚」;我的判斷是這是行為退步、不該只寫清楚,所以改了做法(新掃法只給提醒用)。

## 先查世界

- PRIOR-ART(掃描跟著建置根、選指令那一處該不該跟):查 Gradle 併入建置在根建置執行任務時會不會帶到另一個建置。Gradle 官方文件把併入的建置定義成各自獨立的建置(https://docs.gradle.org/current/userguide/composite_builds.html);Gradle 論壇多篇回報在根建置跑 `build`、`test` 不會自動執行併入建置的同名任務,要自己接相依(https://discuss.gradle.org/t/gradlew-build-does-not-run-tests-of-downstream-composite-projects/40748 、https://discuss.gradle.org/t/tests-not-executed-in-composite-build-includebuild/41704)。採用:選指令問的是「在這個建置根跑 test 會不會踩到 Android」,只該看這個建置根自己,所以那一處維持原本的掃法。論壇是社群回報、不是官方保證,這裡只拿來支持「不要擴大」這個保守方向。
- PRIOR-ART(站錯資料夾、問工作樹最上層):git 官方掛鉤文件寫明非裸倉庫的掛鉤在工作樹最上層執行,推送時例外的幾支不含 pre-push(https://git-scm.com/docs/githooks);同一頁寫掛鉤裡 git 會帶 `GIT_DIR` 等環境變數。另有郵件串回報在掛鉤裡 `rev-parse --show-toplevel` 回的是目前資料夾(https://lore.kernel.org/git/TU4PR8401MB111758B9513DD7D8B96CBFAAF90E0@TU4PR8401MB1117.NAMPRD84.PROD.OUTLOOK.COM/)。採用:那種情況兩邊相同、這一道不擋,退回現在的行為;寫進計劃〈站錯資料夾〉與〈實務隱患〉。子模組裡 `--show-toplevel` 的行為沒查到文件,邊界席實測工作樹與符號連結都回實際路徑。
- 檢查放哪一層(a1):這是專案內部的一致性問題,沒有外部做法可查;依據是既有程式的說明文字(見重現表)。
