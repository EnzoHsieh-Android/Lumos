severity: minor

我按八個角度讀完整份 diff,也追了呼叫者。唯一站得住的發現是 F1,屬 minor。圖譜鏡頭沒有固定席筆記可答,派工詞也寫了不用自己補算,所以我沒有逐條答圖譜節點。

**追蹤結果(都沒有出問題)**
- `_secinv_json_loads` 加選用參數 `parse_float`:全檔只有三個呼叫者,其中兩個(約第 8064、9102 行)不傳第二個參數,行為不變。第三個是新的 `_pa_load`。
- `_out_clean` 與 `_say_block` 是被借用的共用函式,新碼沒有改它們的行為。
- main 分派:`perf-assume` 放在 `macrobench` 之後、`android-e2e` 之前,在取圖譜之前,位置對。`pa_repo`、`pa_json`、`pa_source`、`pa_window`、`pa_results`、`pacmd` 這幾個屬性名,在 `scripts/lumos` 其他地方沒有重名。
- 深層巢狀:我造了一份約 4 MiB 的 `[[[…]]]` 假設檔跑 `check`,0.94 秒就回「擋下:…不是合法的 JSON」,沒有崩,也沒有卡。
- 效率:`check` 只驗一次,`profile` 和 `budget` 在 `_pa_need` 裡也只驗一次,沒有重複驗證。

### F1 欄位把相關宣告指回自己時,會被當成已成對
severity: minor
blocking: 否
引句:「if not isinstance(back, list) or cname not in back:」
file: `scripts/lumos:49640`(`_pa_validate` 的 `correlation-unpaired` 檢查)
- 輸入:欄位 `a` 寫 `"correlated_with": ["a"]`。
- 結果:`other == cname`,`oc` 就是 `c` 自己,`back` 含 `cname`,所以不報 `correlation-unpaired`,`check` 輸出空、回 0。
- 重現:我用臨時假設檔跑 `lumos perf-assume check`,表 `t` 的欄位 `a` 設 `correlated_with: ["a"]`,沒有任何提醒或格式錯。
- 後果:一個沒意義的自相關宣告被當成有效。
- 我沒在計劃文件裡找到明文禁止自相關,所以只算 minor。

總結:共 1 條,最高等級 minor。臨時目錄已用派工詞指定的字面指令刪除。
