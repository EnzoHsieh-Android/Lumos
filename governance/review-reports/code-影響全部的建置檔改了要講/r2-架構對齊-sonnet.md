severity: clean

沒有附加段(派工詞尾端的鎖狀態是「未知」,沒有固定席節點,也沒有目標架構規則可逐條判)。鎖檔 `/Users/enzo/.cache/lumos/dispatch-lens/2d440464…json.warming` 我沒有動,也沒刪。我對這次審查沒有用到它,沒有發現。

## 1. 相依鎖定檔名單:不共用合理,對齊

引句:「    結尾 -gradle.lockfile、上一層正好叫 dependency-locks 的 .lockfile——Gradle 6.4 以前的舊格式放那裡)。」

- 另一張清單是 `_DEP_MANIFESTS`,位在 `scripts/lumos:54623`,收了 `"gradle.lockfile"`。它的用途是依賴層 lint 判斷「碰到依賴宣告檔就掃」,配上 `_is_dep_manifest` 排除 node_modules 等目錄,跟全專案各語言的宣告檔一起列。
- `_gradle_buildish_name` 位在 `scripts/lumos:95567`,只管實機驗收認全域建置檔,而且只看最後一段與上一層資料夾名。
- 兩者的判斷面不同。`_DEP_MANIFESTS` 是全檔名集合加目錄排除,這支要看上一層資料夾名(`dependency-locks`)。硬併會互相牽動。
- `gradle模組認法` 那條 WHY 已寫「跟別處共用的只有建置檔名與設定檔名兩個常數」,所以兩處各寫一份是記載過的取捨。
- 寫法對照:`_is_dep_manifest` 用「常數集合加 `endswith` 後綴元組」。`_gradle_buildish_name` 是一串 `or`,混了「上一層資料夾名」條件,不是單純檔名集合,沒辦法塞進同一種常數元組。同檔其他函式也有行內 `endswith` 加 `or` 的寫法,例如 `scripts/lumos:44453`。這不是第二種做法,只是風格差異,不列為發現。

## 2. 擋下訊息轉述 `_e2e_relpath_err` 的拒收條件:對齊

引句:「            f"檔名帶控制字元、看不見的字元、萬用字元(* ? [)、反斜線,或路徑超過 {E2E_PATH_DEPTH_MAX} 層時兩張清單都寫不進這支檔,先改檔名再推")」

- 層數引用了既有常數 `E2E_PATH_DEPTH_MAX`(`scripts/lumos:58015`),沒有寫死 64。這跟 `_e2e_relpath_err` 的訊息用法一致。
- 其餘條件(控制字元、萬用字元 `* ? [`、反斜線)是手抄自然語言。
- 專案裡別處轉述這支規則的做法是「只看回不回 None,不轉述句子」,例如 `_module_cmds_key_issue`(`scripts/lumos:57973` 的註解寫明)。這兩處是對使用者轉述原因,性質不同,所以不算跨層直呼。
- 手抄條件跟規則本身各寫一份,可能日後漂移。測試(snapshot 行 1693)有斷言訊息含「萬用字元(* ? [)、反斜線」與層數,有一道守衛。
- 兩處訊息(`_e2e_gate_uncovered_block` 的原因句與 `_cl_say_e2e_uncovered` 的「接下來」)各寫一遍,跟同段既有的模組類擋下一致。同一段模組類「建置邏輯 ... 確定不影響 App 才加進 non_app_dirs」也是兩處各寫一遍。不是新做法。

## 3. `_gbf_commit` 與 `_e2eg_commit` 分工:對齊

引句:「    """同 _e2eg_commit,多收一種值:("link", 目標) → 換成符號連結(先換好,其餘照舊交給 _e2eg_commit 寫檔、刪檔、提交)。"""」

- `_e2eg_commit`(`scripts/test_lumos.py:22175`)原本就管寫檔、刪檔、`git add -A`、提交。
- 修補後 `_gbf_commit` 只處理符號連結,其餘全部委派 `_e2eg_commit`,沒有重造輪子。
- 這跟同檔「在既有輔助上加一種情形」的 `_gbf_proj`(包 `_e2eg_proj`)是同一種做法。
- 先做連結再交給 `_e2eg_commit` 提交,順序也合理。

## 4. 新增的摘要行與正文:對齊

- 兩篇 Systems 筆記沒有新寫別人家的檔路徑,只引 `_gradle_*` 函式名與 `[[連結]]`。
- 新增的 WHY 行把「模組那一段不再把建置邏輯並列成不用驗」從原本的混合行拆成獨立一行。這符合「一行一類」,沒有跟既有行重複。
- `gradle模組認法` 的建置類檔名那行補了「相依鎖定檔」,正文展開細節,是既有的「摘要簡述加正文展開」寫法。
- 摘要與正文都沒說明跟 `_DEP_MANIFESTS` 的關係。名單分兩處已有「各有各的用途」的 WHY 涵蓋,不是缺漏。

## 5. 三支拆出的小函式:對齊

引句:「    """rest(這次改到、驗收設定沒包住的檔)在被推送提交裡的建置資訊,提交樹只問一次 → (有建置檔的資料夾, 有設定檔的資料夾, 問到的一般檔集合);」

- 說明文字的寫法:都是首句講回傳,再講規則、`→` 標回傳形狀,跟 `_gradle_build_dirs_at` 一致。
- 命名:`_e2e_gate_*` 前綴放在 `_e2e_gate_modules` 緊鄰上方;`_cl_say_e2e_uncovered` 跟既有的 `_cl_say_e2e_next`、`_cl_say_e2e_accept` 同一系列。
- 呼叫鏈:`_e2e_gate_tree` 一次問提交樹,委派給共用的 `_gradle_tree_present`,沒有另寫一套 git 查法。
- `_gradle_build_dirs_at` 改成呼叫 `_gradle_tree_present`,沒有重複查詢。

## 總結

最嚴重等級 clean;blocking 共 0 條;不對齊共 0 條,其中 major 0 條。
