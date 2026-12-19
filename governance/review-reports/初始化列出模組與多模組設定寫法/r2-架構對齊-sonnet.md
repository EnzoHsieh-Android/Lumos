severity: major

### a1 單元測試資料夾另寫一條名字規則,等於第二套原始碼集分類
severity: major
blocking: 是
引句:「名字整個符合 `test` 或 `test` 接大寫字母開頭的字」
問題:專案已經有一套只看名字形狀的原始碼集分類。`_srcset_name_kind` 回「本機測試」「裝置測試」「正式碼」,底下的 `_SRCSET_SURE_TEST_NAME_RE` 認 test 或 androidTest 接可選的大寫變體。`_gradle_android_evidence` 就是這樣用它的:列 `src`,再用 `_srcset_name_kind(n) == _SRCSET_DEVICE` 過濾。圖譜 [[Systems/gradle模組認法]] 有一條 WHY 寫「由一支只看名字形狀的共用分類回答,不各自寫名單」,來源計劃是〈原始碼集分類統一判測試〉。`t_srcset_single_source` 釘的就是這個「只有一份」。快照新增的 `_gradle_module_unit_test_dir` 改成自己寫 `test(?:[A-Z]\w*)?` 加 `testFixtures` 前綴排除。這是同一個名字形狀的第三份拷貝,之後有人調整「test 加變體」的認法,兩邊就會各自漂移。快照排除 `_srcset_name_kind` 的理由是它連 `integrationTest`、`commonTest`、`testFixtures` 都算本機測試。這個理由只說明需要再收窄,不說明需要另起一條規則。
證據:file: `scripts/lumos` 的 `_srcset_name_kind`、`_SRCSET_SURE_TEST_PAT`、`_SRCSET_SURE_TEST_NAME_RE`、`_gradle_android_evidence`;`scripts/test_lumos.py` 的 `t_srcset_single_source`;`docs/lumos-toolchain-knowledge/Systems/gradle模組認法.md` 的 WHY「src/ 下一層的原始碼集是測試還是正式碼……不各自寫名單」。
建議:`_gradle_module_unit_test_dir` 改成在既有分類上疊篩選。條件是 `_srcset_name_kind(n) == _SRCSET_UNIT` 且 `_SRCSET_SURE_TEST_NAME_RE.fullmatch(n)` 且不以 `testFixtures` 開頭。不要新寫正規式,函式放在 `_gradle_android_evidence` 旁邊的位置照舊。

### a2 健檢「表有錯」那一行自己重組句子,繞過既有的單一來源
severity: major
blocking: 是
引句:「平台 <平台> 的 module_cmds 有錯、整張沒生效:<那句錯誤訊息>」
問題:`module_cmds_error` 的人話句子只有一個出處。`_module_cmd_items` 組句「平台 X 的 module_cmds 有錯——<載入時那句>;…」。`_module_cmds_error_why(pdata, plat, cache)` 是它的共用包裝。它的說明明寫「措辭要改只改 `_module_cmd_items` 那一處」,目前殺傷力驗證、人裁拒絕、選擇點開跑前擋下三處都叫它。快照的健檢新段改成內嵌自己的句式「有錯、整張沒生效:」,變成第四個措辭。之後改載入端的說法,健檢這一行會跟另外三處不一致。
證據:file: `scripts/lumos` 的 `_module_cmd_items`(讀 `p.get("module_cmds_error")` 的那段)、`_module_cmds_error_why`、`_module_cmds_show`。
建議:S23 的「表有錯」行改叫 `_module_cmds_error_why(pdata, plat, cache)`,不自己組句,並用 `_esc_clean` 與 `_DOCTOR_LINE_MAX` 清控制字元、截長。要加「整張沒生效」這類提示,就在呼叫端接尾巴,跟其他三處一樣。預期值表 S5 對應那一列的字面也要跟著改。

