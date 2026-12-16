severity: major

審查範圍是 pack-b(測試與文件)。我把 repo 複製出來,真的改壞程式、跑 `-k spec_decisions_`。baseline 全綠(155 個斷言)。下面五個改壞是我自己挑的,全部照綠。

另外我跑 pack-b 的 `-k spec_decisions_` 子集時,`t_spec_decisions_choice_points` 與 `_push_unchanged` 在我的複本裡紅。原因是我只複製了 `scripts/`,缺 Kotlin 型錄檔,屬環境問題,所以改壞 M 無法機械驗證,只能靠讀測試判斷。

### F1 合成報告裡「改動前程式出現過的符號」那一段整段沒人測
severity: major
blocking: yes
引句:「改動前的程式出現過、但需求沒說的符號 {len(v['degraded'])} 題」
依據: repro: 把 `_sd_print` 裡 `if v["degraded"]:` 那三行刪掉,跑 `python3.14 scripts/test_lumos.py -k spec_decisions_ --serial`
```
改壞 A:新增的 14 支測試沒有任何一支變紅
(失敗的 7 個斷言與未改壞前相同,都是 choice-points 兩支缺型錄檔)
```
- 計劃〈範圍〉4 寫「符號在舊程式出現過的那一段照舊另列」。這是新的合併路徑,有自己一份複印的輸出程式。
- 14 支新測試沒有一支同時造出「收過清單」與「符號只在舊程式出現過」。測試字串裡完全沒有「出現過」或 `degraded`。
- 舊測試 `t_spec_origin_symbol_in_old_code` 只跑沒有清單的路徑,蓋不到。
- 我手動造了這個情境(舊程式有 `#`、測試寫死 `"#"`、收過一筆決定)。合併報告目前會印出「改動前的程式出現過…`v-ded2cb29` 「#」」,所以程式現在是對的,只是沒人守。
- 影響:這一段若被刪或被 `taken` 誤吃,符號題會靜默消失。被守的是「寫死的值不能默默放過」這條驗收條款(S10),所以算 major。

