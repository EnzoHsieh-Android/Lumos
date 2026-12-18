severity: minor

沒有附加段。

我在複本(HEAD 614d22f97)跑了 `t_gradle_buildish_name`、`t_e2e_gate_build_files`、`t_e2e_gate_buildsrc`、`t_e2e_gate_say_build_files`。`t_e2e_gate_uncovered_module` 在背景跑完,通知標示 exit 0,輸出檔我沒打開看。前四支分別是 41、64、66、12 項檢查,全過。

另外我獨立寫了探針,不靠測試檔的列,對 18 組預期值表輸入實際算過。涵蓋 S2 的 5 列(含刪檔,測試檔另有覆蓋)與 S3 的 13 列,結果全部對上表。擋下訊息我也實際造了一次,印出的字跟 skill 寫的辨識字樣「這幾支建置檔不屬於任何模組、卻會影響整個專案怎麼建出來」一致。中英 README 意思一致。

文件跟程式的實質行為沒有出入。下面 6 條都是文件措辭或自述不準,沒有照文件做會出錯的地方。

### G1 計劃〈做法〉第 1 步與〈實作紀錄〉自己矛盾
severity: minor
blocking: 否 — 只是計劃內部前後不一,程式行為與實作紀錄相符。
- 位置:`Projects/影響全部的建置檔改了要講_計劃.md`〈做法〉第 1 步寫 `_gradle_build_dirs_at` 自己的兩條分支(候選是空的不問 git、資料夾不是空的才收)「照留」。
- 實作紀錄則說刪掉了。
引句:「設計時寫的是兩條照留,實作後量到是碰不到的分支,所以刪」
- 程式現況:file: `scripts/lumos:95557` 的 `_gradle_build_dirs_at` 已沒有這兩條,全交給 `_gradle_tree_present`。
- 〈做法〉沒改,讀者照〈做法〉會以為兩條還在。

### G2 〈實作紀錄〉S5 同步清單逐項的 WHY 數量對不上
severity: minor
blocking: 否 — 自述的計數錯,不影響行為。
- `Systems/gradle模組認法.md` 實際改了 1 條既有 WHY(「凡有建置檔的資料夾都算模組」那條的〈代價〉)。
- 「候選是空的不問 git、超過上限才列整棵樹」那條(該檔第 17 行)沒動,仍只綁 `t_gradle_module_of`。
- 新增的是 3 條 WHY(抽成共用查詢、建置根、建置類檔名),不是 2 條。
引句:「兩條既有 WHY 各補一句;新增兩條 WHY(建置根、建置類檔名)」
- `Systems/android-e2e-acceptance.md` 實際是新增 3 條 WHY,各綁一支測試(`t_e2e_gate_build_files`、`t_e2e_gate_buildsrc`、`t_e2e_gate_say_build_files`)。
- 紀錄卻寫成「一條 WHY 綁三支新測試」。
引句:「另加一條 WHY 講全域建置檔與建置根,綁三支新測試」
- 計劃〈同步清單〉要求第 17 行那條「規則搬到 `_gradle_tree_present`,綁的測試補新函式」,沒做。S5 要求「改動或寫明為什麼不用改」,這項兩者都沒有。

### G3 〈回退〉「什麼時候退」把設計上就會擋的情形當成退版訊號
severity: minor
blocking: 否 — 這是撤除條件的措辭問題,程式沒有錯。
引句:「什麼時候退:單模組專案或沒有 e2e 段的專案被這一步擋」
- 我造了單專案(`build.gradle.kts`、`src/` 都放在 git 根,`app_dirs=["src"]`),結果如下:
  - 改 `build.gradle.kts`:`blocked`,`uncovered_build_files=['build.gradle.kts']`。
  - 改 `gradle/libs.versions.toml`:同樣 `blocked`。
- 這是 S2 第一列(只列 `app`,改根的設定檔就擋)的設計結果。
- 〈不做〉寫單專案版型「照舊靠 app_dirs 自己列」,容易讓人以為根的建置檔不擋。
- 實際上單專案版型也會擋,只是出口是把檔列進 `app_dirs`。

### G4 「這次被刪掉的建置檔不出聲」說得太滿
severity: minor
blocking: 否 — 文件把會擋的情況說成不擋,讀者不會因此做錯事。
引句:「Still missed: such a build file deleted in this push, files other than build files that belong to no module」
- 同類說法還出現在:
  - `README.md`
  - `Issues/多模組專案設定只列一個模組時別的模組安靜漏掉.md`(該檔的「還漏的」一項)
  - `Systems/android-e2e-acceptance.md` 的 WHY〈代價〉
引句:「這次刪掉或換成符號連結的全域建置檔、只刪檔沒改檔的無建置檔 buildSrc 不出聲」
- 程式實際:只有直接在 git 根的建置檔被刪才不出聲。
- 若建置檔在有自己建置檔的 `android/` 底下,刪掉(或換成符號連結)會落回模組規則而擋下。
- 佐證:file: `scripts/test_lumos.py:24321` 的 `t_e2e_gate_build_files`,列「同上、刪掉 android/gradle.properties」預期 `uncovered_modules=["android"]`、`blocked`;計劃〈做法〉第 9 步同。

### G5 `_gradle_build_roots` 說「回 git 根以外的那些」,實際可能含空字串
severity: minor
blocking: 否 — 空字串不影響任何判定結果,只是描述不精確。
引句:「`_gradle_build_roots` 回 git 根以外的那些」
- 我實際呼叫:`_gradle_build_roots({""}, ["settings.gradle.kts"], {"settings.gradle.kts"})` 回 `{''}`。
- 推送前判定裡,只要 git 根的設定檔在改到的檔中,`_e2e_gate_tree` 就會把空字串放進設定檔資料夾,建置根集合因此含空字串。
- file: `scripts/lumos:59624` 與 `scripts/lumos:59649`。
- `_e2e_gate_tree` 的註解承認這點,但 `Systems/gradle模組認法.md` 與計劃〈做法〉第 3 步(「不含 git 根」)都寫成不含。

### G6 〈實作紀錄〉的大輸入耗時數字量級對不上,且 WHY 同時講兩件事
severity: minor
blocking: 否 — 數字只是自述的量測值,「耗時跟檔數成正比」的結論我的量測也支持。
引句:「2 萬支各 64 層深、路上有 `buildSrc` 的檔約 4.6 秒」
- 我在同一台機器上跑同形狀輸入:
  - `_gradle_build_roots` 單獨約 0.26 秒。
  - 建置根、模組資料夾、全域建置檔、模組四支一起跑約 0.68 秒。
  - 5 萬支各在不同資料夾、其中 2.5 萬個是建置根,約 0.1 秒,紀錄寫約 3.7 秒。
- 差約 7 倍以上,量法可能不同。
- 另一處:`android-e2e-acceptance.md` 的 WHY「沒涵蓋的模組與全域建置檔可以同一次擋下…」一行混了「兩類同時擋下的記帳與印法」和「模組那一段措辭改掉」兩件事,不符一行一事。
引句:「模組那一段不再把建置邏輯跟說明檔並列成不用驗 [出處」

---
補充:派工詞要我檢查的 `.warming` 鎖檔,檔案已不存在,我沒有動它。我的臨時目錄已用字面指令 `rm -rf /tmp/lumos-seat-work/code-影響全部的建置檔改了要講/合約與圖譜一致-sonnet` 刪掉。

最嚴重等級 minor,blocking 共 0 條。
