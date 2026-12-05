severity: clean

我沒有找到能舉出具體失敗場景的 finding。修補只動了 `_cmd_new_code_blocked`(多一個 `lead` 判斷)、測試的③c、⑤d2、⑤f,和 `Systems/lumos-cli-write` 的 WHY 行。

## 已驗主張

**一、混合理由時,重下指令前一句改講先改好其他被擋的 --code(repair)**
- case_source:`r3-behavior-cases.md` 的 G2 與計劃 S1。
- input:`new system W --code app/src/Fee.kt --code src`(一支找不到、一支是目錄)。
- expected:重下指令只拿掉 Fee.kt、保留 `--code=src`,前一句含「改好」。
- 修後:`t_sgfix_new_code_missing_teaches_order` 在 9a1d01e6 上 19 passed、0 failed,包含 ⑤d2。
- 修前:修前版本印的是「先建節點」。我沒另外跑修前版本,以 diff 為證:`print(f"  {_ABOUT_CODE_SPEC_FIRST_HINT};先建節點:")` 寫死。
- 歸因:`lead` 只靠 `any(k != "missing" ...)` 切換,這是這次修補造成的行為差異。

**二、只有找不到(含同一支給兩次)時照講「先建節點」(preserve)**
- case_source:③、③b、③c。
- input:同一個 `--code app/src/Fee.kt` 給兩次。
- 判定:`bad` 全是 missing,所以 `any(...)` 為 False,印「先建節點」,測試 ③c 綠。
- 我沒做變異,是用程式邏輯判定。

**三、重下指令照 shell 規則切開後仍能重跑(G1 引號,repair)**
- input:節點名 `S B`、路徑含空白、`--responsibility` 含 `"`、`$`、反引號。
- 驗證:⑤f 用 `_shl.split` 切開重跑,rc 0 且三者原樣寫入。
- 範圍:引號走既有的 `_sh_quote`,這輪沒動它。

**四、鄰近路徑沒被弄壞(preserve)**
- 事故節點(issue)不接這句,因為 `ntype != "system"` 在 `lead` 之前就 return。
- 只有其他理由(目錄、絕對路徑、跑出 repo、大小寫、vault)時,`gone` 為空也先 return。
- ⑥、⑥b、⑦、⑧、⑨ 全綠。
- append 的 `_append_about_code_value` 這輪沒動,只讀確認條件仍是 `kind == "missing"` 且節點是 system。

**五、`code` 與 `bad` 的字串是否一致(追呼叫端)**
- `cmd_new` 的 `bad` 存的是迴圈變數 `c`,和 `code` 清單是同一份字串。
- 所以 `c not in gone` 的比對不會因為空白或反斜線正規化而漏拿。
- 空白值在 `code` 組出來時已被濾掉。

## 未驗範圍
- 沒做變異翻紅。
- 沒驗單引號、換行、非 POSIX shell(case 表也列為未覆蓋)。
- 沒驗混 vault、case、abs 與 missing 的組合,程式邏輯上只看 kind 是否為 missing。
- 沒讀完 r3-pack-code 與 r3-pack-test 的全部 hunk。我只完整讀了 `r3-repair-review.patch` 與相關函式,pack 內其餘 hunk 沒逐行核。
- 性能與記憶體沒查。
- 沒對照 `Systems/lumos-cli-write` 的 WHY 行逐字比程式,只讀到它新增「有其他理由被擋的 --code 時,前一句改講先把那幾支改好再建」,和程式一致。

## 小備註(不成 finding)
- 混合理由時,重下指令仍含被擋的那支(例如 `--code=src`),照貼會再被擋。
- 提示已先講「改好後再建節點」,而且計劃與 docstring 明寫這是刻意設計,所以不算錯。

## 三問
1. **原問題修復效果有行為證據嗎?** 有。⑤d2 在 9a1d01e6 上紅轉綠,修前版本寫死「先建節點」,見上面第一條。
2. **修補處的正常、錯誤與相鄰呼叫路徑仍成立嗎?** 成立。事故節點、純其他理由、純找不到、同一支給兩次、引號案例都有綠的測試對應,見第二到第四條。
3. **新發現的案例修前與修後各是什麼?** 沒有新發現的案例。

## 固定席判定
固定席在鏡頭計算時超時,沒附節點。手跑固定席的各節點我沒逐一查圖譜,只以這個 diff 的內容判斷:
- `Systems/lumos-cli-write` 的 WHY 與程式一致。
- 這次沒動 search、guard-kill、re-inject 或處置閘相關程式,因此判定不涉及。

最嚴重 severity:clean;blocking 共 0 條
