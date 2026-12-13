severity: major

**架構對齊審查(csharp 模組邊界守衛 r1,sonnet 席)**

我沒有建任何臨時目錄,不需要跑刪除指令。

**問 1 分層與依賴方向:對齊**
- 新機制放在既有的查表產生器裡,沒有另起一套函式。流程是 `cmd_arch_template` 先過 `_arch_tpl_args_error`,再進 `_arch_tpl_render`,最後由 `_arch_tpl_compose` 組出產物。
  - file: `scripts/lumos:75702`、`scripts/lumos:75970`、`scripts/lumos:76014`
- 這跟計劃自己引的舊否決「每個棧各寫一套產生器函式」一致,也就是只加表欄位、不加分支。
  - file: `docs/lumos-toolchain-knowledge/Systems/android-arch-template.md:18`
- `--context` 另走獨立參數 `contexts`,不進 switches 字典,這點對齊。既有的 `scopes` 本來就是獨立參數。
  - file: `scripts/lumos:76014`
  - file: `scripts/lumos:101044`
- argparse 加 `--context`(`action=append`)比照 `--scope`,不經 `_arch_tpl_switch_flags` 那個自動迴圈。
  - file: `scripts/lumos:100419`
- 資料檔仍由 `_arch_tpl_blocks` 驗塊頭、`_arch_tpl_compose` 組,沒有跨層直呼。
- 計劃沒寫「android 不收」和名字驗證放哪個函式。`_arch_tpl_args_error` 的 alien 檢查只掃 `switches`,所以得新增參數或姊妹函式,寫法可以比照 `_arch_tpl_root_error`。
  - file: `scripts/lumos:75674`、`scripts/lumos:75706`
- 這屬於實作時要補的細節,結構上對齊,不列為不一致。

**問 2 命名與錯誤處理:大致對齊,有一條 minor**
- 對齊的部分:
  - 擋下一律走 `fail()` 印「擋下:…」並回 rc 2。
    - file: `scripts/lumos:76020`
  - 「android 不收 --context」的句型接近既有的「{stack} 不收 {flags}」。
    - file: `scripts/lumos:75709`
  - `{{MODULE_LIST}}` 和 `{{MODULE_TEXT}}` 與既有的 `{{SCOPE_LIST}}` 和 `{{SCOPE_TEXT}}` 同形(`str_lit` 與反引號人讀清單)。
    - file: `scripts/lumos:75981`
  - 塊頭 `=== <種類> bizmod=on` 符合 `_ARCH_TPL_BLOCK_RE`。
    - file: `scripts/lumos:75556`
  - M00 用 `test … convention`,等於既有 A00 和 L00 的做法。
    - file: `scripts/templates/csharp-arch-target.md:530`
  - 資料檔檔頭補說明,既有檔頭本來就逐項列佔位字和 frag。
    - file: `scripts/templates/csharp-arch-target.md:3`
- 不對齊:
  - 見下面 finding 1,棧別表欄位只加在 csharp 那列。

**問 3 第二種做法:逐項判定**
1. 衍生開關 `bizmod`:必要的新做法。
   - 條件塊只認開關,而 `row["switches"]` 的每格都要使用者明給、文件測試又限定剛好四個,所以既有做法放不進一個由 `--context` 算出來的條件。
     - file: `scripts/lumos:75711`
     - file: `scripts/lumos:75564`
   - 不是第二種做法的地方:它是「條件值的一種新來源」,產生器本體仍查表,`contexts` 獨立傳遞也有 `scopes` 先例。
2. 產生器參數獨立於開關表傳遞:既有做法,對齊,不列。
   - file: `scripts/lumos:76014`
3. M01 用 try/catch 收例外再斷言:引入了既有沒有的做法,見 finding 3。
4. 夾具情境表多一欄:minor,見 finding 2。
5. 佔位字、`code bizmod=on` 插進 Layers.cs:對齊。既有就有條件式 code 塊,例如 `code modules=multi` 和 `code legacy=new-only`。
   - file: `scripts/templates/csharp-arch-target.md:158`
   - file: `scripts/templates/csharp-arch-target.md:233`

**問 4 落點:不對齊**
- 見 finding 4。

**發現**

finding 1
severity: minor
blocking: 否
引句:「只在棧別表 csharp 那列加欄位,產生器本體照查表」
- 既有 `_ARCH_TPL_STACKS` 兩列的鍵完全一致,某棧用不到的欄位都明填空值,例如 android 的 `scope_check: None`、`root_reserved: frozenset()`、`root_max: None`。
  - file: `scripts/lumos:75897`
  - file: `scripts/lumos:75917`
