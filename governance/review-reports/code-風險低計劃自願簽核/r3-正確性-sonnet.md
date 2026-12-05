severity: minor

審查範圍:修補前 9bc83d60 對修補後 aaaa08bc,以及整份 r3-snapshot.patch 的 scripts/lumos 與測試 hunk。文件 hunk 只對照程式行為,沒發現照做會出錯的不一致。

### F1 規格閘自願簽那一行的壞帳行防護沒有測試守
severity: minor
blocking: 否
引句:「mine = [e for e in evs if e.get("kind") == "expected-signed" and isinstance(e.get("plan"), str) and nfc(e["plan"]) == nfc(rel)]」
file: `scripts/lumos:16832`
1. 輸入:治理帳有一行 `{"gate":"signoff","kind":"expected-signed","plan":5,"table_sha":"x"}`。規格閘走到 `_spec_gate_voluntary_sign_line` 的 mine 篩選時,`nfc(e["plan"])` 會對整數 5 丟 `TypeError`。現行程式有 `isinstance(..., str)` 擋住,不會崩。
2. 改壞:把 `isinstance(e.get("plan"), str)` 從 mine 篩選拿掉。我在臨時副本改完後跑 `-k sgfix`,結果 75 passed、0 failed,測試照綠。
3. 後果:拿掉後,直接呼叫這支函式、帳裡有那一行,會印 `TypeError: normalize() argument 2 must be str, not int`。現行版同樣輸入印 `no crash`。實際跑規格閘時,每份門判低的計劃都會因此崩潰,rc 也變了,違反計劃寫的「不擋、rc 與留痕不變」。
4. 為什麼只算 minor:推送前那一路的同類壞行有 `t_signoff_expected_push` 一類的測試守著(`scripts/test_lumos.py:77628`),所以只有規格閘這一行沒守。要觸發得帳被手改或寫壞,現行程式本身沒有 bug。
5. 歸因:有證據的原有漏查(r3 snapshot 與修補前版本在這一行寫法相同,修補沒碰它)。可在 S13 測試帳裡補一行 `plan: 5`、一行 `plan: ["x"]`,再跑一次規格閘,斷言沒有 Traceback。

### manifest 判定
- 163826 `p2`、163944 `p` 的 RUF059:未使用的解包變數,只是風格問題,誤報。這兩處沿用 `_hre_repo` 三元組解包的寫法,沒有行為影響。
- 163903 `d2`、`p2` 的 RUF059:同上,誤報。
- 163946 的 DTZ005:測試造帳用的 `datetime.datetime.now()` 沒帶時區。實跑 `gov --stats` 讀得進這個 ts,S20 的 ①~④ 都過。測試夾具用,誤報。
- lint-new 已回報 clean。

### 修補鏡頭三問
1. **原問題的修復效果**:修補把 `_cmd_signoff_expected` 裡接 `_expected_sign_table` 結果的變數 `note` 改名為 `hint`。
   - 原問題:附註(一般簽核提示)接在同名變數上,蓋掉使用者的 `--note`。
   - 修補前用 `lumos_before`(9bc83d60 的 scripts/lumos)搭配修補後測試檔,跑 `-k sgfix_signoff_expected`,結果 13 passed、1 failed。失敗的是 ⑧,簽核事件的 note 變成「自願簽也簽整張表…」那句提示,必簽那筆變成空字串。
   - 修補後同一指令 `-k sgfix` 是 75 passed、0 failed,⑧ 轉綠。
   - 修補對應的 `_expected_print_probs(probs, hint)` 改名,錯誤路徑的「N 處」不變,③b 修補前後都綠。
2. **修補處的正常、錯誤與相鄰路徑**:
   - 必簽路徑(⑦)、自願簽的人簽、AI 簽、答 n(⑥)、表格式不過(③、③b)、沒有表(①)、沒有新行為條款(②、④),修補後都仍成立。
   - 規格閘那一行的七個原子斷言(對得上、表改過、任一筆相符、格式不過、實作後才跑被擋也印、風險高不印)、新增的 ⑧ 別份計劃篩選、⑨ NFD 對 NFC,修補後都綠。
   - 推送前判法(S14)、`gov --stats` 人簽/AI 簽與自願簽分開(S20)都綠。
   - 另外跑了 `-k signoff_expected`(29 passed)和 `-k gov_stats`(113 passed),都沒紅。
3. **新發現的同一案例修補前後結果**:F1 在修補前後都是同樣的現象,代碼寫法沒變,不是修補引入。

### 已驗主張的證據
| 主張 | 輸入 | 預期 | 來源 | 修補前 | 修補後 | 歸因 |
|---|---|---|---|---|---|---|
| 簽核事件 note 是使用者的 `--note` | 自願簽兩筆與必簽一筆 | note 等於 `對過需求文件,折扣與畫面都對` | r3-behavior-cases G1 | ⑧ 失敗,note 是提示句與空字串 | ⑧ 通過 | 有證據的修復 |
| 規格閘那一行在 NFD 帳、別份計劃帳、表改回第一版三種情況下都正確 | S13 ④、⑧、⑨ | 對得上、不印、對得上 | G2 | 修補前版本缺 ⑧、⑨ 兩個子斷言,未判定 | 全綠 | 修補只補了測試,行為本身在修補前後相同(未另跑修補前版本的 ⑧、⑨,判為未判定) |
| 自願簽一律走 `_expected_requirement` 回 None 的分流 | 門判低、沒有表、全標 keeps、表缺 S3 | rc 2、不寫事件 | S12 | 綠 | 綠 | 正常路徑仍成立 |

未驗範圍:沒有人在互動終端答 y 的真實 tty 手測(測試用 `openpty` 模擬);沒有推送前路徑的 NFD 帳案例;`--note` 超過 200 字截斷沒有新測試。

### 其他鏡頭
- **效能**:`_spec_gate_voluntary_sign_line` 每次對門判低的計劃整本讀治理帳。這個 repo 的帳 23MB、約 0.24 秒、峰值約 137MB,可接受,不報。
- **自願簽與必簽分流**:`_expected_requirement` 回 None 的三種情況(門不是高、生效日前、新行為都已人裁寫回)用同一條路徑。我沒找到分流以外的出口會漏判。
- **voluntary 欄位三處**:寫入(`**({"voluntary": True} if voluntary else {})`)、`_gov_row`(`is True`)、統計(`exp` 與 `vol` 分開)一致。舊帳沒有這個欄位的事件走必簽統計,不會被漏數。
- **規格閘那一行位置**:在門那一行之後、`_spec_gate_pending` 之前印,`--no-run` 與實作後被擋兩條路都會印。rc 與留痕沒有被這一行改動。

### 圖譜鏡頭固定席
派工尾端沒附固定席節點(鏡頭計算超時),沒有合約行可逐條答。我自己對照 Systems/規格閘與 Systems/reversibility-governance-ledger 的新增行,這份 diff 沒有破壞它們宣稱的行為。這兩篇的 WHY 行有指到的 `[test:]` 都存在而且全綠。

### 暫存
測試全綠,沒有留下 `gctl-run-*` 目錄。我的臨時目錄已依規定用字面指令 `rm -rf /tmp/lumos-seat-work/code-風險低計劃自願簽核/r3/正確性-sonnet` 刪除。

最高嚴重度:minor
