severity: major

### F1 刪掉技能文件第 3 步「加驗共用設定」那條,S4 的測試照樣全綠
severity: major
blocking: 是,這條測試抓不住本次修補的核心改動被拿掉
引句:「check(f"⑦{where}:驗的時候連引用的那份設定一起驗(閘讀不到它時不會提醒)", "只有那一份" in txt, txt[:1500])」
依據: repro: 在臨時複本刪掉 `skills/swift-idioms/SKILL.md` 裡以「   - 設定檔用 `parent_config`」開頭的那一行,再跑 `env -u FORCE_COLOR LUMOS_TEST_TIMEOUT=600 python3.14 scripts/test_lumos.py -k t_swift_lint_template_valid`
```
刪掉行數 1
13 passed, 0 failed
```
歸因:有證據的修復回歸(這次新增的步驟與斷言有缺口;修前 ab4fbe65 沒有這條步驟,也沒有這條斷言,查 r3-repair.patch)

- **原因**:`sect` 是〈檢查閘接法〉到檔尾的整段。下面〈SwiftLint 設定檔要注意〉也含「只有那一份」,所以第 3 步整條拿掉仍然過。
- **失敗場景**:之後改文件把這一步刪掉,照三步做的人只加 `try!`。共用設定漏讀時看到「擋下」就以為接好了。S4 條款「兩處…都講要驗到設定檔引用的那一份」仍顯示有守。
- **建議**:只切第 3 步那一段(從「3. 驗」到「**範本為什麼長這樣**」),再對這一段斷言。

### F2 「測試檔名的檔預設不擋」不成立,Xcode 的標準版面照擋
severity: major
blocking: 是,新寫進文件的閘行為是錯的,照文件理解會判斷錯
引句:「測試資料夾與測試檔名的檔預設不擋（閘對所有語言都這樣）」
依據: repro: 自造 repo,改 `AppTests/FooTests.swift` 加一個 `try!`,跑 `lumos lint-new --diff "HEAD..$(git stash create)"`
```
擋下:HEAD..652768d3… 帶進了新的問題(1 條新增告警)(狀態 blocked)
  - AppTests/FooTests.swift:1 [force_try] Force tries should be avoided
```
歸因:有證據的修復回歸(這句是本次修補新增的;修前文件沒有這個宣稱)

- **原因**:`_PITFALL_DIFF_TEST_PAT`(file: `scripts/lumos:51112`)只認叫 `test/`、`tests/` 的資料夾,以及 `test_`、`_test.`、`.test.`、`.spec.` 這幾種檔名。
- **實測照擋**:`AppTests/AlphaTests.swift`、`AppTests/Helper.swift`、`Sources/AlphaTest.swift`、`Sources/AlphaSpec.swift`。
- **實測不擋**:只有 SwiftPM 版面的 `Tests/FooTests/FooTests.swift`(狀態 clean,列為測試檔)。
- **失敗場景**:Xcode 專案的人以為測試碼不受閘管,在 `MyAppTests/FooTests.swift` 寫 `try!`(測試裡很常見),推送被擋。這個方向是大聲擋下,不是安靜漏抓。
- **建議**:照實寫「只有 `Tests/`、`test/` 資料夾(與 `_test.` 這類檔名)不擋;Xcode 的 `XxxTests/`、`XxxTests.swift` 照擋」。

### F3 「宣告檔位置或檔名不對」實際常回 no-files,不是 no-config
severity: minor
blocking: 否,工具印的理由句會講「沒有對應的檢查工具宣告」,可以自己查回來
引句:「`no-config` 是宣告檔的位置或檔名不對。」
依據: repro: repo 已有 `.lumos/lint.json`(只宣告 py),把 Swift 範本存成 `.lumos/lint_project.json`,改一支已提交的 `.swift` 後跑 lint-new
```
這次沒有檢查,是刻意的:這次改動的副檔名沒有對應的檢查工具宣告(狀態 no-files)
```
歸因:有證據的原有漏查(修前文件把「這次沒有檢查」一律說成沒改到 `.swift`,同一案例修前修後都被指錯方向;修後只改對了「完全沒有任何宣告」那一半)

