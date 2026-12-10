severity: minor

整體:設計的結構跟 Android 產生器一致,我沒找到 major(第二種做法或跨層直呼)。有兩條 minor 的命名與寫法不一致,另有一個 ⚠ 交編排者。

## 1. 分層與依賴方向:對齊

- **查表與呼叫方向**:`cmd_arch_template`、`_arch_tpl_args_error`、`_arch_tpl_render` 都先查 `_ARCH_TPL_STACKS` 再往下走。這跟主線的 Android 寫法同方向,只是把寫死的棧別改成查表。file: `scripts/lumos:70438`、`scripts/lumos:70526`
- **新增函式的位置**:`_arch_tpl_root_error`、`_arch_tpl_stack_mismatch`、`_arch_tpl_layers_csharp`、`_arch_tpl_scope_fit` 都放在原本 `_arch_tpl_*` 那一段,依賴方向照舊(args_error 呼叫 root_error;cmd 先呼叫 scopes、再呼叫 scope_fit、再呼叫 targets)。沒有跨層直呼。file: `scripts/lumos:70227`、`scripts/lumos:70281`、`scripts/lumos:70304`、`scripts/lumos:70325`
- **宣告回讀**:C# 仍走 `_arch_tpl_targets` 再呼叫 `_arch_targets_config`,沒有另寫一套。file: `scripts/lumos:70407`
- **隨工具裝進消費專案**:C# 資料檔登記在 `_VENDORED_TREE_FILES`,跟 Android 資料檔同一張表。file: `scripts/lumos:38507`(Android 在 `scripts/lumos:38506`)
- **字串字面值**:`_csharp_str_lit` 與既有 `_kotlin_str_lit` 並列,各棧一支,掛在表的 `str_lit` 欄,沒有另立一套跳脫機制。file: `scripts/lumos:70416`、`scripts/lumos:70425`

## 2. 命名與錯誤處理:大致對齊,有兩條 minor

- **錯誤回傳**:新檢查都回「原因字串或 None」,由 `cmd_arch_template` 的 `fail()` 印「擋下:…」並回 rc 2,跟主線一致。file: `scripts/lumos:70253`、`scripts/lumos:70526`
- **輸出文字**:都是中文單句加冒號列舉,跟既有訊息同款。

**不對齊 A:棧名後綴的規矩跟實際命名對不上**
- 表上方註解與計劃範圍 1 都寫「新棧的同類函式一律帶棧名字尾」,但 `_csharp_str_lit` 是前綴(沿用 `_kotlin_str_lit` 的前綴寫法)。
- 常數也混用 `_ARCH_TPL_CSHARP` 與 `_ARCH_TPL_CS_LAYERS` 兩種縮寫。
- 結構沒錯,只是規矩寫得比實際寬。接手的人照「一律字尾」找會找不到這支。
- file: `scripts/lumos:70434`(表上方註解);`scripts/lumos:70425`(`_csharp_str_lit`)
- 引句:「新棧的同類函式帶棧名字尾」
severity: minor
- blocking: 否

**不對齊 B:Android 的「只有一段的範圍」文字存了兩份**
- `_arch_tpl_scope_error` 的預設參數寫死 Android 那句「一段的範圍太寬,寫到模組或套件那層」,Android 那一列的 `scope_short` 也有同一句。
- 唯一呼叫端 `_arch_tpl_scopes` 一律傳入 `short_hint`,所以預設值用不到。日後只改表那一份,預設值就成了過期的舊句子。
- file: `scripts/lumos:70195`(預設參數)、`scripts/lumos:70331`、`scripts/lumos:70542`(傳入的地方)
- 引句:「只有一段的範圍怎麼說、這個棧自己的範圍檢查」
severity: minor
- blocking: 否

## 3. 第二種做法:沒有 major

- **資料檔格式**:C# 資料檔沿用 Android 的 `=== <種類> <條件> [convention]` 塊格式,測試樣式與 `convention` 塊也一樣,沒有另立格式。file: `scripts/templates/csharp-arch-target.md:5`、`scripts/templates/android-arch-target.md:13`
- **frag 塊**:這是新的塊種類。Android 資料檔 0 個 frag,靠「同名測試條件互斥、各寫一版」換寫法。
  - C# 用 frag 的理由是規則式只差一段字,不必為兩種舊檔模式整條各複製一份。
  - 這個理由跟 `Systems/android-arch-template` 既有 WHY(不選「每個開關組合各放一份範本」)同向,並且寫進了該筆記。
  - 判為對齊。計劃自己也要求 frag 兩道限制(只收大寫名字、內文不放佔位字)由產生器拒絕。
- **查表放得下的沒有寫死**:棧名、副檔名、保留字、層檢查都放進表欄,核心沒有 `if stack == "csharp"`。主線寫死的 `stack != "android"` 已拿掉。
- **副檔名常數**:不重用 `_RG_SRC_EXTS` 與 `_TG_SRC_EXTS`,計劃寫了理由(兩邊判準會各自變動)。

## 4. 落點:⚠ 一項交編排者,不硬判

- **新開 `Systems/csharp-arch-template`**:合理。它管 `scripts/templates/csharp-arch-target.md` 一支檔,對應 Android 那篇管 Android 資料檔的分法。落點現況也顯示會談目錄還沒有這篇。
- **⚠ 各棧共用的產生器脈絡(查表、硬套防呆)放在名字叫 android 的那篇**
  - `android-arch-template` 的 `about_code` 現在列了 `scripts/lumos`,脈絡卻是各棧共用的。
  - 作者已把這點列為計劃「要人裁」第 19 項,也寫了不動的理由(拆開會把 `scripts/lumos` 的家拆成兩半),並用 `responsibility` 講明共用部分在那裡。
  - 既有沒有現成的「共用產生器」筆記可對照,這是專案裡沒有既有做法可對的情況,所以我不判 major。
  - file: `docs/lumos-toolchain-knowledge/Systems/android-arch-template.md:6`
  - 引句:「各棧共用的產生器脈絡放在名字叫 android 的那篇筆記裡」
severity: minor
  - blocking: 否

不對齊共 3 條,其中 major 0 條。

我已刪除自己建的暫存檔(`/tmp/lumos-seat-work/CSharp架構守衛/架構對齊-sonnet` 與一份誤放在上層的 `main-lumos.py`)。
