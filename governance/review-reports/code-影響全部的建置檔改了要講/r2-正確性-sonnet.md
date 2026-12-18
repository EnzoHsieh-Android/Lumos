severity: major

## F1 擋下訊息「路徑超過 64 層」那一句,在 `_cl_say_e2e_uncovered` 被拿掉,測試照綠
severity: major
blocking: 是
判準:修補自稱訊息三處改壞測試都會紅,我實際改壞,其中兩處照綠,屬於「測試抓不住具體的錯」。

- 位置:`scripts/lumos` 的 `_cl_say_e2e_uncovered`(「接下來」那段),測試是 `scripts/test_lumos.py` 的 `t_e2e_gate_say_build_files`。
- 改壞法:把 `或路徑超過 {E2E_PATH_DEPTH_MAX} 層:兩張清單都寫不進這支檔` 改成 `:兩張清單都寫不進這支檔`。
- 結果:`t_e2e_gate_say_build_files` 回 12 passed, 0 failed,`t_e2e_gate_build_files` 回 66 passed, 0 failed。
- 原因:測試對「接下來」(`nxt`)只查 `萬用字元(* ? [)、反斜線` 與 `先改檔名再推`。`超過 N 層` 只在 `d["reason"]`(`_e2e_gate_uncovered_block` 那一處)查過。
- 同一個測試還有兩處也漏:
  - 拿掉「控制字元、看不見的字元、」,在「接下來」那處或在原因句那處,兩個測試都照綠。
  - 把「接下來」裡的 `{E2E_PATH_DEPTH_MAX}` 寫死成 `65`,兩個測試也照綠。
- 對照:原因句那處把整句萬用字元部分拿掉,測試會紅。原因句那處把層數寫死成 65 也會紅。所以防得住的只有原因句那邊。
- 佐證:計劃〈實作紀錄〉新增的〈代碼審第一輪折入〉寫「新條件逐處改壞 9 處、訊息 3 處,測試都翻紅」,與我的結果不符。
- 引句:「"萬用字元(* ? [)、反斜線" in nxt and nxt.count("git merge <主線>") == 1, nxt)」(測試只對「接下來」加了這一項,沒有層數與控制字元。)

## F2 訊息列的「寫不進兩張清單」情形仍不完整,而且 64 層的邊界措辭對不上
severity: minor
blocking: 否
判準:訊息講得不全、措辭差一層,不會讓判定做出錯的行為。

- `_e2e_relpath_err` 還會拒收訊息沒講的寫法。我實際造樹驗過:
  - 路徑開頭帶空白(例 ` x/gradle.lockfile`):`non_app_dirs` 正規化時會 strip,所以永遠比不到原檔名。我把它逐檔列進去,仍然被點名擋下。
  - 路徑以 `c:/` 這類磁碟機寫法開頭,設定會被判不合格。我列進去後 `status` 是 blocked,`uncovered_build_files` 是空的,所以是設定載入階段就擋了。
  - 這兩種都沒被訊息涵蓋,使用者照訊息找不到原因。
- 層數邊界:`_e2e_relpath_err` 用 `count("/") >= 64` 拒收。我造的結果是 63 個斜線可免除(`not-required`),64 個斜線免除不了(`blocked`)。檔案在 64 層資料夾底下時訊息說「超過 64 層」,但 64 層並沒有超過。
- 計劃〈回退〉寫的是「64 層資料夾以上」,與程式一致。訊息措辭與計劃不同,差一層。
- 引句:「檔名帶控制字元、看不見的字元、萬用字元(* ? [)、反斜線,或路徑超過 {E2E_PATH_DEPTH_MAX} 層:兩張清單都寫不進這支檔,先改檔名再推」
- 佐證:`scripts/lumos` `_e2e_relpath_err`(約 57969 行起),`c:/` 與開頭空白的判法都在那裡。

## 查過、照規則沒問題的項目
- 鎖定檔三條的連帶判定,我實際在複本裡造樹用 `_e2e_gate_evaluate` 跑過:
  - git 根的 `gradle.lockfile`、`a-gradle.lockfile`、`-gradle.lockfile`、`dependency-locks/a.lockfile`:點名為 `uncovered_build_files`。
  - `Gradle.lockfile`:`not-required`。
  - `money/gradle.lockfile`:落成 uncovered module `money`。
  - `buildSrc/gradle.lockfile`:落成 uncovered module `buildSrc`。
  - `android/gradle.lockfile`:`android` 是不帶 App 的建置根,點名為全域建置檔(`uncovered_build_files`)。
  - 有 `settings.gradle` 但沒有 App 的 `server/gradle.lockfile`:落成 uncovered module `server`。
  - 非 Gradle 專案根的 `gradle.lockfile`:被擋。這與既有的 `gradle.properties` 行為一致,不是新錯。
  - 上述都與「全域建置檔只在帶 App 的建置根直接歸它的檔才點名」一致,沒有新出現沒有出口的擋下。
- 問 git 的路徑數:鎖定檔只多加它自己一個路徑,是線性增長,沒有放大。
- 刪除與換成符號連結:
  - git 根的 `gradle.properties` 與 `gradle.lockfile` 被刪或換成符號連結:`not-required`,不出聲。
  - `android/gradle.properties`、`android/gradle/libs.versions.toml`、`android/gradle.lockfile` 被刪或換成符號連結:落回模組 `android` 那一擋(blocked)。
  - 這與修補後 Issue、計劃、兩份 README 的說法一致。
- `_gbf_commit` 改寫:符號連結與一般檔混在同一批、符號連結蓋掉既有檔、刪除,行為都正確。
- 鎖定檔三條條件各拿掉一次,以及 `==` 換 `endswith`、`in head`、`head.endswith`、`head.partition`、副檔名換掉,共 8 處,`t_gradle_buildish_name` 全部紅。
- 另外三種改壞法 `t_e2e_gate_build_files` 都紅:拿掉 `_e2e_gate_tree` 問路徑時的建置類檔、拿掉「直接歸建置根」的檢查、讓 git 根不算帶 App。
- 唯一例外:只有把 `-gradle.lockfile` 條件拿掉時,`t_e2e_gate_build_files` 照綠(66 passed),但 `t_gradle_buildish_name` 會紅,所以整體仍守得住。
- 被改掉的既有斷言:`t_gradle_buildish_name`、`t_e2e_gate_build_files`、`t_e2e_gate_say_build_files` 的變動都是新增或收緊,沒有放寬。

## 附加段
沒有附加段。

最嚴重等級:major;blocking 共 1 條。
