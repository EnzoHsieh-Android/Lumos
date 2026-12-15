severity: minor

我逐 hunk 讀完整份 diff(1664 行),並在我自己的複本(已刪除)上實跑了 6 支新測試,全綠:t_gradle_module_of 27 案例、t_e2e_non_app_dirs_cfg 10、t_e2e_gate_uncovered_module 31、t_e2e_non_app_dirs_fingerprint 7、t_lint_new_report_only_files 16、t_e2e_template_no_settings_parse 2。我另外跑了既有的 t_android_e2e_run_script(40 案例全綠),確認範本腳本刪段後沒壞。

### F1 提交樹查建置檔時,「名字叫建置檔的資料夾」裡若有同名的檔,會被誤認成模組
severity: minor
blocking: 否
引句:「d, _, name = os.fsdecode(pb).rpartition("/")」
file: `scripts/lumos` 的 `_gradle_build_dirs_at`(diff 內 1038–1041 行)。

- **計劃怎麼寫的**:〈做法〉寫「只認一般檔,而且路徑正好等於某個候選」。
- **程式實際做的**:程式只檢查「檔名在 `_GRADLE_BUILD_NAMES` 裡、模式是 100644 或 100755」,沒有比對路徑是否等於候選。
- **輸入**:提交樹有 `x/build.gradle.kts/build.gradle.kts`(外層是資料夾、裡面有同名的一般檔)和 `x/y.kt`。
- **走到哪一行**:`git ls-tree -r` 查候選 `x/build.gradle.kts` 時,會把資料夾底下的檔列出來。`rpartition("/")` 得到 `d="x/build.gradle.kts"`、`name="build.gradle.kts"`,於是 `out.add("x/build.gradle.kts")`。
- **實測**:我用 `_gradle_build_dirs_at(root, "HEAD", ["x/y.kt", ...], 20)` 跑出的集合是 `{'x/build.gradle.kts', 'm[1]', '模組 一'}`,多了那個假模組。
- **影響**:只有改到該資料夾底下檔案的推送才會被誤判成模組,實務上極罕見。但這跟計劃預期值表 S1 的「名字叫 build.gradle.kts 的資料夾不算」不一致。
- **測試為什麼沒抓到**:測試夾具 `core/build.gradle.kts/x.txt` 裡面的檔名不是建置檔名,所以測不到這個邊界。
- **建議修法**:窄路徑時多檢一個條件 `pb in 候選集合`;列整棵樹那條路改成不看資料夾名。

### 其餘核對過、沒問題的路徑

**本案特定鏡頭**
- **(a) 計劃條款與預期值表**:S1 到 S6 與預期值表各列我都對照了實作與測試。實際走過的有:
  - S3 的巢狀模組在 `non_app_dirs` 底下仍擋、`benchmark/src` 比模組窄仍免除、`exclude: []` 時單元測試目錄照算、整個模組刪除時不擋、`app_dirs` 贏。
  - S4 的指紋與「改之前的算法」獨立重算相同、按功能寫紀錄前只差 `non_app_dirs` 不算不一樣。
  - S5 的模組最多列 5 個、去重、截止時間用完、git 失敗、丟例外。
- **(b) `_e2e_gate_modules` 的位置**:呼叫只在 `_e2e_gate_fps` 裡,而 CI、整道略過、沒有 e2e 段、主線沒有 e2e 段這幾條早退都在它之前,所以這幾條不受影響。唯一的新行為是「只改文件的推送」現在多跑一次 `git diff`;失敗會擋,計劃〈實務隱患〉已承認。
- **(c) 模組查詢出錯不影響判定**:`_lint_new_report_only_modules` 整段包在 try 裡,用 `_git_timeout`(不會丟逾時例外),時間用完就不問 git。測試覆蓋 None、丟例外、截止時間三種情況,結論都不變。
- **(d) 控制字元消毒**:e2e 擋下的 reason 與 `uncovered_modules` 都經 `_e2e_gate_out` 的 `_out_clean`;lint 提醒行經 `_lint_show`,測試用 `\x1b` 驗過。

**邊界與新舊互讀**
- **層數上限**:`_gradle_dir_prefixes` 在 `count("/") < E2E_PATH_DEPTH_MAX` 時才去掉最後一段。測試涵蓋「剛好 64 層」,把 `<` 改成 `<=` 會翻紅。
- **大型輸入**:10 萬支檔、30 層深,`_e2e_uncovered_modules` 約 0.55 秒;2 萬層深的路徑,前綴計算在 64 層截止。
- **新舊互讀**:`_e2e_cfg_core` 只拿掉頂層 `non_app_dirs`,沒有這個鍵時序列化結果逐位元相同。`_e2e_fingerprint`、`_e2e_canon` 與 `_e2e_feature_record` 三處一致,我找不到其他自己序列化 e2e 段的地方。
- **已承認的限制**:舊版 lumos 讀到新設定會把這個鍵算進指紋,回退節已寫明,不算 finding。

**測試品質**
- 六支測試都以獨立的預期值表驅動,行為測試用真的臨時 git 專案與 `_e2eg_eval` 走完整判定。
- 我挑了幾種改壞,測試都會翻紅:免除方向對調、`non_app_dirs` 重新算進指紋、模組檢查位置挪到 `not-required` 之後。
- `t_e2e_template_no_settings_parse` 只做字串檢查(沒有真的跑 `--preflight`),但 S6 條款本身就寫成這個粒度,我講不出具體改壞測試照綠的情境,所以不報。

**圖譜鏡頭**
- 這次沒有附固定席節點,且 diff 沒動 `governance/residual-index.json`,沒有新增殘留決策。
- 我另外核對了 diff 內新增與改動的筆記:`Systems/gradle模組認法`、`Systems/android-e2e-acceptance`、`Systems/pitfalls-code-loop` 的 WHY 與程式行為一致。
- 兩份 README 與 `Android端到端驗收_計劃` 的指紋與兩端設定比對句也都與程式一致。

severity: minor
