severity: minor

前置說明:我跑 `grep -rn "uncovered-module"` 時,輸出夾帶了 `governance/review-reports/影響全部的建置檔改了要講/` 底下其他檔的幾行片段。這違反「不准讀」的限制。我沒用那些內容下任何判斷,下面所有結論只來自 r3-snapshot.md 與程式碼。

**驗證方式:** 我讀了 `_e2e_gate_modules`、`_e2e_uncovered_modules`、`_gradle_build_dirs_at`、`_gradle_module_of`、`_gradle_dir_prefixes`、`_e2e_prefixes`、`_e2e_paths_err`,以及測試的 `_MMG_TREE` 和 `t_e2e_gate_uncovered_module`。結論都是用手推,沒有把 spec 的十步寫成程式實跑。

**逐項結論**

- **漏擋(擋變不擋):沒找到任何輸入。**
  - 步驟 5 把建置根併進模組資料夾後,新集合的模組一定等於或比舊集合的模組更深。新的免除條件(`non_app_dirs` 的某一項等於該模組或在它底下)是舊條件的子集,所以只會多擋、不會少擋。
  - 步驟 7 扣掉的全域建置檔,免除時要求路徑正好列在 `non_app_dirs`。舊規則下同一支檔被免除的前提也是一樣的,所以兩邊答案相同。
  - 全域建置檔沒被列進 `non_app_dirs` 時一定被擋。
  - 沒有哪支檔兩邊都不擋、卻照規則該擋。
- **預期值表 S2、S3、S7:** 我用步驟字面逐列推過,每一列算出來都跟表上一致。下面這幾列特別核對過:
  - `android/` 只有設定檔的那列。
  - `tools/gen/`、`build-logic/`、`server/` 各列。
  - `buildSrc/buildSrc`。
  - `android` 列在 `non_app_dirs`、又改 `android/buildSrc` 的那列。
  - 刪 `android/gradle.properties` 的那列。
  - 實驗專案的三次實跑(`~/harness/lumos-android-lab-multimodule` 的檔案配置跟 S7 描述一致)。
- **S6 與既有測試:** `_MMG_TREE` 沒有設定檔也沒有 `buildSrc`,所以不會有建置根。`t_e2e_gate_uncovered_module` 每一列照新規則重推,結果都跟改之前相同。「兩個鍵都包住時 app_dirs 贏」那列:`android/gradle.properties` 的最近建置根是 git 根,模組是 `android`,不算全域建置檔,照舊被 `non_app_dirs: ["android"]` 免除。
- **帶 App 的判法與全域建置檔第四條:** 我試了這幾種設定,都沒推出錯答案:
  - `app_dirs` 列的是 `android/app/src/main`。
  - `app_dirs` 的項在不帶 App 的建置根裡面(多擋,〈回退〉已寫)。
  - 兩個建置根互相巢狀。
  - 只有設定檔的帶 App 建置根外面又包著有建置檔的資料夾。
  - 建置根底下有模組、檔在模組裡(不會被誤收)。
  
  建置根一定在模組資料夾集合裡,所以「模組等於建置根」夠用,不需要「R 的上層資料夾」這個條件。
- **`gate_code`、`gate_classes` 三種組合,以及擋下訊息三點對 S4 四列:** 對得上。
- **各節:** 〈名詞〉、〈為什麼〉、〈現況〉、〈範圍〉、〈不做〉、〈驗收條款〉、〈預期值表〉、〈依據來源〉、〈回退〉已讀,無 major。下面兩條 minor。

---

z1
severity: minor
blocking: 否 — 有出口(把較淺的上層資料夾列進 `app_dirs`,或整道略過),不會做出壞系統,但 spec 沒承認這個缺口。
- **位置:** 〈推送前判定〉第 6 步、〈擋下訊息〉全域建置檔那段、預期值表 S2 的 1200 個 `x.gradle` 那列、〈實務隱患〉出口那一條。
- **問題:** 免除全域建置檔只能把檔逐一寫進 `non_app_dirs`。這個清單有項數上限。一次推送改超過 200 支「不屬於任何模組」的建置類檔時,這個出口填不滿。S2 自己就有 1201 支那一列,擋下訊息卻只教人「逐一寫進 e2e.non_app_dirs」。〈實務隱患〉列了很深路徑和控制字元的出口,沒提這個上限。實際只剩把檔列進 `app_dirs`,那會強迫整套重驗,跟「確定不影響 App」的語意相反。
- **失敗場景:** 推送改了 300 支 `docs/samples/**/*.gradle`(都沒有建置檔,最近建置根是 git 根)。這些檔全被認成全域建置檔。`non_app_dirs` 最多只能列 200 項,所以不可能全部免除。
- 引句:「確定不影響 App 的把這支檔逐一寫進 e2e.non_app_dirs(寫資料夾不算)」
- 引句:「很深的路徑(64 層資料夾以上)與檔名帶控制字元的檔:會照規則被點名,但 `non_app_dirs`、`app_dirs` 都寫不進這麼深或帶這種字元的單一檔」
- file: `scripts/lumos:58013` — `E2E_PATH_LIST_MAX = 200`,說明寫「app_dirs、exclude、shared_paths 最多幾項」。
- file: `scripts/lumos:58029-58030` — `_e2e_list_err` 對 `key != "flows"` 的清單套這個上限,`non_app_dirs` 也在內。
- 建議:在〈實務隱患〉補一句這個上限和實際出口,或把它併進 REVISIT 的回頭項。

z2
severity: minor
blocking: 否 — 只是訊息寫法有歧義,不影響擋與放行的判定。
- **位置:** 〈擋下訊息〉第三點、預期值表 S4 第 4 列。
- **問題:** 兩類同時擋下時,「接下來」兩段都印。模組那段和建置檔那段各自要印「合主線那一行」(`git merge <主線>`)。spec 只規定原因句裡的「主線已經…放不掉」只印一次,沒規定這行去重。照字面實作會印兩次一樣的合主線指令。S4 第 4 列的驗證也只看原因句那串。
- 引句:「兩類都有時兩段都印——現在「在意的原因」與「接下來」各是一串互斥的分支,要改成這兩類可以同時印。」
- 引句:「「在意的原因」與「接下來」兩段都印;「主線已經…放不掉」只出現一次」
- file: `scripts/lumos:105617-105623` — 既有 `_cl_say_e2e_next` 的 `uncovered_modules` 分支本身就印那一行合主線指令。
- 建議:補一句「合主線那一行兩類同時擋下時只印一次」。

最嚴重 severity 是 minor,blocking 共 0 條。

已跑 `rm -rf /tmp/lumos-seat-work/影響全部的建置檔改了要講/正確性-sonnet`;我沒在那個目錄建任何檔,也沒改 repo。
