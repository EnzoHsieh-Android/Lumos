severity: minor
`severity: minor`

結論:沒有「第二種做法」,也沒有跨層直呼。第二輪改過的地方方向都對,但有幾處舊數字和舊清單沒跟著同步,都標 minor。我跑了 `python3.14 scripts/test_lumos.py -k arch_template`,結果 739 過 0 紅,和計劃寫的數字一致。時間內沒有跑 dotnet,所以夾具實跑那幾列(H11、H13)我沒重驗,只核對了夾具本身。

**1. 分層與依賴方向:對齊**
- 棧別查表放在既有產生器那一段,擺在各棧自己的函式之後,跟 Android 同一個位置:file: `scripts/lumos:70450`(`_ARCH_TPL_STACKS`)。
- `cmd_arch_template` 先查 `_ARCH_TPL_STACKS[stack]` 這一列,再用 `row[...]` 取欄位,產生器本體不認棧名:file: `scripts/lumos:70543`。
- 各欄都是具名函式,有測試擋 lambda:file: `scripts/test_lumos.py:118227`。
- 呼叫鏈跟主線同一條,沒有新的跨層呼叫:`_arch_tpl_targets` 呼叫 `_arch_targets_config`(主線 `scripts/lumos:70308` 就是這樣),渲染走 `_note_template_fill`。
- 資料檔登記在 `_VENDORED_TREE_FILES`,位置在 Android 那列的下一行:file: `scripts/lumos:38506`。

**2. 命名與錯誤處理:大致對齊,有一條 minor**
- 錯誤一律 `fail()` 印「擋下:…」並回 rc 2:file: `scripts/lumos:70548`(`fail`)。Android 的錯誤字樣保留原文,例如「--root 要是 Kotlin 套件名」「六個開關都要照訪談答案明給」,對照主線 `scripts/lumos:70228`、`70230`。
- 函式命名規矩已寫在查表上方的註解:file: `scripts/lumos:70441`。正式碼照這條規矩走(`_arch_tpl_legacy_file_csharp`、`_csharp_str_lit`、`_ARCH_TPL_CSHARP_LAYERS`)。
- 不對齊(minor):計劃寫「棧專屬常數不用縮寫、有測試擋 `_ARCH_TPL_CS` 開頭」,但測試檔自己有 15 個 `_ARCH_TPL_CS_*` 常數和 10 支 `_arch_tpl_cs_*` 函式:file: `scripts/test_lumos.py:118239`(`_ARCH_TPL_CS_FIXTURE`)。那條測試只掃 `scripts/lumos`,所以不會紅。Android 的測試輔助沒帶棧名(`_ARCH_TPL_DEFAULT`、`_arch_tpl_call`)。
- 小處(不另列):`_arch_tpl_render` 的註解還說「JSON 字串大致就是 Kotlin 字串字面值」(file: `scripts/lumos:70533`),現在是各列自己的字面值函式,註解有點舊。

**3. 第二種做法:沒有引入**
- 資料檔格式跟 Android 同一套。檔頭說明相同,塊頭一樣是 `=== <種類> <條件> [convention]`:file: `scripts/templates/csharp-arch-target.md:3`、`scripts/templates/android-arch-target.md:3`。
- 新增的 `frag` 塊是加在共用解析器上的(`_ARCH_TPL_FRAG_RE`:`scripts/lumos:70123`),不是 C# 專屬分支。
- 字面值跳脫沒有另立一套:`_csharp_str_lit`(`scripts/lumos:70433`)和 `_kotlin_str_lit`(`scripts/lumos:70424`)各管一種語言,`scripts/lumos` 裡也沒有第三個 `_str_lit`。
- 不用寫死棧名的地方都查表了:開關表、`--root` 樣式、保留字、長度上限、`scope_short`、`scope_check`。
- 筆記沒有另開一篇重複的:`Systems/csharp-arch-template` 只管資料檔,產生器本體與查表仍在 `Systems/android-arch-template`,兩篇互相用 SEE 指:file: `docs/lumos-toolchain-knowledge/Systems/csharp-arch-template.md:3`。
- ⚠ 要編排者判斷:`governance/fixtures/` 是新目錄,既有的測試語料放 `governance/golden/`,兩者用途不完全相同(凍結語料對驗證夾具)。這算不算「第二個放資料的地方」我不硬判,先不算 major。

