severity: minor

### F1 技能文件第 4 步的「上面第 3 步」指錯步驟,「同一條指令」找不到對象
severity: minor
blocking: 否
引句:「驗：照上面第 3 步的做法，在一支這個方案會編到的檔的函式裡加一行沒用到的變數」
file: `skills/swift-idioms/SKILL.md:302`
依據: file: `skills/swift-idioms/SKILL.md:229`

輸入:照〈編譯器告警〉「怎麼接」的 1 到 4 步做的人,做到第 4 步。

同一串編號裡的第 3 步是「把命令加進 `.lumos/lint-project.json`」,裡面沒有驗法,也沒有指令。這一小節在第 4 步之前唯一的指令是第 1 步的 `time lumos xcodebuild-sarif …`。

讀的人如果把「同一條指令」當成它,建置會安靜地回 0,永遠看不到「擋下 NoUsage」。作者要指的是 SwiftLint〈怎麼接(三步)〉的第 3 步,也就是 `lumos lint-new --diff "HEAD..$(git stash create)"`。把那條指令直接寫出來就解決了。

### F2 文件寫「失敗 rc2」,但建置失敗回 0;第 1 步量秒數沒要求先確認建置成功
severity: minor
blocking: 否
引句:「轉接指令 `lumos xcodebuild-sarif`:乾淨建置一次,交一份報告與涵蓋清單;失敗 rc2」
file: `skills/lumos-project-notes/commands/07-安裝維運.md:16`
依據: repro: `python3.14 scripts/lumos xcodebuild-sarif --scheme Ap --out-dir ../out`(自造小套件,正確方案名是 App,真的 Xcode 27.3)

```
xcodebuild: error: The workspace named "App" does not contain a scheme named "Ap". ...
rc=0
sarif results: [{"ruleId": "Uncategorized", "level": "error", "message": {"text": "xcodebuild encountered an error (65)"}}]
xcodebuild.covered: 0 bytes
```

回 0 本身符合計劃:「結果檔讀得懂就寫報告、回 0」。不符的是兩處文字:維運表和指令的 `help` 字串都寫「失敗 rc2」。

照技能文件第 1 步做的人用 `time` 量秒數。方案名打錯,或根目錄有多個專案檔時(加 `--project` 的提示到第 3 步才出現),指令回 0,也沒有「擋下:」。這時量到的是失敗建置的秒數,拿它乘三設時限會偏小。xcodebuild 的錯誤會印在標準錯誤,第 4 步的驗證也會露出問題,所以只標 minor。第 1 步補一句「確認輸出是建置成功再記秒數」即可。

### F3 對不回去的巨集告警條數在去重之前就數,同一條會報成多條
severity: minor
blocking: 否
引句:「lost += path is None and level == "warning"」
file: `scripts/lumos:88440`
依據: repro: 載入 `scripts/lumos`,呼叫 `_xcb_items({"warnings":[w, dict(w)]}, "/tmp/w", {})`,`w` 是一條位置在 `swift-generated-sources/` 且對不回去的告警

```
([], 2)
```

同一條告警因多種處理器或多個目標在結果檔裡重複時(條款 S2 描述的情形),報告端會去重成一條,但標準錯誤印「有 2 條……對不回原始檔」。條款 S13 要求「講有幾條」,使用者照這個數字去 Xcode 裡找會多找。這不影響擋或放行。

### F4 指令索引列轉接指令的那一列沒有 `xcodebuild-sarif`
severity: minor
blocking: 否
引句:「project-notes 技能的安裝維運子檔(索引已經到字數上限 4500,不加)」
file: `skills/lumos-project-notes/commands/INDEX.md:40`
依據: file: `skills/lumos-project-notes/commands/INDEX.md:40`

那一列逐支列出 `sqlfluff-sarif / stylelint-sarif / dart-sarif / dotnet-sarif`,少了第五支。在索引裡搜 `xcodebuild-sarif` 找不到。`reference.md` 仍稱這個索引是 114 個指令的總目錄。

這是計劃裡記下的刻意取捨,索引現在剛好 4500 字。照實列出,由編排者決定要不要把那一列縮寫成能涵蓋五支的寫法。

### 證據包

誤報: E01b094d03921 理由:`scripts/lumos:88383` 是 `with open(...) as fh:`,檔案在區塊結束時會關閉。

### 固定席筆記逐條回答

| 筆記 | 判定 |
|---|---|
| `pitfalls-code-loop` | 不影響。閘的順序和擋下訊息沒改,只改了整專案命令的結果分流。 |
| `guard-kill`(兩條合約:rc 優先序、`--json` 純淨) | 不影響。diff 沒碰 guard kill 的程式路徑。 |
| `bound-tests-gate`(合約) | 不影響。合約測試閘的判定沒改。 |
| `lumos-cli-lifecycle`(re-inject 保留 sentinel 之外內容) | 不影響。沒改注入邏輯。 |
| `lumos-cli-read`(search 排除 superseded) | 不影響。沒改搜尋。 |
| `測試假綠形態`(翻紅要配前置斷言) | 沒看出違反。我看過的 S7、S9 測試斷言了具體的告警和沒檢查到的檔,現場沒走到會紅。我沒有逐支做還原翻紅。 |
| `loop-convergence-recording`、`reversibility-governance-ledger` | 不影響。只有帳本多了紀錄列,寫帳程式沒改。 |
| 只列名的其餘節點 | 這次改動的程式段是新增的轉接指令、整專案分流、Swift 提醒判法和 C# 報告產生器多兩個參數。我沒有逐篇讀這些節點。 |

**新增殘留:** 沒有看到。diff 裡沒有殘留索引檔,治理帳新增列裡沒有 `residual-ask`;diff 中出現該字樣的兩處是 `reference.md` 的指令清單。所以沒有換編號重問,也沒有第二個代理可核對。

### 實際跑過的指令

都在自己的臨時複本裡,做完已刪掉 `整合-sonnet` 那一層。

- **關鍵字測試**,全部通過、0 失敗:

| `-k` 關鍵字 | 通過數 |
|---|---|
| `xcodebuild_sarif` | 60 |
| `t_lint_new_xcodebuild_bridge` | 4 |
| `t_lint_project_uncovered` | 3 |
| `t_swift_lint_unwired_xcodebuild` | 12 |
| `docs_enumeration` | 17 |

- **指令說明:** `lumos xcodebuild-sarif --help`、`lumos --help`。
- **真的 xcodebuild:** 只跑一次(F2 的打錯方案名)。
- **函式直呼:** `_xcb_items`、`_swift_lint_wired`。
- **風險清單:** `lumos pitfalls --diff`。
- **沒跑的:** `t_lint_new_xcodebuild_real`(真 Xcode 走完整道閘),也沒有照技能文件用真的 Xcode 走完 `lint-new`。

最高嚴重度:minor。
