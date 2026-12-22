severity: minor

這份程式包(`scripts/lumos` 的兩處改動)沒有發現會做出錯行為的問題。唯一的發現是知識庫判法的一個小偏差,它在這輪修補之前就存在。

**finding 1:掛鉤的知識庫判法和 `_vault_in` 對「隱藏資料夾」判得不一樣**

severity: minor
blocking: 否
依據: repro: 在 `docs/.x-knowledge/` 這種隱藏資料夾上,分別跑 `_vault_in` 與掛鉤那段 bash 判法(兩個版本都一樣)

輸出:

```
py: docs/.x-knowledge
bash have_vault=0
```

- 場景:專案只有 `docs/.x-knowledge` 這種點開頭的知識庫資料夾。Python 的 `_vault_in` 用 `iterdir()` 找,會認它。掛鉤的 `for d in docs/*-knowledge docs/knowledge` 在 bash 預設不匹配點開頭的名字,所以 `have_vault=0`。結果是圖譜健檢與規格閘都標「沒有知識庫」,不會叫。
- 這輪新寫的說明句宣稱「同一組候選規則」要一起改,而 `t_prepush_standalone_vault_runs_gates` 只逐個測了 MOC、Systems、Verification 和 `docs/knowledge`,沒測隱藏資料夾。
- 歸因:有證據的原有漏查。這輪的程式包沒有動 `scripts/hooks/pre-push`,修前版 `47285af5f` 的第 487–489 行已有同一個 glob,我在兩個版本上都跑過。
- 現實影響很小,因為點開頭的知識庫資料夾幾乎不會有。
- file: `scripts/hooks/pre-push:487-489`
- 引句:「同一組候選規則另有兩處照抄:find_vaults(往下找多個 vault)與推送前掛鉤的 have_vault(bash,不為了共用多開一次 python);」

**修補本身(`_push_summary_blocked_lines` 拆出)**

- 修前 `47285af5f`、修後 `2451f4548` 的 `scripts/lumos` 各取一份,對 4 種擋下檔組合跑 `push-summary`:
  - 檔案內容:混合四欄與三欄、第一欄大寫、空行、三個 tab 的行、`\r`、空白包住的欄位、空檔、含 tab 的一句。
  - 參數:`--count` 取 0 和 3,`--refs` 取 1 和 2。
  - 結果:16 組的 stderr 與離開碼逐字相同。
- 行為符合預期:多 ref 才標 ref、代碼審的一句會換成 `_CL_KIND_SAY` 的句子、`?` 和表上沒有的種類換通用句、`--count` 比檔裡行數大時印遺失筆數那句。
- `-k push_summary` 子集 57 項全過。

**握手與其他邊界**

我把握手那段 regex 與 `head -n 1` 抽出來,在 `/bin/bash` 3.2.57 與 bash 5.3 上都跑過。
- 通過:`1`、`1\r`、`01`、`08`、`09`、`000000002`、`999999999`、第一行對、後面多行。
- 擋下:`00`、十位數(`0000000002`)、BOM、第一行是空行、`1` 後面多空白或帶 tab、全形數字、小寫、空輸出。
- 結果:兩個 bash 一致,沒有八進位誤判。
- 規格要求的 `LUMOS-HOOK-API: 1` 帶 rc 1 擋下,有 `t_prepush_hook_api_mismatch_blocks` ⑦b 守著。

擋下檔的解析也沒問題:
- 四欄與三欄、`-` 轉空 ref、`\r` 與 U+2028 靠 `strip()` 處理、換行只切 `\n`、單欄和多欄的怪行被丟掉。
- `_push_summary_quiet_line` 的 K 值就是表上 12 道加檔裡額外的閘。
- `_esc_clean` 超過上限會截斷並加「…」。
- `pp_record_ref_gates_skipped` 在 `_PP_NREFS=0` 時寫 ref 為 `-` 的九筆 skipped;只推刪除又沒被擋時不叫彙總。逐 ref 迴圈裡只有空樹和刪除會 `continue`,空樹那條已記 skipped。

**殘留必答題**

- 這次沒有新增殘留。我對 diff 驗過:`governance/residual-index.json` 在 `3e2c24da3..2451f4548` 之間沒有改動,`docs/.governance-log.jsonl` 新增的列裡沒有 `residual-ask` 事件。
- 所以沒有換編號或改字重問的問答,也沒有第二個代理。

**固定席節點**

這份程式包只動了 `scripts/lumos` 裡「從 `cmd_push_summary` 搬出一個函式」與一句 docstring,行為不變(16 組輸出逐字相同)。所以 `bound-tests-gate`、`lumos-cli-read`、`guard-kill`、`測試假綠形態` 這幾個合約都不受影響。`pitfalls-code-loop` 等 RISK 節點的風險面也沒變。

**案例核對**

- repair 案例「彙總拆函式」:修前版也能產生同樣輸出,我用修前版對照,不只看修後。
- preserve 案例:標題、簽名提示、逐筆擋下、`_CL_KIND_SAY` 換句、多 ref 標 ref、遺失筆數,全部逐字相同。
- 其他 repair/preserve 組不在這份程式包的範圍內:原本只改 `scripts/hooks/pre-push` 與測試的案例,我只讀了測試。握手 ⑦b 與 `flags_pinned` ⑤ 是別席的範圍,我沒有在修前版重跑,所以未判定。

我已按派工詞的字面指令刪掉自己的臨時目錄。

總結:整份最高嚴重度為 minor