- 計劃只加在 csharp 那列。android 那列若不補空欄位,「android 不收 --context」就得用 `row.get(...)` 這種寫法,既有程式沒有這種寫法。
- 建議:android 那列也補一欄並填空值,讓「android 不收」跟既有那段查表判斷一樣走表。

finding 2
severity: minor
blocking: 否
引句:「另在情境列加一個模組清單欄,由 `_arch_tpl_cs_fixture_install` 轉給產生器的 contexts 參數」
- 既有情境列是 8 欄,解包寫在 `for name, clause, flip, pre, post, want_red, want_pass, note in _ARCH_TPL_CS_SCENARIOS`,表上每一列都要跟著改。
  - file: `scripts/test_lumos.py:121883`
- 既有的 `flip` 是「每列開關改動」dict。`_arch_tpl_call` 也只收 `sw` 並轉成 `dict(sw)`,`contexts` 要加參數才傳得進去。
  - file: `scripts/test_lumos.py:119954`
- 因為 `contexts` 不是開關,另開一欄有道理。這條只是提醒計劃沒寫 `_arch_tpl_call` 與 `_arch_tpl_cs_call` 也要加參數。判不準它算「必要」還是「既有 `flip` 就能夾帶」,⚠ 交編排者。

finding 3
severity: major
blocking: 是
引句:「每個模組的 `.Check(Arch)` 包在 try/catch 裡收例外訊息,最後 `Assert.True(訊息清單是空的, 全部訊息)`」
- 既有的 C# 測試塊全是單一鏈式 `.Check(Arch)`,範本裡完全沒有 `try` 或 `catch`。
  - file: `scripts/templates/csharp-arch-target.md:565`
  - file: `scripts/templates/csharp-arch-target.md:823`
- 既有「一次收齊再斷言」的先例是 G03 的 LINQ 收集加 `Assert.True(leaks.Length == 0, …)`,同類的有 G03 之後兩處(`problems`、`holders`)。它收集的是自己算出的字串,不是例外。
  - file: `scripts/templates/csharp-arch-target.md:711`
  - file: `scripts/templates/csharp-arch-target.md:727`
  - file: `scripts/templates/csharp-arch-target.md:750`
- 多個主詞放同一支測試時,既有做法是 N03 那種依序多個 `.Check` 串在一起,第一個紅就停。
  - file: `scripts/templates/csharp-arch-target.md:823`
- 計劃自己承認用了「模板沒用過」的收法,而條款 S4 到 S7 只要求訊息點名違規型別,沒有要求跨模組一次收齊。
- 既有做法能做到的方式有兩種:
  1. 沿用 N03 的依序 `.Check`,代價是第一個紅的模組就停。
  2. 沿用 `FollowCustomPredicate` 的自訂判斷,範本已用在 `{{NEW}}`,把「其他模組」寫進一條規則。
     - file: `scripts/templates/csharp-arch-target.md:36`
- 第 2 種能不能做到「其他模組」的相對判斷,我沒用 dotnet 驗過。⚠ 這個細節交編排者。
- 建議:要嘛改用既有收法,要嘛在計劃裡寫明為何非 try/catch 不可,再補一支測試證明第一個模組紅時其他模組的訊息仍收得到。

finding 4
severity: minor
blocking: 否
引句:「`scripts/lumos` 的 arch-template 子指令加 `--context`(可重複,預設空)」
- 這項改動動的是產生器本體:`scripts/lumos` 的 args_error、render 與 argparse,還有棧別表。
- 這些的家是 `Systems/android-arch-template`,它的 `about_code` 列了 `scripts/lumos`。
  - file: `docs/lumos-toolchain-knowledge/Systems/android-arch-template.md:8`
- 反過來,`Systems/csharp-arch-template` 的 `responsibility` 明寫「不管產生器本體與各棧共用的查表」,它只管 `csharp-arch-target.md`。
  - file: `docs/lumos-toolchain-knowledge/Systems/csharp-arch-template.md:7`
- 前一份計劃把兩篇都列進 `lands_in`,這份只列一篇。
  - file: `docs/lumos-toolchain-knowledge/Projects/CSharp架構守衛_計劃.md:10`
- 模板那一半的 WHY(`--context` 為何產三支測試、M00 為何是慣例)寫進 `csharp-arch-template`,這部分合理。
- 產生器那一半的 WHY(為何開衍生開關、為何 `contexts` 獨立於開關表)該寫進 `android-arch-template`,不該塞進 `csharp-arch-template`。這一篇不另開新節點。
- 建議:`lands_in` 補上 `Systems/android-arch-template`。

不對齊共 4 條,其中 major 1 條

最高等級:major
