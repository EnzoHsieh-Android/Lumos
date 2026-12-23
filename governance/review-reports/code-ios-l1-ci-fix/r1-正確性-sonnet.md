severity: minor

### F1 新寫的 PITFALL 叫人「照 _swiftlint_real 的擺法」,但那支沒裝工具時並不驗閘的回覆
severity: minor
blocking: 否
引句:「[修法:沒裝工具時改驗一條不靠工具的真斷言(閘講明沒檢查到),照 _swiftlint_real 的擺法]」
file: `scripts/test_lumos.py:127145`
依據: file: `scripts/test_lumos.py:127145`

- **哪個輸入**:下一個人替別的真工具寫測試,照這行的修法打開 `_swiftlint_real` 當範本。
- **走到哪一段**:沒裝 swiftlint 時,它只驗「範本命令是具名常數、開頭是 swiftlint」這條靜態斷言,印「略過真跑」後 `return None`。它不叫閘,也沒驗「閘講明沒檢查到」。
- **壞在哪**:照範本抄出來的是靜態檢查,不是這行括號裡說的那種斷言。`t_lint_new_xcodebuild_real` 的新 docstring「做法同 _swiftlint_real」也有同樣落差,兩者只在「不丟 `_SrcOnly`」這點相同。
- **建議**:把「照 _swiftlint_real 的擺法」改指向 `t_lint_new_xcodebuild_real` 本身,或拿掉這半句。這只影響措辭,不會讓測試或推送擋下。

除此之外沒有找到問題。

### 特別要看的四點
1. **會不會換個方式變假綠**:沒看到。我在複本裡改壞四種,每種至少在一個沒有 Xcode 的環境翻紅:
   - 拿掉 `which` 檢查:「完全沒裝」紅。
   - 拒跑時卻寫出空報告:兩種環境都紅。
   - 不補建置失敗那條錯誤:「只有命令列工具」紅。
   - 建置失敗卻宣稱兩支檔都涵蓋:「只有命令列工具」紅,狀態變成 `clean`,正是要擋的那一型。
2. **Linux**:`found` 為假,期望 `env-unavailable`,`_xcb_refuse` 在叫 xcodebuild、xcrun、git 之前就返回,用不到 swift。我只用拿掉 xcodebuild 與 xcrun 的 `PATH` 在 macOS 上模擬,沒有在真 Linux 上跑。
3. **只有命令列工具**:用 `DEVELOPER_DIR=/Library/Developer/CommandLineTools` 模擬,走 `not-checked` 加「建置失敗」那條,斷言成立。⚠ 裝了完整 Xcode 但 `xcodebuild -version` 失敗的機器(例如授權沒按同意)也會走這條並顯示通過。印出的訊息是「沒有 Xcode,略過真建置」,我不當成發現。
4. **其他真工具測試**:我 grep 了 `raise _SrcOnly` 與 `which(`,列出的跳過理由是平台或來源 repo 檔案,沒看到另一處因為缺工具而丟 `_SrcOnly`。dart、detekt、pwsh 那幾支我只看了 grep 結果,沒有逐支讀。

`errors="replace"` 那一行:輸出是 git 自己的 ASCII 變數名單,補上後行為不變,守衛測試通過。pitfalls manifest 沒有新命中;派工詞後面沒有附角色卡。

### 固定席筆記
- **lumos-cli-lifecycle、lumos-cli-read、guard-kill、design-loop**:不影響。產品碼只改 `_git_foreign_env` 的解碼參數,沒碰 re-inject、search 濾網、guard kill 回傳碼與輸出、處置閘。
- **bound-tests-gate**:不影響。閘的判定邏輯沒動,帳本只追加紀錄。
- **測試假綠形態**:不破壞。新分支是斷言閘的實際回覆,上面的改壞實驗證明那條路有被走到。
- **reversibility-governance-ledger、pitfalls-code-loop(RISK)**:不影響,沒改治理帳寫入與 pitfalls 分級的程式。
- **超出上限只列名的節點**:我沒有逐篇開來讀。依 diff 範圍判斷不受影響,其中授權與歸屬、slim 三篇碰不到改動的地方。
- **pitfalls-lint-adapter**(改動檔的家):`lumos lint` 0 問題,新 PITFALL 只有 F1 的落差。
- **「這次新增的殘留」段**:附的資料裡沒有這一段,沒有殘留題要答。

### 實際跑過的指令
都在 `--shared` 複本裡跑,測試指令都帶 `env -u FORCE_COLOR`:
- `test_lumos.py -k t_lint_new_xcodebuild_real`:真 Xcode、拿掉工具的 `PATH`、`DEVELOPER_DIR` 指向命令列工具,三種各 1 passed。
- `test_lumos.py -k t_every_text_mode_git_call`:7 passed。
- 四種改壞各在兩個無 Xcode 環境跑一次,跑完還原原始碼。
- `lumos lint Systems/pitfalls-lint-adapter`:0 問題。
- `shasum -a 256 scripts/test_lumos.py`:與簽章基準一致。

我自己的那層暫存目錄已刪。

收尾時 `/Users/enzo/harness/lumos-ios-l1-cifix` 的 `docs/.governance-log.jsonl` 多了一行未提交的 `note-reread blocked`(15:28:07,來源 hook,指 pitfalls-lint-adapter 還沒對照)。我沒有在那個目錄下過會寫帳的指令,也沒有動它,請編排者推送前確認這行怎麼處理。

最高等級:minor