### a3 判斷 run_cmd 有沒有 `./gradlew` 另用字串前綴,沒用既有的呼叫詞判斷
severity: minor
blocking: 否
引句:「`run_cmd` 是字串、去掉前面的空白後以 `./gradlew` 接一個空白字元開頭」
問題:專案已有一套認 gradle 呼叫詞的做法。`_gradle_task_list` 加 `_detekt_walk_segments` 會處理續行、`;&|` 分段、env 前綴和 `sh -c`。呼叫詞用 `_is_gradle_head`(`_cmd_basename`)判。快照的 b 檢查改用 `strip().startswith("./gradlew ")` 這種字串前綴,`env X=1 ./gradlew`、多段命令、`sh -c` 包裝都認不出。快照自己列的「只認這一種」是有意收窄,不是疏漏。但同一件事多了第三種看 run_cmd 的方式,而且依據來源表引用 `_gradle_task_list` 卻沒有用它。
證據:file: `scripts/lumos` 的 `_gradle_task_list`、`_detekt_walk_segments`、`_is_gradle_head`、`_cmd_basename`。
建議:至少改成逐段看。用 `_detekt_walk_segments(run_cmd)` 取段,第一個詞字面等於 `./gradlew` 才判。也可以在實作紀錄寫明為什麼不共用。

### a4 `_gradle_layout_fs` 的 `_fs` 命名理由跟既有慣例對不上,走訪與上限也沒標明與鄰居的關係
severity: minor
blocking: 否
引句:「名字照既有慣例:在檔案系統上查的那一版用 `_fs` 結尾」
問題:既有的 `_fs` 後綴是成對的名字。`_gradle_build_dirs_fs` 對應提交樹那版的 `_gradle_build_dirs_at`,兩邊共用 `_gradle_module_of`。`_gradle_layout_fs` 沒有 `_at` 的對應物,所以這句「既有慣例」的理由不成立。它也是第二支往下走整棵樹、判建置根的走訪。另一支是 `_android_build_texts(nested_roots=True)`,同樣用 `_stack_scan_skip`、`.` 開頭略過、`_gradle_has_settings`。共用 `_gradle_has_settings` 和 `_gradle_has_build` 是對的,這點不算問題。但鄰居 `_choice_cov_src_pkgs` 有檔案總數上限,快照只有層數上限,實作紀錄才要量測再看。
證據:file: `scripts/lumos` 的 `_gradle_build_dirs_fs`、`_gradle_build_dirs_at`、`_android_build_texts`、`_gradle_has_settings`、`_choice_cov_src_pkgs`。
建議:把命名理由改成實際原因(往下列,不是往上找),或改叫不帶 `_fs` 的名字。同步在 [[Systems/gradle模組認法]] 說明它跟 `_android_build_texts` 的走訪是兩支各管各的,並把「超過五秒就加資料夾上限」寫成帶日期或帶事件的回頭條件。

檢查過、沒有問題的部分:

- **共用的既有函式**:骨架取模組鍵用 `_module_cmds_key_issue`,平台根相對路徑用 `_e2e_relpath_err`,探針做成第一次用才掃(同 `_init_android_probe`)。
- **C# 那一套的對應**:候選說明和終端 ⚠ 行,跟 `_init_cs_note`、`_init_cs_warn` 同做法。
- **底線開頭的鍵**:`_推測`、`_請先確認`、`_請自己填` 已有先例,放最上層與平台段也都有先例。
- **健檢新段**:S23 放在 S22 之後、S8 之前,位置跟 S22 一致。例外照 S22 用 `warn_soft` 印,清控制字元與截長用 `_esc_clean` 和 `_DOCTOR_LINE_MAX`。回 `None` 表示不適用,`_nodehome_ledger`(S8)有先例。
- **根的寫法**:`roots` 含空字串,跟 `_gradle_root_of` 和 `_gradle_build_roots` 的既有約定一致。
- **測試命名**:`t_gradle_layout_fs` 等新測試的命名與既有 `t_gradle_android_evidence` 同類。
- **暫存**:我沒有建立 `/tmp/lumos-seat-work` 底下的暫存目錄,所以不需要刪。

共 4 條,blocking 2 條。