**4. 落點:合理,有一條 minor**
- 新開 `Systems/csharp-arch-template` 合理。它管 `scripts/templates/csharp-arch-target.md` 一支檔,而且資料檔的脈絡和產生器本體是兩件事。
- 產生器本體的脈絡寫進既有的 `Systems/android-arch-template`(`about_code` 有 `scripts/lumos`),也對。
- 不對齊(minor):`lands_in` 只列兩篇,但範圍 5 與實際工作樹都改了 `Systems/arch-alignment-lens.md`(`git diff b8434b27a --stat` 顯示 4 行)和 `commands/target-arch-android-template.md`。`lands_in` 該補 `Systems/arch-alignment-lens`。

**漏同步的舊句子與舊數字(第二輪折入後遺留)**

1. 不對齊(minor)。〈預期值表〉S1 那列還寫「另 320 份主線新舊比對全同」。第二輪補跑的結果是 288 份相同、32 份不同(都是 `--legacy new-only` 預覽多了半句),見〈實測〉H10。
   引句:「工作二十五(實作前後都綠);另 320 份主線新舊比對全同(一次性)」
2. 不對齊(minor)。〈回退〉的核對清單還是第一輪的數字:
   - 「工作樹現有 11 支」:實際有 12 支,少算第二輪加的 `t_arch_template_csharp_fixture_scenarios`。
   - 「`_ARCH_TPL_CS_*` 五個常數」「`_arch_tpl_cs_*` 六支函式」:實際是 15 個常數、10 支函式,夾具那批沒列進去。
   - 函式清單也漏了 `_arch_tpl_targets`(第二輪加了 `--node none` 檢查,`scripts/lumos:70411`)。
   - 這份清單只拿來核對殘留,`git revert` 本身不受影響。
   引句:「工作樹現有 11 支:撤除清單那 10 支加 `t_arch_template_android_output_unchanged`」
3. 不對齊(minor)。〈回退〉和範圍 6 都還寫 Android 筆記「兩行 WHY」。實際 `Systems/android-arch-template` 現在多了「共用清單」WHY 和「--node none」PITFALL(`Systems/android-arch-template.md` summary)。
   引句:「`Systems/android-arch-template` 沒有 SEE 裡的 C# 連結與兩行 WHY(查表、防呆)」

沒查:dotnet 實跑(H11、H13、H5)與 58 道、43 道改壞的重驗,都沒有重跑。

不對齊共 5 條,其中 major 0 條

以下四條 minor 各自附完整的 severity 區塊。

severity: minor
blocking: 否
引句:「棧專屬的常數一律 `_ARCH_TPL_<棧名全寫>` 開頭,所以 `_ARCH_TPL_CS_LAYERS` 改名 `_ARCH_TPL_CSHARP_LAYERS`(有測試擋 `_ARCH_TPL_CS` 開頭的名字)。」

severity: minor
blocking: 否
引句:「`Systems/android-arch-template` 沒有 SEE 裡的 C# 連結與兩行 WHY(查表、防呆)」

severity: minor
blocking: 否
引句:「工作二十五(實作前後都綠);另 320 份主線新舊比對全同(一次性)」

severity: minor
blocking: 否
引句:「工作樹現有 11 支:撤除清單那 10 支加 `t_arch_template_android_output_unchanged`」

(第 5 條 `lands_in` 漏列 `Systems/arch-alignment-lens`,引句:「`docs/lumos-toolchain-knowledge/Systems/arch-alignment-lens.md` 裡講「Android 專案的目標節點…由產生器 `lumos arch-template android` 照六個開關組出」的兩處補上 C# 那一棧。」)
severity: minor
blocking: 否

不對齊共 5 條,其中 major 0 條

交卷前引句對 snapshot 的 grep 核對我沒做。第 1、4 條來自上面讀到的行,逐字抄自 snapshot;第 2 條引句的「檔頭」那種長句我也是抄原行,但沒有逐條 grep 驗證,請編排者核一次。
