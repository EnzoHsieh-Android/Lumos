severity: major

乙包(測試檔與計劃筆記)讀完。修後版 ab7c640 上,9 支新測試全綠(`t_situation_rule_test_name_shared_rule` 單跑 170 秒,9 支並行時會撞 180 秒上限而超時)。我在乙包以外的 clone 裡對程式本體改壞 20 處,上輪針對性補的測試都翻紅。以下 4 處改壞後測試照綠。

**1.**
severity: major
blocking: 是
- 位置:`scripts/test_lumos.py` 的 `t_choice_layer_manual_hints`,對應計劃 S2、`scripts/lumos` 的 `_situation_rule_point_gap`(約 96361 行)。
- 失敗場景:S2 寫「遇到第 2 層而 basis 裡有提交說明時,確認畫面應含『可信度低』」,沒有限定有沒有 `--gap`。程式裡 `low` 在三個回傳點都有,分別是帶 `--gap`、第 1/2 層待複核、第 2 層正常。測試的 `sr()` 從不帶 `--gap`,也不測待複核。
- 改壞:拿掉帶 `--gap` 那支回傳尾巴的 `+ low`。人用 `--gap body-only` 寫回,警告就無聲消失,而這正是修補要擋的「提交說明被當成不用問人」。
- 重現:跑 `-k t_choice_layer_manual_hints`,輸出 `6 passed, 0 failed`,測試照綠。
- 歸因:有證據的原有漏查。在修前 4e16c2e 套同一個改壞、跑同一個 `-k`,也是 `6 passed, 0 failed`。
- 引句:「r2 = sr(2)
+        check("S2 ② 第 2 層 basis 第二項引提交說明 → 寫回 rc0、確認畫面含「可信度低」」

**2.**
severity: minor
blocking: 否
- 位置:`t_choice_layer_sources_record`,對應計劃〈範圍〉4 的「(旁證:家節點,可信度 高|中)」。
- 失敗場景:測試只引〈決策紀錄〉,只斷言「高」。把 `_choice_layer_src_tail` 的 `("中" if any(... "〈摘要〉") else "高")` 改成恆 `"高"`,`sources_record` 與 `sources_material` 都照綠。
- 影響:引〈摘要〉(中)的第 2 層會被標成「高」。這只影響顯示,不影響處置。引〈摘要〉與〈合約行〉的收件與指紋都沒有案例。
- 歸因:有證據的原有漏查。修前版 4e16c2e 同樣改壞,兩支測試也都照綠(12 與 8 passed)。
- 引句:「check("S4 ① 引決策那行顯示「旁證:家節點,可信度 高」;④ 引提交說明那行顯示「可信度 低」;兩行都不是待複核」

**3.**
severity: minor
blocking: 否
- 位置:`t_situation_rule_test_name_shared_rule` 的「不因名稱擋」那段迴圈。
- 失敗場景:斷言只看 stderr 沒出現三句舊訊息(`_TEST_NAME_RULE_ZH`、「要是一個測試名」、「反引號」),沒斷言 rc 或寫回成功。我在 `_situation_rule_args_problem` 加一道 `" " in test or "|" in test` 就擋,換一句新訊息「測試名不能有空白或直線」,20 條斷言全綠,但 S7 要求這兩種名稱不被擋。照原樣還原舊規則會被抓到,因為舊訊息含「要是一個測試名」。
- 歸因:有證據的原有漏查。修前 4e16c2e 同樣改壞也是 20 passed。
- 引句:「check(f"S7 {pname} --test {ok_name!r} 不因名稱擋", not any(w in r.stderr for w in name_msgs) and "Traceback" not in r.stderr,」

**4.** 我只有改壞證據、沒有真實失敗的小缺口,合併列出。
severity: minor
blocking: 否
- 旁檔指路清單不標「(人工驗)」:改壞後 `t_choice_layer_template`、`t_choice_layer_plan_sides`、`t_choice_layer_split_shared_plan` 與 `manual_clause` 都綠。計劃〈範圍〉1 要求「內嵌與旁檔指路的條款號清單兩處都標」。旁檔本身仍帶標記,所以影響有限。
- 同一行兩個 `[manual:]`、一個已撤除一個有效:改成「任一個已撤除就不算人工驗」,測試照綠。計劃〈用詞〉寫的是「全部以已撤除起頭才不算」。
- 第 1、4 層的 basis 帶旁證項:把 `layer != 2` 改成 `layer == 3` 後,測試照綠。計劃〈範圍〉4 寫「第 1、3、4 層整份拒收」,測試只守第 3 層。
- 判讀 basis 有兩項(先引有綁測試的 S1、再引人工驗的 S3)時,`cite_manual` 改成「任一項是人工驗」,測試照綠。計劃規定只看第一個通過驗證的那條。
- 空樹起點(新專案第一次推送)讀歷史那一支,改成一律用範圍 `rng` 後測試照綠。計劃沒寫這一支。
- 同一份家節點出現在兩支檔時合併「屬於存活」的字樣,拿掉合併後測試照綠。計劃只寫了「同一支檔算一次」。
- 引句:「+        check("S5 一支檔有 4 篇家節點 → 只附路徑排序前 3 篇」

**5.**
severity: minor
blocking: 否
- 位置:`t_choice_layer_review_r1` 的 docstring 與 ③ 的 check 標題寫「五份 15KB 家節點只附得上三份」,實跑第 4 份會被截成約 1.8KB 的片段附上,第 5 份才列沒附。斷言用 `0 < len(shown) < 5`,不會因此出錯,但文字與行為不符。
- 歸因:有證據的修補新增。這支測試是 r1 修補才加的。
- 引句:「check("r1 ③ 五份 15KB 只附得上一部分:sources 恰好是附上的那幾份、材料列「沒附」」

### 三問(各附同一案例)

**①原問題修復的行為證據**
- 輸入是 Kotlin 假專案的人工驗條款 S3、有綁測試的 S1、沒綁也沒標的 S4、已撤除的 S5、同時標 `[manual:]` 與 `[keeps]` 的 S6。預期值照計劃預期值表 S1。
- 修後版 `-k t_choice_layer_manual_clause`:5 passed。S3 收件且 `cite_manual` 為真,S1 為假,S4、S5、S6 都整份拒收 rc2。
- 修前主線 1d5b2a488 沒有人工驗讀法,第 3 層引 S3 會被拒;我沒有在該版跑這案。結論限於修後版有行為證據,修前對照未判定。
- r1 修補的幾條也有「改壞會紅」證據:提交說明排序、指紋綁第二筆、`sources` 列全部候選、字面路徑、`--no-merges`、`[不選:]` 整欄拿掉、`_ns_superseded`,都由新測試翻紅。

**②正常、錯誤與相鄰路徑**
- 舊判讀檔沒有 `cite_manual`:`t_choice_layer_old_doc_no_manual` 2 passed。我另對照 1d5b2a488 的 `_choice_layer_text`,第 2、3 層字樣逐字相同。
- 舊清單檔沒有 `sources`、`src_text`:同一支測試覆蓋,收件 rc0。
- 清單形狀壞(`sources` 寫成字串、含數字,或 `src_text` 某段寫成字串):`sources_record` 覆蓋,回「清單不在了」。
- 相鄰路徑缺口見上面第 1 條(`--gap`、待複核)與第 4 條(第 1、4 層帶旁證、`cite_manual` 取第一項)。

**③新發現的同一案例,修前與修後**
- 第 1、2、3 條的改壞,在修前 4e16c2e 與修後 ab7c640 結果相同(都照綠),所以是原有漏查,不是修補回歸。
- 第 4 條只在修後版跑過,修前版未判定。
- 第 5 條是 r1 修補新加測試的文字不符。
- 計劃的 S1 到 S8 條款、預期值表、測試 docstring 的翻紅釘,以及計劃內「第八條 WHY」等引用,我沒找到互相矛盾的地方。S9 是人工驗,未驗。

未驗範圍:推送閘讀端、`choice-points` 讀家節點旁證在被推送版本樹上的行為,以及 `README` 與手冊同步。這些不在乙包。

我的臨時目錄已用指定那一行刪掉。我的紅燈改壞跑留下了幾份 `gctl-run-*` 現場,因為跟其他會談的混在一起無法分辨,沒有動它們。

總結:全份最高 major
