severity: minor

## F1 Swift 讓合約測試閘與殺傷力驗證傳 tree=True,但 `_kill_run` 的說明仍寫只有整專案檢查可以傳

severity: minor

blocking: 否(只是說明跟程式矛盾,不改變行為)

引句:「kw = {"tree": True, "keep_re": row["keep_re"]}」

依據: file: `scripts/lumos:35909`

- 既有說明寫 `tree` 「只有整專案檢查命令要……別的呼叫端不要」。
- 新的 `_kill_lang_kw` 讓基準、壞法、合約測試閘三條路在 Swift 時都傳 `tree=True`,那段說明沒有改。
- 下一個讀的人會以為 Swift 這幾處傳錯了。
- 改法:在該段補「以及語言表 `run_tree` 的平台(Swift)」。

## F2 建置資料夾位置用路徑反推,沒用隔離工作樹物件已有的 scratch ⚠

severity: minor

blocking: 否(落點相同、也沿用既有的 `extra_env`,只是取法不同)

引句:「kw["extra_env"] = {_XCT_DD_ENV: os.path.join(os.path.dirname(real), "dd")}」

依據: file: `scripts/lumos:35692`

- 既有做法:隔離樹的上層暫存夾由 `wt.scratch` 給出。C# 跑法與合併快篩都從 `getattr(_iw, "scratch", None)` 傳下去用。
- 新碼改查 `_KILL_WT_LIVE`(原本用途是強制結束時印出路徑),再用 `dirname` 推同一個資料夾。
- `_isolated_worktree` 的目錄佈局一改(樹不再直接放在 scratch 底下),`dd` 就會落到收尾刪不到的地方。
- 計劃寫了理由:不想替 `_run_bound_tests` 加參數。
- 改法:讓登記表一併存 scratch,這裡直接取,不反推。

## F3 Swift 編譯錯誤行的樣式又寫了兩份,計劃說的是共用那段文字

severity: minor

blocking: 否(重複的樣式,目前比對結果沒有出錯)

引句:「_SW_COMPILE_KEEP_RE = r"^[^\n:]+\.swift:\d+:\d+: (?:fatal )?error:"」

依據: file: `scripts/lumos:90244`

- 轉接指令已有 `_XCT_COMPILE_RE`。
- 這次在 `_KILL_COMPILE_RE` 的新分支與 `_SW_COMPILE_KEEP_RE` 各寫一次同樣的後半段。
- 計劃寫「只跟轉接指令共用後半段「:行:欄: error:」那段文字」,程式沒有抽成共用字串。
- Xcode 的輸出格式一變,要改三處;漏改 keep 那份時,長輸出中段的錯誤行會被截掉。
- 改法:抽一個後半段常數,三處都拼它。

## F4 合約測試閘另開一本 `profs` 字典,沒照既有做法放進 `jobs` 那一筆

severity: minor

blocking: 否(結構一致,只是資料放法不同)

引句:「profs = {}   # 去重鍵 → 平台 profile 名(_one 取跑法參數用)」

依據: file: `scripts/lumos:100130`

- 既有做法:C# 的語言表列在建 job 時就查好,放在 `jobs[key]` 的第三格(`_cs_lang_row(_prof)`)。
- Swift 這次另開一本平行字典存 profile 名,到 `_one` 裡才查列,再把回傳的 `keep_re` 濾掉。
- 改法:profile 名或 Swift 的列一起放進 `jobs[key]`。

## F5 lumos-cli-lifecycle 筆記仍寫 init 預告只涵蓋 Kotlin、C#

severity: minor

blocking: 否(筆記措辭過期,照做不會做錯)

引句:「WHY:init 骨架宣告了選擇點涵蓋的語言(Kotlin、C#)就印一行預告」

依據: file: `docs/lumos-toolchain-knowledge/Systems/lumos-cli-lifecycle.md:59`

- `_init_choice_preview` 迴圈跑 `_CHOICE_LANGS`,加了 Swift 列之後,宣告 `swift-xctest` 也會印預告。
- 這次改了這篇筆記,只加一行 SEE,括號裡的語言清單沒更新。
- 改法:括號改成「語言表各列」。

## F6 kotlin規則包 的負責範圍仍寫自檢程式只有兩個語言共用

severity: minor

blocking: 否(筆記措辭過期)

引句:「自檢沿用共用的 `check.py --choice-pack`,Swift 的值由命令列給」

依據: file: `docs/lumos-toolchain-knowledge/Systems/kotlin規則包.md:6`

- `responsibility` 寫「現在 Kotlin 與 C# 兩個語言共用」。
- 新的 `swift-choice/sgconfig.yml` 註解寫三個語言共用,兩邊說法不一。
- 這次只在該篇加 SEE 行。
- 改法:用 `lumos set` 把負責範圍改成三個語言,並註明 Swift 的規則歸 `[[Systems/swift規則包]]`。

## 三問

**1. 分層與依賴方向:大致一致。**
- Swift 走語言表加一列,挑法、換字、自動產生檔、套件清單檔、只跑一份、時限提示都查表欄位。
- `run_env` 留空,避免被認成 C# 的跑法。`_choice_lang_run` 與既有的 `_cs_lang_row` 同形狀(file: `scripts/lumos:36092`)。
- 編不過沿用 Kotlin 那條全域 `_KILL_COMPILE_RE`,`compile_err_re` 不讀。C# 則讀語言表(file: `scripts/lumos:36325`)。
- `_choice_draft_skel` 的 `lang == "swift"` 照既有的 `lang == "csharp"` 寫法(file: `scripts/lumos:106276`)。
- `_KillHooks.note` 認的是轉接指令的輸出標記,不是語言名。
- 規則目錄的佈局與 `sgconfig.yml` 跟 `kotlin-choice/`、`csharp-choice/` 同形(file: `configs/ast-grep/csharp-choice/sgconfig.yml:1`)。
- 不一致處是 F2、F4。

**2. 命名與錯誤處理:一致。**
- `LUMOS_CHOICE_SINCE_SWIFT`、`SW-`/`SA-` 前綴、`hint_exit` 出口句、生效日常數都照 C# 列(file: `scripts/lumos:106633`)。
- 只跑一份的原因走既有的 `info["lines"]` 印出。
- `_INIT_ONBOARD_HINT` 只有 C#(file: `scripts/lumos:46654`),Swift 沒加指路句。沒看到具體的失敗場景,不列為發現。

**3. 第二種做法:沒有到 major 的。**
- `_sw_choice_test_name` 走既有的 `test_extra` 欄。Swift 走訪測試檔仍用 `_cs_choice_test_name`(file: `scripts/lumos:8954`),所以兩處對「Swift 測試檔」的判法不同。計劃與 `規格閘` 筆記寫明了理由,不另列。
- 重複樣式見 F3。

**4. 筆記落點:**
- 新的規則檔、樣本與 `choice-points.md` 都收進 `swift規則包` 的 `about_code` 與「每支檔負責什麼」。
- 沒看到用反引號寫別人家的檔。
- 過期描述見 F5、F6。

派工附帶的「新增殘留」清單顯示算不出來,本席沒有查這一項。

不對齊共 6 條,其中 major 0 條。總結:最嚴重等級 minor,blocking 0 條。
