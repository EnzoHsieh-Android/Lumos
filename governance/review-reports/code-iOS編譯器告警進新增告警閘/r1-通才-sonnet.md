severity: minor

逐 hunk 讀完後沒有找到 major 或 blocker。共三條 minor:一條是提示訊息的條數算錯,兩條是技能文件接法步驟有缺。

### F1 同一條對不回去的巨集告警,提示的條數按清單重複數累加
severity: minor
blocking: 否
引句:「lost += path is None and level == "warning"」
file: `scripts/lumos:88438`
依據: repro: python3.14 -I /private/tmp/claude-501/s/775841488459/scratchpad/sonnet_probe.py(把同一條巨集展開檔告警給兩次、還原結果為空,呼叫 `_xcb_items`)
```
two archs, same macro warning -> ([], 2)
```
通用模擬器目的地會編不只一種處理器,結果檔裡同一條告警會重複出現,計劃的 S2 就是為此去重。`lost` 在去重之前逐列累加,而對不回去的告警不會進 `got`,所以永遠不會被去重。使用者實際只有 1 條,標準錯誤會印「有 2 條」,去 Xcode 找不到第二條。擋或放的判定不受影響。改法是把 `(rule, 展開檔, 行, 訊息)` 收進集合,最後取集合大小。現有的 S13 測試每次只餵一條,抓不到。

### F2 技能文件的接法步驟沒講 `--destination`,macOS 專案照抄會用 iOS 模擬器目的地
severity: minor
blocking: 否
引句:「專案檔不只一個時加 `--project` 或 `--workspace`；要加別的 xcodebuild 參數，寫在最後的 `--` 後面」
file: `skills/swift-idioms/SKILL.md:296`
依據: repro: grep -c destination skills/swift-idioms/SKILL.md
```
0
```
`HELP_WHEN` 寫這支指令給「iOS、macOS 專案」用,預設目的地卻是 `generic/platform=iOS Simulator`。整份技能文件沒有出現 `destination`,只有 `--help` 查得到。只做 macOS 的 Xcode 專案照步驟 1 與步驟 3 接,會拿 iOS 模擬器目的地去建。⚠ 我沒有實跑 macOS 專案確認 xcodebuild 在這個情況下的錯誤形狀。步驟 4 的驗證會發現沒擋下,但文件沒告訴使用者要改哪個參數。補一句「macOS 專案加 `--destination generic/platform=macOS`」即可。

### F3 步驟 1 量秒數時,建置失敗也以 0 結束,文件沒叫人確認建置成功
severity: minor
blocking: 否
引句:「time lumos xcodebuild-sarif --scheme App --out-dir /tmp/xcb-try」
file: `skills/swift-idioms/SKILL.md:285`
依據: rule:Projects/iOS編譯器告警進新增告警閘_計劃#S4
只要結果檔讀得懂,建置失敗也回 0,錯誤寫在報告裡;`t_xcodebuild_sarif_build_failure` 驗的就是這個行為。使用者在步驟 1 打錯方案名或缺設定檔時,`time` 量到的是一次很快失敗的建置。照步驟 2 用「三倍」去設 `lint_new.budget_sec`,時限會偏小,之後推送時逾時。步驟 1 該補一句:確認輸出是 BUILD SUCCEEDED,或報告裡沒有 error,秒數才算數。

### 證據包
- E01b094d03921(`scripts/lumos:88383`,資源):誤報: E01b094d03921 理由:那一行是 `with open(...) as fh:`,離開區塊就關檔。

併發類(鎖、交易)照派工詞判範圍外。

### 固定席筆記逐條回答
- `Systems/pitfalls-code-loop`:不影響。diff 沒有改風險分級或代碼審留痕的程式。
- `Systems/guard-kill`(rc 優先序、`--json` 單行):不影響。沒有改 guard kill 的路徑。
- `Systems/bound-tests-gate`:不影響。合約綁定測試的跑法沒改,新測試只是增加。
- `Systems/lumos-cli-lifecycle`(re-inject 保留 sentinel 外內容):不影響。沒有改注入程式。
- `Systems/lumos-cli-read`(search 預設排除 superseded):不影響。沒有改搜尋。
- `Systems/loop-convergence-recording`、`Systems/reversibility-governance-ledger`:不影響。記帳程式沒改,治理帳只多了 12 行紀錄。
- `Systems/測試假綠形態`(還原翻紅要配前置斷言):沒看到違反。`t_xcodebuild_sarif_refuses` 有「前置:上一次有留下報告」的斷言。S9 測試的兩組案例互為對照,分別斷言有擋與沒擋。
- 只列名的其餘節點:本 diff 改的行為集中在轉接指令、涵蓋分流、SwiftLint 判法與提示文字,沒看到破壞那些節點宣稱的地方。我沒有逐篇打開讀。
- 新增殘留:沒有。`governance/residual-index.json` 在這個範圍沒改,`docs/.governance-log.jsonl` 新增的行裡沒有 `residual-ask`,所以沒有換編號或改字重問,也沒有第二代理要核對。

### 實際跑過的指令
- 在自己的 `git clone --shared` 複本跑 `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k xcodebuild`:77 passed、0 failed。其中含真 Xcode 27.3 的 `t_lint_new_xcodebuild_real`。
- 同樣方式跑 `-k swift_lint`:59 passed、0 failed。
- 上面 F1 的探針與 F2 的 `grep -c`。
- 做完已刪除自己那一層臨時目錄。

最高等級:minor。
