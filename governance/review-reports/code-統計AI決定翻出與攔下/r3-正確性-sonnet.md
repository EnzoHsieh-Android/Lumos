severity: major

證據包:`E` 開頭的證據編號沒有出現在我讀到的派工內容裡(只有來源狀態:lint 有跑 1 條命令、pitfalls 0 筆、secret-scan 沒檢查)。下面的「依據」都用我自己跑的指令。固定席筆記沒附,本輪沒有逐條答的固定席項目。

## Finding 1:「存活 → 人裁寫回殺掉 → 又存活 → AI 補測試殺掉」被算成默許(人裁寫回)

severity: major
blocking: yes
file: `scripts/lumos:22651`(`_gov_choice_count_killed` 把行加進 `ruled_keys`,之後不會清掉)與 `scripts/lumos:22758`(`_gov_ai_layer1` 的 `"ruled" if k in c["ruled_keys"] and not alive`)

失敗場景:同一行(檔 F、指紋 x)依序收到五筆事件。

1. 判定 survived。
2. 判讀為第 1 層。
3. 判定 killed,via 是人裁寫回(`situation-rule`)。
4. 判定 survived。
5. 判定 killed,via 是 `run`(AI 補測試)。

- 事件 3 把 x 放進 `ruled_keys`。
- 事件 4 讓 `alive` 為真,所以這行當時不算 ruled。
- 事件 5 使最新判定變成 killed,`alive` 變回假。
- `k in ruled_keys and not alive` 於是成立,x 歸到「人裁寫回規格」(默許)。
- 實際上最後一次殺掉它的是 AI 補的測試,應歸「AI 補測試殺掉」。

相反順序(先 AI 殺、後人裁殺)歸 ruled 是對的,所以這是順序不對稱造成的錯誤。這會讓「默許」虛高,而「默許」正是這段要量的主尺。修法方向是依「最新一筆 killed 的 via」分類,不要用兩個只加不減的集合。

引句:「kinds["ruled" if k in c["ruled_keys"] and not alive else "notreq" if (label, origin) == ("不是需求", "human")」

依據: repro: 從 `git show f9038077e:scripts/lumos` 載入模組,餵 `_gov_ai_layer1` 四行測資(x、y、z、q)。

```
修後 f9038077e: {'n': 4, 'kinds': Counter({'ruled': 2, 'notreq': 1, 'notdec': 1}), 'unjudged': 0}
修前 fb635f872: {'n': 4, 'kinds': Counter({'ruled': 3, 'notdec': 1}), 'unjudged': 0}
```

- x 是上面那條路徑,修前、修後都歸 ruled。
- y(先 AI 殺、後人裁殺)歸 ruled 是對的。
- z(人裁殺 → 又存活 → 人放行不是需求)修前歸 ruled、修後歸 notreq,所以第 2 輪的修補對 z 有效。
- 修前 ruled 3,修後 ruled 2,多出來的那個是 x。

歸因:有證據的原有漏查,同時是修補不完整。修前、修後 x 都歸錯。第 2 輪只處理「最後一筆是存活」,沒處理「殺 → 存活 → 再殺」。

測試缺口:`t_gov_ai_decisions_resurvived` 只有「殺 → 存活」兩種序列。把 `ruled_keys` 改回只加不減,而保留 `alive` 判斷,x 這類序列照綠,所以驗收條款 S3 在這個序列上沒有被守住。

## Finding 2:放行的「最後一筆勝出」沒有測試守住

severity: minor
blocking: no
file: `scripts/lumos:22443`

失敗場景:同一行先有人放行、後有 AI 放行(或反過來)。測試 `_gad_choice_out`、`old_waive_origin` 每行都只有一筆放行,所以沒有一支測試會因為下面兩種改壞而變紅。

- 把 `waive_origin[wk]` 的賦值移到 `if wk not in ...` 之外。
- 把它改成 `setdefault`,保留第一筆的 origin。

「人放行」和「AI 放行」會因此被歸錯類,測試全綠。這個賦值是本 diff 新加的。

引句:「c["waive_origin"][wk] = w.get("origin") or "human"   # 跟 row_waive 同一筆」

依據: `scripts/test_lumos.py` 裡 `t_gov_ai_decisions_*` 沒有任何一支對同一個 (檔, 指紋) 放兩筆。我沒有實際跑這兩種改壞,只是讀碼確認沒有測試涵蓋。

歸因:有證據的原有漏查。

## 已驗主張與證據

**① 修補效果。**

- `python3.14 scripts/test_lumos.py -k t_gov_ai_decisions`:19 passed、0 failed。
- 「殺 → 又存活」類:上面 z 與 `resurvived` 測試的兩行都由修前的歸 ruled 或 aikill 變成修後的沒有處置紀錄。
- 兩半各自防護:`section_guard` 兩個方向都綠,另一半與「沒被翻出」那行照印。
- 清單檔名改讀 `_SD_KIND_ZH` 後,before、after 檔照樣被認出(`list_counts` 綠,算出 4 題)。
- 沒有證據的部分:我沒有逐一把防護拿掉再看測試翻紅,「測試會翻紅」只是讀測試的 docstring 與斷言得出的推論。

**② 修補處的相鄰路徑仍成立。**

- 好清單、壞清單、計劃檔不是 UTF-8、資料夾是符號連結、空帳照印、帶節點縮限只印一行,對應測試都綠。
- 選擇點六種處置分類(人裁寫回、人放行不是需求、人放行等價、AI 放行、AI 補測試殺掉、沒處置)由 `layer_split` 綠。
- 唯一失敗的相鄰路徑是 Finding 1。

**③ 同一案例修前修後各是什麼結果。**

- x:修前歸 ruled、修後歸 ruled,都歸錯。
- z:修前歸 ruled、修後歸 notreq,有修復。

## 計劃〈AI 自己補的決定〉1–9 對照程式

- 2、3、5、7、8、9:與程式一致。
- 1:只數第 1 層,程式只數 `layer_last == 1`,一致。
- 4:程式印「算不出來」並附原因,一致。
- 6:程式印「不分 --since」,一致。

## 誠實層

- 清單那一半:資料夾是符號連結印「算不出來」,不印成「沒有清單」。
- 清單那一半:找不到計劃、讀不懂各自講份數。
- 選擇點那一半:「錯了要改」「還沒裁」印算不出來並附原因。
- 沒看到查得到卻印成算不出來的情況,也沒看到印 0 冒充查過的情況。
- 一份計劃的 before 和 after 其中一份讀不懂時,該計劃仍計入 `plans`,題數只算好的那份,但尾端有講「讀不懂 N 份(題數算不出來)」,所以算已揭露。

## 未驗範圍

- 沒用真實治理帳壓測效能,也沒實測大量列時的記憶體。
- 時間不適用;這段完全唯讀。
- 我沒有對 `waive` 排在 `kill` 之前的分類(例如放行後又被測試殺掉仍歸放行)下判斷,因為計劃沒有明講該歸哪類。
- 不同時區偏移的時間戳排序沿用既有 `_loop_ts_newer`,沒有重驗。

總結:這輪最高等級 major

清理:`rm -rf /tmp/lumos-seat-work/code-統計AI決定翻出與攔下/正確性-sonnet` 已照字面跑完,上層目錄沒動。