### F2 `choice-points` 裡「人說過不要這樣」那一段沒人測
severity: major
blocking: no
引句:「out = [f"要人處理的({len(rows)} 個存活):", *against, *_choice_human_asks」
依據: repro: 在 `_choice_human_lines` 刪掉 `*against`
```
改壞 M:t_spec_decisions_choice_points 在我的環境本來就紅,無法確認。
讀測試:裡面只有「人回答過照這樣」(as_is),沒有「另有說法」(other)。
```
- 計劃〈範圍〉4 與驗收條款 S9 說,「另有說法而程式照舊」要在五題之前列出來。
- 這條只在 `spec-origin` 的路徑有測(`t_spec_decisions_dedup`)。
- 併進 `choice-points` 的那條路徑(`_sd_merge_asks` 回傳的 `head`)沒有測試。
- 有選擇點的專案裡,人說過「不要這樣」的題可以靜默消失,測試照綠。

### F3 規格閘的提醒句在「有原話、沒條款」時也會印,測試照綠
severity: major
blocking: no
引句:「if rep["quotes"] and rep["claims"] and not rep["decisions"]」
依據: repro: 拿掉 `and rep["claims"]`
```
改壞 H:14 支新測試沒有任何一支變紅
```
- 計劃〈範圍〉6 寫的是「有條款而動工前那份還沒列過時補一句指令」。
- S13 的對照組只有「沒有原話」與「只有 AI 的話」,沒有「有原話、沒條款」。
- 改壞之後會叫人跑 `--decisions before`,而工具會回 2,說「先寫條款」。照提醒做會碰壁。

### F4 `where` 與引句編號的括號容錯沒人測,而材料自己教人寫 `[Q1]`
severity: minor
blocking: no
引句:「cid = (w.get("clause") or "").strip().strip("[]")」
依據: repro: 拿掉 `_sd_where` 的 `.strip("[]")`(改壞 T),或拿掉引句編號的 `.strip("[]")`(改壞 U)
```
T、U:14 支新測試全綠
```
- 材料裡的標頭寫成 `[Q1] 使用者 …`、條款寫成 `- [S1] …`,答題的 AI 很可能抄成 `"[Q1]"`、`"[S1]"`。
- 我用 `[Q1]` 手動跑,目前收得下。兩個改壞版會把這種答案整筆退掉,測試不會發現。

### F5 數值邊界都只測一邊
severity: minor
blocking: no
引句:「elif len(items) > _SD_ROWS_MAX:」
依據: repro: 改成 `>=`(改壞 B);把 `-U8` 改成 `-U2`(改壞 C);把 `_SD_CODE_MIN = 4` 改成 2(改壞 E)
```
B、C、E:14 支新測試全綠
```
- 一次剛好 200 筆應該收,測試只試了 201 筆。
- 計劃說差異前後附 8 行,測試的檔只有 6 行,附 2 行以上就看不出差別。
- 計劃說程式那一句至少 4 個實字,測試只試了 1 個字的 `}`,沒試 2 或 3 個字。
- 材料附的差異段太少,AI 判斷情況會缺前後文。

### F6 說明三邊對不齊的小地方
severity: minor
blocking: no
引句:「where 給最相關的那一條條款編號;沒有任何一條處理這個情況就給空字串。」
依據: repro: 照動工前材料的字面,把答案寫成 `"where": "S2"`
```
✗ 第 1 筆沒收:where 要是一個物件,值都是字串
```
- 材料文字說「where 給…編號」,但範例格式是 `{"clause": "S3"}`。照字面寫字串會被退,訊息講得清楚,改一次就收下,所以只是措辭。
- 計劃說沒附的檔「逐支列出」,程式在 100 支後改印「…另有 N 支」。這條上限沒有測試,計劃也沒寫。
- 差異讀取的時間用完那條路徑(`_so_deadline`)沒有測試。我把預算設成 0.05 秒,確認會回 None 並講原因,行為合理。

### F7 驗證紀錄的分母混用,「pass」稍微好聽
severity: minor
blocking: no
引句:「先問的五題從第一段的 4／32 提高到 9／32,但沒有比「直接請 AI 列、取前五個」的 11／32 好」
依據: file: `docs/lumos-toolchain-knowledge/Verification/列出沒講定的決定_2026-12-16.md:19`
- 表頭寫「每格是抓到幾個/問幾題」。第一段那列寫「4／32 條」,但六個功能每個最多問五題,最多 30 題,所以 32 不是題數。
- 同一表的其他列用 30 題。一句話摘要改用 /32(全部做錯的決定數)。分母沒有統一,讀者會以為 4／32 與 9／30 是同一種比法。
- 其他數字我都加得起來:97 = 27 + 38 + 32、30 = 10 + 11 + 9、10 = 5 + 2 + 3、14 份答案共 162 筆退 4 筆、31 折加 1 放行 = 32。
- 壞結果(0／7、比直接列少 4 個、沒比 11／32 好)有如實寫,沒有講好聽。frontmatter 的 `status: pass` 容易被讀成「效果通過」,實際只是「量完了」。

### 其他檢查結果(沒有問題)
- 從零照 `skills/` 說明走一遍動工前與寫完後:材料、`--record`、`--answer`、再跑報告都能照字面完成。
- 全形引句、`[Q1]` 這種寫法,實際跑都能處理。
- `--help`、計劃、五份說明檔的指令寫法與程式一致。
- 檔名含中文、含空格、改名過的 Kotlin 檔,都正確附進材料。
- 計劃有 16 條條款,對應的 14 支測試都存在。`t_spec_decisions_choice_points_no_survivor` 沒綁到任何條款,但仍會被 `-k` 子集與全套跑到。

## 固定席
這次沒附固定席節點(鏡頭計算超時),所以沒有可逐條回答的固定席。

最高等級:major(F1,建議折掉)。

清理:我建的 `/tmp/lumos-seat-work/code-列出沒講定的決定/測試與文件-sonnet` 已刪。我用測試輔助函式造情境時,在 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/` 底下多建了一個 `gctl-so-vz75dfrj`,也已刪掉。