- **同樣結果的其他放法**:`lint-project.json` 只有別的鍵、沒把 `swift` 併進去。
- **另一種放錯**:範本存成 `lint.json` 時回 `not-checked`,結束碼 3,訊息自己講得清楚。
- **失敗場景**:照文件看到 `no-files`,會一直去換要改的檔,而不是檢查宣告檔。
- **建議**:`no-files` 補一句「或宣告檔裡沒有 `swift` 鍵(看冒號後面那句理由)」。

### F4 專案停用 force_try 時,驗法顯示乾淨,看起來像沒接好
severity: minor
blocking: 否,不會讓閘漏抓專案想抓的規則
引句:「挑一支已經提交過、不在測試資料夾的 `.swift` 檔加一個 `try!`」
依據: repro: `.swiftlint.yml` 寫 `disabled_rules: [force_try]` 並提交,照第 3 步加 `let data = try! …` 後跑 lint-new
```
✓ HEAD..c24da0cc… 沒有新增的告警(狀態 clean)
```
歸因:有證據的原有漏查(修前第 3 步同樣固定用 `try!`)

- **失敗場景**:文件說應該看到擋下。停用了這條,或用 `only_rules` 沒列它的專案,接對了也看到乾淨。
- **建議**:改成「加一個在專案根直接跑 `swiftlint` 會報的寫法(預設設定下 `try!` 就是)」。

### F5 共用設定只停用規則時,沒有「只有那一份會抓的寫法」可用
severity: minor
blocking: 否,讀不到時的結果是多擋,看得見
引句:「不管那一份怎麼放,閘讀不到都當場看得出來。」
依據: repro: repo 外的 `shared.yml` 只寫 `disabled_rules: [force_try]`,`.swiftlint.yml` 用相對路徑 `parent_config` 引用,加 `try!` 後分別直接跑與經閘
```
direct: 只報 identifier_name
gate:   [force_try] 與 [identifier_name] 兩條 blocked(共用設定沒被讀到)
```
歸因:有證據的修復回歸(「驗一次就看得出來」是本次新寫的宣稱)

- **問題**:這種共用設定沒打開任何規則,文件要求的第二個寫法不存在。技能文件那句「不管怎麼放…驗一次才算數」也做不到。
- **失敗場景**:使用者照做只看到 `try!` 被擋,當成驗過。之後被共用設定停掉的規則在推送時照擋。
- **建議**:補一句「共用設定只停用規則時反過來驗:加一個它停掉的寫法,閘不該擋」。

### F6 「放在 repo 外面」閘讀不到,對絕對路徑不成立,而且本機驗會通過
severity: minor
blocking: 否,主句已要求「本 repo 提交的一般檔案」,照主句做不會出事
引句:「實測會這樣的有：放在 repo 外面、被 git 忽略」
依據: repro: `parent_config: <repo 外的絕對路徑>/shared.yml`(打開 force_unwrapping),加 `try!` 與強制解包後跑 lint-new
```
擋下:… 帶進了新的問題(4 條新增告警)(狀態 blocked)
  [force_try] [force_unwrapping]×2 [identifier_name]
```
歸因:有證據的原有漏查(修前寫「指到 repo 外面…閘取出來的樹裡沒有它」,同樣沒分絕對路徑)

- **失敗場景**:有人用 `/Users/shared/…` 這類絕對路徑,在自己機器照第 3 步驗過。沒有那份檔的同事推送時,閘安靜少了那些規則(推論自上表「讀不到就略過」,沒有在第二台機器實測)。
- **建議**:寫明「repo 外的絕對路徑在你這台讀得到、驗得過,換一台就沒了,一樣不行」。

