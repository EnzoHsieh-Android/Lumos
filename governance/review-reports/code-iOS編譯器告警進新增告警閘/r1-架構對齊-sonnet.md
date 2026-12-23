severity: minor

### F1 新指令沒列進兩處指令清單,鄰居 `dotnet-sarif` 兩處都有
severity: minor
blocking: 否
引句:「**子命令全覽（114 個頂層命令；」
file: `skills/lumos-project-notes/reference.md:121`
file: `skills/lumos-project-notes/commands/INDEX.md:40`
依據: 同類轉接指令 `dotnet-sarif` 在 `reference.md` 的子命令全覽和 `INDEX.md` 的〈裝機、更新、拆機〉那一列都有列名。

這次把兩處的總數改成 114,但清單本身沒加 `xcodebuild-sarif`。讀者在「社群 linter 橋」清單或指令總目錄裡找不到它。`ARCHITECTURE.md:131`、`reference.md:85`、`07-安裝維運.md` 三處都有加。

### F2 C# 與 Xcode 共用的報告產生器仍掛 `_dotnet_` 前綴
severity: minor
blocking: 否
引句:「def _dotnet_build_sarif_doc(items, driver="dotnet-build"):」
file: `scripts/lumos:88329`
file: `scripts/lumos:88470`
依據: 這份檔用前綴分家。語言專屬的叫 `_dotnet_*`、`_detekt_*`、`_dart_*`、`_xcb_*`,跨來源共用的叫 `_lint_*`,例如 `_lint_rel_to_root`、`_lint_tree_prefixes`。

`_xcb_write` 現在呼叫一支名字寫著 `_dotnet_` 的函式,預設工具名也還是 `dotnet-build`。只有 docstring 說明它是兩支轉接共用的。改 C# 那邊的人從名字看不出動它會影響 Xcode 報告。結構是對的,沒有另寫第二份。

## 三問

**1. 分層與依賴方向:對齊。**
- `cmd_xcodebuild_sarif`(`scripts/lumos:88518`)與 `cmd_dotnet_sarif`(`:88629`)放在同一層。兩者都是不載知識圖譜的轉接指令,由 `main()` 分派,`--` 之後參數的剝法相同。
- 語言知識留在轉接指令。閘本體這次只改 `_lint_project_collect`(`:58622`),改法不分語言,符合 `:57529` 那句「閘本身不認識任何語言」。
- 接線判定仍走共用的 `_lint_stack_unwired` 加 `wired=` 回呼(`:44530`、`:44595`)。
- 沒有跨層直呼。

**2. 命名與錯誤處理:大致對齊,只有 F2 一處命名。**
- 失敗一律回 2,標準錯誤以「擋下:」開頭,跟 `cmd_dotnet_sarif` 和 `cmd_dart_sarif`(`:88690`)相同。
- 「提醒:」訊息、`shutil.which` 找工具、`OSError` 只印類別名,寫法都相同。
- `_xcb_refuse` 和 `_xcb_build` 回傳理由字串、由指令統一印出,`_dotnet_sarif_prepare` 是自己印完回 None。兩種都在同一個轉接層裡,結果行為一致,不列。
- `--help` 的 `description="什麼時候用:" + HELP_WHEN[...]` 與 `dest` 前綴寫法照鄰居。
- `_SWIFT_COMPILER_MARK` 用子字串判命令,照 `_SWIFT_PACK_MARK` 的既有做法。

**3. 第二種做法:沒有達到 major 的。**
- 寫檔用既有的 `_write_bytes_atomic`(`:40137`)。
- 路徑相對化用 `_lint_rel_to_root` 加 `startswith("..")`,鄰居 `_dotnet_build_log_line`(`:88311`)也這樣寫。
- 建置資料夾放在報告資料夾底下,隨閘的暫存樹一起收。`_dotnet_child_tmp` 上方註解明講 Xcode 不一律改暫存目錄,這次沒有接進去,跟既有決定一致。
- `_xcb_mask` 把建置資料夾路徑換成固定字樣。閘的 `_lint_sarif_text`(`:57137`)只剝取出樹的路徑,建置資料夾在樹外,剝不到,所以轉接層自己遮是需要的。它的字首來源仍是 `_lint_tree_prefixes`。
- `_xcb_prefixes` 補的「拿掉 `/private`」寫法,跟 `_lint_slashless_forms`(`:57173`)有小段重複。後者回傳去掉開頭斜線的形式,不能直接拿來用,不列。
- 假工具測試沿用 `_csg_*`、`_tqg_repo`、`_doctor_f_section` 這些既有輔助。

**不對齊共 2 條,其中 major 0 條。**

## 固定席筆記逐條回答

- **殘留與判測不到的問答:** 沒有新增。這個範圍沒改 `governance/residual-index.json`。`docs/.governance-log.jsonl` 的新增行裡搜不到 residual、殘留、判測不到,所以沒有換編號或改字重問的問題,也沒有第二個代理可對照。派工附的清單寫「算不出來」,以上是我自己翻 diff 的結果。
- **guard-kill 兩條合約(rc 優先序、`--json` 純度):** 這次的改動段落沒碰 `guard kill`。
- **bound-tests-gate(`code-loop check` 真跑綁定測試):** 沒碰這條路徑。
- **lumos-cli-lifecycle(re-inject 不動 sentinel 之外的內容):** 沒碰。
- **lumos-cli-read(search 的 superseded 濾網):** 沒碰。
- **測試假綠形態(還原翻紅釘要有前置斷言):** `t_xcodebuild_sarif_refuses` 有「★前置★」斷言。其他新測試的前置是否足夠屬測試品質,不在本席範圍。
- **pitfalls-code-loop、loop-convergence-recording、reversibility-governance-ledger(RISK):** 改動沒進這三篇管的邏輯。
- **只列名的節點:** 沒逐篇開。

## 證據包

- `E01b094d03921`(`scripts/lumos:88383`,資源):**誤報**。該行是 `with open(...) as fh:`,檔案會確定關閉。

## 實際跑過的指令

- `cat`:派工詞、`lens.txt`、`r1-evidence.json`。
- `sed`、`grep`:讀 `r1-snapshot.patch`、`scripts/lumos`、`scripts/test_lumos.py`、技能文件與 `pitfalls-lint-adapter.md`。
- `git log`、`git diff`、`git status`:在 `/Users/enzo/harness/lumos-ios-l1` 上唯讀查看。
- 一段唯讀的 `python3`:比對四份文件裡兩個指令名各在哪幾行。

沒跑測試和 xcodebuild,也沒建臨時複本,所以沒有東西要清。派工詞以外那個 `.warming` 鎖檔我沒有查看或刪除。
