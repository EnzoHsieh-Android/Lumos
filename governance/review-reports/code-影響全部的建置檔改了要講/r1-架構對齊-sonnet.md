severity: minor

鎖 `/Users/enzo/.cache/lumos/dispatch-lens/8cfd44b4…45e.json.warming` 我沒碰、沒刪,依派工詞只審。LUMOS-LENS 沒附固定席節點,也沒有圖譜節點段或目標架構規則附加段,所以沒有可逐條判的規則。測試只靠讀碼與 grep 對照,沒有執行。

## 發現

### A1 測試輔助 `_gbf_commit` 另寫一份提交輔助
severity: minor
blocking: 否 — 只是測試輔助的重複,沒有改變產品行為,也沒有引入第二種做法。
- 位置:`scripts/test_lumos.py` 新增的 `_gbf_commit`。
- 鄰居:同檔既有的 `_e2eg_commit`。
- 差異:`_gbf_commit` 把 `_e2eg_commit` 的逐檔寫入、刪除、`git add -A`、`git commit` 全抄了一份,只多收「符號連結」一種值。
- 後果:`_e2eg_commit` 日後改了(例如換提交旗標),兩份會分岔。
- 做法:輔助註解自己寫明是 `_e2eg_commit` 的擴充版,所以只是重複,不是跨層。`_gbf_proj` 沒有另造專案,是疊在 `_e2eg_proj` 上。
- 對照:`file: `scripts/test_lumos.py:22175` 既有的 `_e2eg_commit`。

引句:「同 _e2eg_commit,多收一種值:」

## 六組對照

1. **問 git 提交樹:對齊。**
   - `_gradle_tree_present` 是從舊 `_gradle_build_dirs_at` 原樣抽出並泛化。
   - 它沿用 `_ls_tree_items` 的 `--literal-pathspecs`、`-z`、`--full-tree`,也沿用 `GRADLE_SPEC_MAX` 和 `GRADLE_SPEC_BYTES_MAX` 的「候選少就只查候選、太多才列整棵樹」。
   - 改用既有常數 `_CD_REG_MODES` 取代原本寫死的 `("100644","100755")`,反而比舊寫法更貼近專案。
   - `_gradle_build_dirs_at` 變成薄包裝,另一個呼叫端(`_lint_new_report_only_modules`,`scripts/lumos:55859`)行為不變。
   - 沒有第二份 `ls-tree` 解碼。
   - 對照:`file: `scripts/lumos:58395` 的 `_ls_tree_items`、`scripts/lumos:67487` 的 `_CD_REG_MODES`。

2. **認模組與「建置根」:對齊,附註。**
   - `_gradle_root_of`、`_gradle_module_dirs` 都建在既有的 `_gradle_dir_prefixes` 與 `_gradle_module_of` 上,沒有另寫一套逐層查表。
   - 「建置根」跟專案裡的「平台根」不是同一個概念:平台根是 profile 設定,建置根是提交樹裡有設定檔的資料夾與 `buildSrc`。兩者判法沒有重疊。
   - `_gradle_module_dirs` 的註解寫明只給實機驗收用,與其他呼叫端並存的理由有交代。
   - 附註:`scripts/lumos:68297` 另有一處寫死 `buildSrc/`、`build-logic/`,但用途是「不當正式程式檔」,與認建置根不同題。

3. **檔名判斷:對齊。**
   - `_GRADLE_SETTINGS_NAMES` 新增在 `_KT_BUILD_FILES` 旁邊。
   - `_ANDROID_SCAN_NAMES` 改成展開 `*_GRADLE_SETTINGS_NAMES`,消除原本寫死的 `"settings.gradle"` 字串。
   - `_gradle_buildish_name` 的第一條涵蓋 `_GRADLE_BUILD_NAMES` 與 `_GRADLE_SETTINGS_NAMES`。
   - 它是以副檔名、檔名規則判斷的謂詞,不是又一份清單。
   - `scripts/lumos:54628` 的 `_DEP_MANIFESTS` 是依賴宣告掃描,用途不同,不算重複。

4. **推送前判定與擋下類別:對齊。**
   - 新類別 `uncovered-build-file` 與既有 `uncovered-module` 同為 kebab 命名,都走 `_e2e_gate_block(..., gate_code=)`。
   - 外來檔名經 `_e2e_gate_out` 統一消毒。
   - 原因句句式照舊用「;」分段、「這一步放行指令放不掉」收尾。
   - `_e2e_gate_tree` 只問 git 一次,失敗時走 `_e2e_gate_block`,跟原本一致。
   - 唯一值得一提:新欄位 `gate_classes` 與既有 `accept_classes` 是兩個並行的「全部類別」鍵。註解有講理由:`accept_classes` 專屬「整套跑過後新情境不合格」,混記會讓讀帳的人分不出是哪一道。這是以不同欄位區分來源,不是第二種做法,不列為發現。
   - 對照:`file: `scripts/lumos:60073` 既有的 `gate_code=classes[0], accept_classes=classes`。

5. **訊息:對齊。**
   - `_cl_say_e2e_uncovered` 只印靜態說明文字,檔名只經由 `rep["reason"]` 這條已被 `_e2e_gate_out` 清過的路徑出現。
   - 沒有自寫的消毒或 shell 加引號。
   - 「在意的原因」與「接下來」都沿用同一 `elif rep.get(...)` 分支結構,只是把一條擴成兩類、各印各的。
   - 提示的指令只是 JSON 檔裡的鍵名,不含外來路徑,不需要 `shlex.quote`。

6. **測試輔助:不對齊 1 條(A1),其餘對齊。**
   - `_gbf_proj` 疊在 `_e2eg_proj`、`_e2e_tgit` 上。
   - 結果比對用既有的 `_e2eg_eval`、`check`。
   - 沒有重造專案骨架。

最嚴重等級 minor;blocking 共 0 條;不對齊共 1 條,其中 major 0 條。
