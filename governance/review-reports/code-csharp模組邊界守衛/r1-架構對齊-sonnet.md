severity: minor

審查範圍:r1-snapshot.patch 的程式部分(scripts/lumos、csharp-arch-target.md、test_lumos.py、採用文件)。三問都沒有 major。共 4 條 minor,都是結構對、只是寫法跟鄰居不完全一樣。

## 問 1 分層與依賴方向:大致對齊

- 沒有繞過既有入口。
  - 判錯放在 `_arch_tpl_args_error` 新增的 `contexts` 參數,另拆 `_arch_tpl_context_error`。這跟 `_arch_tpl_root_error` 的拆法一致。對照 file: `scripts/lumos:75675`。
  - 「這個棧收不收 --context」查的是 `row["derived"]`,不是比棧名,對得上「產生器本體不認棧名,只查那張表」。對照 file: `scripts/lumos:75553`。
  - 兩個新常數放在 `_ARCH_TPL_CSHARP_LAYERS` 旁邊,棧別表兩列都補了同樣的兩欄,鍵一致。
  - 分派端把 `contexts` 傳給 `cmd_arch_template`,沒有塞進 switches 字典,跟 `--scope` 的做法一致。
  - 測試經由 `_arch_tpl_cs_call` 再到 `_arch_tpl_call`,沒有直呼產生器。
- 唯一的偏離是下面的不對齊 1:衍生開關的「值怎麼算」寫死在 render 與 cmd 裡。

## 問 2 命名與錯誤處理:對齊

- 常數都以 `_ARCH_TPL_CSHARP` 開頭;`_ARCH_TPL_CSHARP_CONTEXT_RESERVED` 通過 `dir(m)` 掃描那條規矩。
- 測試輔助維持 `_arch_tpl_cs_*`(`_arch_tpl_cs_strip_bizmod`、`_arch_tpl_cs_block_body`、`_arch_tpl_cs_pattern_fun`)。測試檔裡的常數用 `_ARCH_TPL_CS_*`,跟既有的 `_ARCH_TPL_CS_BASELINE` 一致,那條規矩只管 lumos 本體。
- 拒絕一律走 `cmd_arch_template` 內的 `fail()`,印「擋下:…」並回 rc 2。訊息用 `{name!r}`,跟 `--root` 的 `{root_pkg!r}` 同一種寫法。
- 命名與錯誤處理的偏離只有下面的不對齊 2 與 3。

## 問 3 第二種做法:沒有

- 塊頭條件仍是同一套 `=== <種類> <條件>`,`bizmod=on` 走既有的 `_arch_tpl_blocks` 驗證。
- 佔位字 `{{MODULE_LIST}}`、`{{MODULE_TEXT}}` 照 `{{SCOPE_LIST}}`、`{{SCOPE_TEXT}}` 的形狀。
- 防空轉用既有的 `test … convention` 塊頭。M00 比照 A00,用 `GetObjects(Arch).Any()`。
- 規則寫法沿用 `ResideInNamespaceMatching`、`(\.|$)` 收尾、`{{NEW}}`、`.WithoutRequiringPositiveResults()`、`NotDependOnAny`。
- M01 用 `foreach` 逐模組各跑一次 `.Check(Arch)`。N03 是把四條展開寫,這裡模組數不固定所以用迴圈。語意相同,而且註解已寫「同 N03」,不算第二種做法。

## 不對齊清單

1. 衍生開關的值寫死在通用函式裡,表只存選項。
   - `_arch_tpl_render` 與 `cmd_arch_template` 直接寫了 `bizmod` 這個名字和 `"業務模組="` 這段字樣。「有給 contexts 就是 on」的規則不在 `derived` 表裡。
   - 目前只有一個衍生開關,不會出錯。但再加第二個衍生開關時,通用函式要再補一段。
   - 引句:「switches = {**switches, "bizmod": "on" if contexts else "off"}」
   - file: `scripts/lumos:75553`
severity: minor
   - blocking: 否

2. 單段識別字的正規式放在全域,沒放進棧別表那一列。
   - `_ARCH_TPL_CONTEXT_RE` 是模組層級常數,註解寫「各棧共用」。鄰居 `--root` 的正規式是每個棧各自放在 `row["root_re"]`。
   - 保留字的做法則有跟鄰居對齊:沿用 `row["root_reserved"]`。
   - 引句:「_ARCH_TPL_CONTEXT_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")」
   - file: `scripts/lumos:75675`
severity: minor
   - blocking: 否

3. 測試的慣例表沒有擴充,另開了一個常數,規則數表也是新開的。
   - 計劃寫「`_ARCH_TPL_CS_CONVENTIONS` 補 M00」,實作改成另開 `_ARCH_TPL_CS_MODULE_CONVENTION`,只在新測試裡用 `|` 合併。
   - 既有測試讀 `_ARCH_TPL_CS_CONVENTIONS[sw["legacy"]]`,不會看到 M00。慣例測試名因此散在兩處。
   - 新增的 `_ARCH_TPL_CS_RULES` 另存一份規則數 25、22、18、16。既有測試是在函式內用條件式算同一組數字。
   - 引句:「conv = _ARCH_TPL_CS_CONVENTIONS[legacy] | {_ARCH_TPL_CS_MODULE_CONVENTION}」
   - file: `scripts/test_lumos.py:120595`(既有 `_ARCH_TPL_CS_CONVENTIONS`),規則數對照 `scripts/test_lumos.py:120895`
severity: minor
   - blocking: 否

4. 測試傳遞 `contexts` 的方式跟鄰居不同。
   - `_arch_tpl_call` 用 `**({"contexts": tuple(contexts)} if contexts else {})` 條件式展開,鄰居是 `section=section` 這種直接傳。
   - 夾具情境表把 `contexts` 塞進「開關改動」那個 dict,再由 `_arch_tpl_cs_fixture_install` 用 `pop` 取出。結果「開關 dict」裡混了一個不是開關的鍵。計劃雖然寫明了這樣做,但跟 `--context` 刻意不進 switches 的原則是兩套講法。
   - 引句:「rc = m.cmd_arch_template(stack, root, list(scopes), dict(sw), node=node, section=section, **({"contexts": tuple(contexts)} if contexts else {}))」
   - file: `scripts/test_lumos.py:119962`
severity: minor
   - blocking: 否

沒有標 ⚠ 的項目:鄰居本身一致,沒有「無既有做法可對」的情況。

不對齊共 4 條,其中 major 0 條

最高等級:minor
