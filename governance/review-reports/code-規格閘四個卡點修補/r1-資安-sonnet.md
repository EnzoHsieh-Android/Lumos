severity: clean

這次 patch 沒有可被利用的洞。我沒有執行任何程式。鎖檔 `…2e2.json.warming` 不存在,不需處理。

## 已看的三類

**① 提示注入:已看,無。** 新增的說明文字(`_ABOUT_CODE_SPEC_FIRST_HINT`、`_STUB_VALUE_HINT`、規格閘多出的兩行補法)都是固定字串。new 的重下指令只回顯使用者自己在指令列給的節點名、`--code` 與 `--responsibility`,而且是用 `shlex.quote` 逐項引號後才印。這幾個值都出自同一個使用者或 AI 之手,沒有跨信任邊界。治理事件的 detail 含條款名(`'、'.join(greens)[:300]`),來源是使用者自己的計劃筆記,截到 300 字,寫進本機治理帳。外來文字不會進到派工詞或 hook 附加段。

**② 讀寫與執行越界:已看,無。**
- `_about_code_path_kind` 的路徑檢查順序沒變:先擋絕對路徑,再 `resolve()` 後比對 repo 根,最後擋圖譜資料夾。這次只是多回一個理由代碼,擋下的條件沒放寬。
- `missing` 分支一律回 rc2,沒有檔案被寫入。
- 治理事件走既有的 `_gate_event_or_warn`,寫入失敗不改判定。
- 沒有新增 shell 執行、下載來源或密鑰。
- 手冊兩個檔只加了文字。

**③ 非刻意、一步就能繞過的守衛:已看,無。**
- 找不到的 `--code` 照擋(rc2),不會因為多了提示而放行。
- `kind=="missing"` 只在 append 的系統節點上多印提示,不改回傳值。
- 實作後才跑的規格閘仍 `return 1`,只多了一筆記帳。
- 新增的 `import shlex` 是函式內匯入,沒有放寬任何條件。

## 這份 patch 改到的檔,逐一看過
- `scripts/lumos`
- `scripts/test_lumos.py`(只看到測試新增)
- `skills/lumos-design-loop/SKILL.md`
- `skills/lumos-design-loop/templates.md`
- `docs/lumos-toolchain-knowledge/Issues/先寫規格時建不了管將新增檔的系統節點.md`
- `docs/lumos-toolchain-knowledge/Issues/規格閘先紅證據的補跑說明太繞.md`
- `docs/lumos-toolchain-knowledge/Issues/規格閘判不到演算法密集的計劃.md`
- `docs/lumos-toolchain-knowledge/Issues/風險低的計劃不收預期值表簽核.md`
- `docs/lumos-toolchain-knowledge/Projects/規格閘四個卡點修補_計劃.md`
- `docs/lumos-toolchain-knowledge/Systems/design-loop.md`
- `docs/lumos-toolchain-knowledge/Systems/lumos-cli-write.md`
- `docs/lumos-toolchain-knowledge/Systems/規格閘.md`

以上筆記檔都是純文字改動,沒有可執行內容。

最嚴重 severity:clean;blocking 共 0 條