### F7 ⑦的字面比對偏緊,合理改寫就紅
severity: minor
blocking: 否,只造成維護摩擦
引句:「"不要提交,跑" in txt.replace」
依據: repro: 在臨時複本分別改寫後跑 `-k t_swift_lint_template_valid`
```
技能文件「不要提交」改「先別提交」            → 12 passed, 1 failed
建議文字「只有那一份會抓」改「只有被引用那份會抓」 → 12 passed, 1 failed
```
歸因:有證據的修復回歸(兩條字面斷言是本次新增或收緊的)

- **同一支測試另一頭偏鬆**:下列改壞全部 13 綠:
  - 刪掉建議文字的「不在測試資料夾」。
  - 刪掉技能文件的 `python3.14 scripts/lumos` 那句。
  - 把 `include_test_paths` 的鍵寫錯。
  - 把 `no-files` 與 `no-config` 的說明對調。
- **建議**:至少把技能文件裡那段 JSON 丟給 `_lint_new_config` 解析,確認鍵有生效。

## 驗過成立
實驗在自造 repo 與 `--shared` 複本,SwiftLint 0.65.1。沒有跑全套,只跑 `-k t_swift_lint_template_valid` 與 `-k swift_lint`(34 passed, 0 failed)。

- **健檢三步與文件三步**:照做能接上。加 `try!` 擋下;沒有改動時回 `no-files`。
- **讀得到與讀不到**:
  - repo 內一般檔案當 `parent_config`:讀得到。
  - 目錄捷徑指到 repo 外:讀不到。
  - `child_config` 指到 repo 外:讀不到。
  - 後兩種用「打開規則的第二個寫法」分得出來。
  - 檔案捷徑、子模組、git 忽略這三種本輪沒有重跑。
- **`python3.14 scripts/lumos` 是推送前那一份**:成立。pre-push 用 `$REPO_ROOT/scripts/lumos` 加找到的 3.14 直譯器。`lumos update` 的實際行為沒有跑(派工禁止),本輪也沒讀它的程式碼驗「更新後就有修正」。
- **`include_test_paths` 寫法**:`{"lint_new": {"include_test_paths": ["swift"]}}` 有效,提交與未提交都生效。`init` 已產生 `config.json`,使用者要併進去而不是整檔覆蓋,文件沒講這點。
- **C# 問題單**:`lumos lint` 0 問題。掛鉤擋 `.cs` 那段沒有另外實跑。
- **圖譜鏡頭**:這次沒附固定席節點。修補差異只改建議字串、測試、文件與一張問題單,沒動判斷函式與閘,沒看到會破壞既有合約的改動。
- **角色鏡頭**:標了 on,但沒附角色卡,照一般審查做。

**修補三問**
1. **原問題的修復效果**:有行為證據。打開規則型的共用設定漏讀時,第二個寫法沒被擋,看得出來。只停用規則型看不出「驗過沒」(F5)。
2. **正常、錯誤與相鄰路徑**:接法本身成立。相鄰的狀態說明(F3)與測試資料夾說明(F2)有錯;守這次修補的測試有缺口(F1)。
3. **新發現在修前、修後**:
   - F1、F2、F5、F7:出在本次新增的文字或斷言,修前不存在。
   - F3、F4、F6:修前就有,修後仍在。

相關檔案:
- `/Users/enzo/harness/lumos-ios-l1/skills/swift-idioms/SKILL.md`
- `/Users/enzo/harness/lumos-ios-l1/scripts/test_lumos.py`
- `/Users/enzo/harness/lumos-ios-l1/scripts/lumos`
- `/Users/enzo/harness/lumos-ios-l1/docs/lumos-toolchain-knowledge/Projects/iOS新增告警接SwiftLint_計劃.md`

自己的臨時目錄 `/tmp/lumos-seat-work/code-iOS新增告警接SwiftLint/正確性-sonnet` 已刪。
