severity: minor

派工詞給的鎖檔 `…f2c5.json.warming` 在我開工時就不存在,所以沒有鎖要處理。

實驗都在 d9f43b1f 的副本上做,改壞只動 `scripts/lumos`,沒碰 repo。

## T1 CRLF 測試擋不到寫檔端的 `newline=""`,在 POSIX 上是等價變體
severity: minor
blocking: 否
file: `scripts/lumos`(`_KillCompileCore.apply_compile` 的寫檔與還原兩處 `open(t, "w", encoding="utf-8", newline="")`)

- **失敗場景**:把兩處寫檔的 `newline=""` 拿掉,`t_choice_infect_crlf_apply` 仍全綠(3 passed)。
- **原因**:macOS 與 Linux 寫檔不做換行轉換,所以這兩處只在 Windows 才有差。repo 有 `get.ps1`,但本機和 CI 都沒有 Windows。
- **影響**:PITFALL 與 `_choice_file_text` 的註解都寫「讀寫都保留原換行」,寫端這半句沒有測試守。
- **建議**:寫端沒有測試守,就在計劃 S15 或 PITFALL 註明寫端只在 Windows 才有差、本機驗不到。
- **歸因**:未判定,這是新增測試的覆蓋邊界,修前也不存在對應測試。

引句:「讀寫目標檔與還原比對(_choice_file_text)都用 newline="" 保留原換行」

## 已驗主張(每條都是在副本上改壞一次,看指名的測試會不會紅)

| 改壞 | 結果 |
|---|---|
| 節點跨行判斷只留 `ns < 0` | `t_choice_infect_node_multiline` 紅(節點跨行 → 節點不是運算式) |
| 節點跨行判斷只留 `ne > len(old)` | 兩條都綠:`ns<0` 在這條路徑沒有任何案例,見下 |
| 拿掉 `_apply` 第一個 `got is None` 防護 | `t_choice_infect_apply_out_of_time` 紅(回 `{}`) |
| 拿掉重編後的 `got2 is None` 防護 | 同一支測試第二條紅 |
| 只拿掉一側的 `_CHOICE_TESTS_UNKNOWN` 判斷 | `t_choice_infect_unknown_tests_stale` 全綠 |
| 兩側的不明標記判斷都拿掉 | 「兩邊都帶」那條紅 |
| `if cmd and … layer == 4` 拿掉 `cmd and` | `t_choice_infect_layer_redo_no_l4` 紅(兩句都漏進材料) |
| `_kotlin_str_lit` 用單純 `.replace("\\f", …)` | `C:\foo` 對照紅 |
| `_kotlin_str_lit` 完全不換 `\f` | 換頁與對照兩條紅 |
| `_choice_file_text` 還原成預設換行 | `t_choice_infect_crlf_apply` 紅(還原後內容與原版不同) |
| 讀原文那處不保留換行 | 紅(兩項全記成跟其他觀測重疊) |
| 拿掉 S7 的 `new_sha` 比對 | `t_choice_infect_hint_lines` 的 S7 新增那條紅 |
| 拿掉 `break`、`continue` | S3 兩條紅;只拿掉 `continue` 則 continue 那條紅 |
| 建議邊界值拿掉 N-1 | S2 `count = 4` 紅 |
| 把「嫌疑太多」那一支改成永遠不成立 | `t_choice_infect_too_many_suspects` 與 S5 都紅 |
| 材料路徑讓「還沒觀測」帶補法指令 | `t_choice_layer_template` 與 `t_choice_infect_hint_lines` 紅 |
| 材料路徑讓「觀測過期」帶重跑指令 | 只有 `t_choice_infect_hint_lines` 紅,`t_choice_layer_template` 綠 |

- **只拿掉一側不明標記判斷全綠,不是缺口**:`_choice_infect_line` 原本就有 `ev.get("tests_sha") != tests_sha`。只有一邊帶標記時兩個字串必然不等,本來就判過期。真正要靠不明標記判斷的只有「兩邊都帶且相等」,而這條會紅。
- **`ns < 0` 沒有案例**:只拿掉 `ne > len(old)` 時,`t_choice_infect_node_multiline` 與 `t_choice_infect_eligible` 都綠。我沒有量到哪種輸入會讓 `ns` 為負,所以不構成具體失敗場景,不標 finding。
- **「觀測過期不帶指令」只被一支測試守**:S7 計劃列寫「不帶指令」,這條由 `t_choice_infect_hint_lines` 守住,`t_choice_infect_layer_redo_no_l4` 本身只斷言第 4 層那句沒漏。守衛有效,不是缺口。

## 測試品質
- `t_choice_infect_expr_contract` 斷言的是輸出字串的形狀,屬 CLAUDE.md 第 7 條「有目的的結構測試」。它的 expected 是人工寫死的字面值,不是呼叫被測函式產生的,所以判準獨立。本機沒有 Kotlin 編譯器,S10 另有人工驗收,這支只能守形狀。
- 這輪新增與修改的測試,expected 都是寫死的字面值,輸入是照真實形狀造的(CRLF 檔改寫成 `\r\n` 再提交、跨行 `a &&\n b`、550 秒與 140 秒時窗),我沒看到拿被測函式算 expected 的。
- 計劃新增的預期值列:S2、S3 的三列、S5、S6、S7 的三列、S10、S15,都對得到上述斷言。

## 合約與圖譜一致
- 新增的 3 條 PITFALL 都有 `[出處:]`、`[根因:]`、`[test:]`,格式符合前綴表。
- 三條的敘述與程式一致:`apply_compile` 回 None 先判、`newline=""` 讀寫、`cmd=False` 不接第 4 層那句並認不明標記。
- 計劃的 `unobserved` 原因表與 `_CHOICE_INFECT_WHY` 一致:「節點跨行」歸資格類,「嫌疑太多」歸時間與環境類。
- 計劃 ③ 寫「`node_s` 為負或 `node_e` 超過 `old` 長度」,與程式的 `ns < 0 or ne > len(old)` 一致。

## 修補鏡頭三問
1. **原問題修好了嗎**:修補前 `t_choice_infect_apply_out_of_time` 的第一條只在第一個防護存在時為綠,拿掉就紅。其餘問題各有對應的改壞翻紅,見上表。
2. **修補處的相鄰路徑仍成立嗎**:`choice_infect_eligible` 22 項綠、`choice_infect_compile` 6 項綠、`choice_layer_template` 14 項綠。都是跑 d9f43b1f 的原版,修前版本沒另跑。
3. **新發現在修前修後各是什麼**:T1 沒跑修前版(修前沒有 CRLF 測試),歸因未判定。

未驗範圍:沒跑不帶 `-k` 的全套;沒驗 Windows 行為;沒驗 Kotlin 實際編譯(本機沒有編譯器)。

最嚴重 severity:minor;blocking 共 0 條
