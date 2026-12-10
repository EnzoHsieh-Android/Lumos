severity: minor

整份設計的結構跟既有做法一致,沒有第二種做法,也沒有跨層直呼。不對齊的有 3 條,都是命名或寫法上的小差異。

我沒有建過任何臨時目錄,所以沒有東西要刪。

## 問 1 分層與依賴方向:對齊

- 查表結構沿用既有寫法。`_ARCH_TPL_STACKS` 是模組層級的「每棧一列」字典,同類做法本來就有。
  - file: `scripts/lumos:6275`(`SYMBOL_PROFILES`)
  - file: `scripts/lumos:6369`(`TEST_PROFILES`)
  - file: `scripts/lumos:43548`(`_STACK_QUESTION_SPECS`)
- 依賴方向沒變。`cmd_arch_template` 串流程,依序是 `_arch_tpl_args_error`、`_arch_tpl_scopes`、`_arch_tpl_stack_mismatch`、`_arch_tpl_targets`、`_arch_tpl_legacy`、`_arch_tpl_render`、`_arch_tpl_print_preview`。這跟主線的順序同形。
  - file: `scripts/lumos:70450`
  - file: `scripts/lumos:70348`(主線版本)
- 產生器本體(blocks、compose、args_error、print_preview)裡沒有寫死 "android" 或 "csharp",棧別細節都在表裡。
  - file: `scripts/lumos:70223`
  - file: `scripts/lumos:70374`
- 隨工具裝進消費專案的檔,登記方式跟 Android 那支一樣,都加在清單裡。
  - file: `scripts/lumos:38481`
- 字串字面值另寫一支 `_csharp_str_lit`,對應既有的 `_kotlin_str_lit`。這是每個語言一支的既有寫法,不是另立一套。
  - file: `scripts/lumos:70364`
  - file: `scripts/lumos:70355`

## 問 2 命名與錯誤處理:大致對齊,有兩條小差異

- 錯誤處理對齊。拒絕一律走 `fail()`,印「擋下:…」到 stderr、回 rc 2。Android 原有的錯誤字樣保留原文。
  - file: `scripts/lumos:70450`
  - file: `scripts/lumos:70222`
- 輸出文字對齊:四段預覽、存放說明、`--print` 都沿用原本的寫法。
  - file: `scripts/lumos:70328`

不對齊 1:同一張表裡,兩個棧的同類欄位寫法不同。
- Android 的收檔函式沒有棧別字尾,叫 `_arch_tpl_legacy_file`;C# 的叫 `_arch_tpl_legacy_file_csharp`。
- Android 的 `test_where` 呼叫具名函式 `_arch_tpl_test_path`;C# 的把一長串說明直接寫在 lambda 裡。
- file: `scripts/lumos:70305`
- file: `scripts/lumos:70312`
- file: `scripts/lumos:70217`
- file: `scripts/lumos:70374`

severity: minor
blocking: 否
引句:「`_ARCH_TPL_CSHARP`、`_ARCH_TPL_CS_CONVENTIONS`、`_arch_tpl_legacy_file_csharp`」

不對齊 2:`--modules` 在 csharp 只收一個選項(multi),但四個開關仍要全部明給。
- 現有的 Android 開關每個都至少有兩個選項。
- 這使 `_arch_tpl_args_error` 多出一道「選項要在該棧開關表裡」的檢查,是原本沒有的路徑。
- 計劃已列為要人裁第 14、15 項,也講了理由(日後補 single 時既有指令不用改),所以只算寫法差異。
- file: `scripts/lumos:70279`(csharp 那列的 `"modules": ("multi",)`)
- file: `scripts/lumos:70239`(新檢查)
- file: `scripts/lumos:70117`(主線 `_ARCH_TPL_SWITCHES`,選項都是兩個)

severity: minor
blocking: 否
引句:「開關留著、四個都要明給:節點與測試檔開頭的開關註記照樣寫 `modules=multi`」

## 問 3 第二種做法:沒有另立一套,有兩處新增和一處值得提

- 資料檔格式沿用同一套。`=== <種類> <條件>` 的塊頭、`{{佔位字}}` 的一次掃描、開關表驗證都共用同一份解析。新增的 `frag` 塊是在原格式上多一種塊,不是另一種格式。
  - file: `scripts/lumos:70125`(`_arch_tpl_blocks`)
  - file: `scripts/lumos:70159`(`_arch_tpl_compose`)
  - file: `scripts/templates/csharp-arch-target.md:18`
- 參數檢查沒有另寫,同一支 `_arch_tpl_args_error` 改成查表,沒有給 csharp 寫一份專用的。
- 每個開關組合不各放一份範本,這點跟 Android 筆記裡已否決的做法一致。
  - file: `docs/lumos-toolchain-knowledge/Systems/android-arch-template.md` 第 3 條 WHY(不選:每個開關組合各放一份範本)
- 新增的兩處,都已講明理由,不算第二種做法:
  - `--print test` 輸出多支檔,用 `// ── 檔案:<路徑> ──` 標頭分開。Android 是單檔。
  - `frag` 取代 Android 那種「同名測試兩版、條件互斥」的複製式寫法。Android 筆記只寫了條件互斥,沒寫過 frag,C# 這裡是新增。

不對齊 3:硬套防呆另寫了一套「這是不是某棧的程式檔」的判法,只看副檔名。
- 同一個產生器裡,舊檔清單收檔用的是 `_arch_code_file`。
- 計劃有講為什麼不用 `_arch_code_file`,這部分站得住。
- 但沒講為什麼不重用既有的副檔名常數。`(".kt", ".java")` 在 `_RG_SRC_EXTS` 與 `_TG_SRC_EXTS` 已各有一份,這次又在 android 那列放第三份。三份之後只改一邊會漂。
- 這跟既有「各自放一份常數」的做法同型,所以只列 minor。
- file: `scripts/lumos:70250`(`_arch_tpl_stack_mismatch`)
- file: `scripts/lumos:57500`
- file: `scripts/lumos:58289`
- file: `scripts/lumos:70274`(android 列的 `exts`)

severity: minor
blocking: 否
引句:「每棧在 `_ARCH_TPL_STACKS` 登記自己的原始碼副檔名」

## 問 4 落點:合理,有一點要編排者看

- 新開 `Systems/csharp-arch-template` 合理。新資料檔 `scripts/templates/csharp-arch-target.md` 需要自己的家(每支程式檔要有一篇管它的節點)。
  - android 那篇的 `about_code` 只列 Android 資料檔與 `scripts/lumos`。
  - file: `docs/lumos-toolchain-knowledge/Systems/android-arch-template.md`
- 產生器共用部分(按棧別查表、硬套防呆)寫進既有的 `Systems/android-arch-template`,也合理。
  - 這篇已有 `about_code: scripts/lumos`,掛 0 份計劃、管 2 支檔,責任範圍有寫。
  - 它的 `responsibility` 與 WHY 已在工作樹更新。
  - 另開一篇會把同一支 `scripts/lumos` 的家拆兩半,比較糟。
- ⚠ 交編排者:各棧共用的產生器脈絡放在名字叫 android 的節點裡,日後第三個棧來時,讀者要靠 `responsibility` 那句才知道共用部分在這篇。
  - 專案沒有「共用產生器」的既有節點可對,所以不硬判。
  - 要不要把共用部分另抽一篇,或把這篇改名,由編排者裁。

不對齊共 3 條,其中 major 0 條
