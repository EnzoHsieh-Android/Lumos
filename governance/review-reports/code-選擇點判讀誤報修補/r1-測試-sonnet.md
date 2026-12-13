severity: major

審查範圍:乙包(`scripts/test_lumos.py` 的新測試,加計劃筆記)。我在臨時 clone(提交 4e16c2e)對程式逐一改壞,再跑對應的 `-k`。clone 已刪。圖譜鏡頭:這次沒附固定席節點(鏡頭計算超時),所以沒有逐條必答的項目。未發現這份 diff 破壞某個節點的宣稱行為,但也沒有節點可對。

**1. 第 2 層「依據裡有提交說明」只看最後一項,測試照綠**
severity: major
blocking: 是
- 位置:`scripts/lumos:96357` 的 `_choice_layer_has_commit`,測試在 `t_choice_layer_manual_hints`。
- 規格:S2 與第八條 WHY 寫「任一項是提交說明就算(不論排第幾項)」。
- 測試只造了一種形狀:basis 是 [計劃正文, 提交說明],提交排第二、也是最後一項。
- 改壞:把 `has_commit` 改成只看 `basis[-1:]`,跑 `-k t_choice_layer_manual_hints` 得 `6 passed, 0 failed`。
- 另一種形狀(提交排第一、計劃排第二)沒有測。「只看最後一項」的實作可以通過所有斷言,規格要擋的是「基線只看某一項」這類錯。
- 引句:「S2 ② 第 2 層 basis 第二項引提交說明 → 寫回 rc0、確認畫面含」

**2. 第 2 層依據指紋綁到「含引句的那個條目」,改成綁「該段第一個條目」測試照綠**
severity: major
blocking: 是
- 位置:`scripts/lumos:93446` 的 `src_entry`,測試在 `t_choice_layer_sources_record`。
- 規格:S4 ② ③ 與〈範圍〉4 寫「讀端現在那一段裡含這句引句的第一個條目」。
- 測試引的永遠是 d1,而 d1 剛好是〈決策紀錄〉的第一筆。
- 改壞:`src_entry` 改成回傳該段第一個條目,跑 `-k t_choice_layer_sources_record` 得 `12 passed, 0 failed`。
- 後果:引 d2 的判讀,d2 被改了不會變待複核,改 d1 反而誤變待複核。
- 引句:「S4 ③ 改被引的那筆決策內容並提交 → 那行的判讀段以」

**3. 計劃內部矛盾:WHY 代價欄說寫回指令仍擋 `|`,範圍 6 與 S7 說照收**
severity: major
blocking: 是
- 這是文件不一致。照 WHY 做會把 `a|b` 擋掉,而 S7 與測試要求不擋。
- 程式也確實沒擋:`_situation_rule_args_problem` 沒有 `|` 的判斷,S7 測試通過。WHY 那段是 r2 的舊決定,r3 撤掉後沒改。
- 引句:「寫回指令另外照舊擋它(條款可能寫在表格列,名稱裡有它會拆欄)」

**4. 清單檔 `sources` 該只列「實際附上」的旁證,改成列全部候選,測試照綠**
severity: major
blocking: 是
- 位置:`scripts/lumos:94118` 的 `per_file` 那行。
- 規格:S5 寫「每個的 `sources` 都不空」、〈用詞〉寫「只列實際附上的」。
- S5 的斷言都直接呼叫 `_choice_layer_src_pack` 量塊大小,從頭到尾沒看清單檔的 `sources`。S3 的 `sources` 斷言只涵蓋「全部都附上」的情況。
- 改壞:把 `if s["id"] in packed` 拿掉,跑 `-k t_choice_layer_sources_`(material、budget、csharp、record 四支)得 `28 passed, 0 failed`。
- 後果:超過上限沒附的旁證,材料裡還是寫「- 旁證:<編號>」,代理會去引不存在的原文。
- 引句:「S5 二十個存活各在不同檔、家節點各約 5KB → 每個都附得上、合計 ≤ 48KB」

**5. 寫回指令第 3 層的人工驗那句,改成不看 `cite_manual` 一律加,測試照綠**
severity: minor
blocking: 否
- 位置:`scripts/lumos:96379`。
- 測試只有「引人工驗條款」一案。
- 改壞:條件改成 `if True`,跑 `-k t_choice_layer_manual_hints` 得 `6 passed`。
- 後果:引有綁測試條款的第 3 層也會被告知「條款只標人工驗」,說錯話。
- 引句:「S2 ① 第 3 層引人工驗條款 → rc2、擋下訊息含」

**6. 〈用詞〉裡幾道排除或限定沒有任何測試守**
severity: minor
blocking: 否
- 逐一改壞後測試都照綠,都不在 S1 到 S9 表裡,只在〈用詞〉:
  - 拿掉 `[keeps]` 條款不算人工驗的排除:`-k t_choice_layer_manual_clause` 得 `4 passed`。
  - 拿掉 `valid: false` 決策不收的判斷:`-k t_choice_layer_sources_` 得 `28 passed`。
  - 拿掉 `:(literal)` 路徑限定:`-k t_choice_layer_sources_budget` 得 `6 passed`。
  - 拿掉 `--no-merges`:`-k t_choice_layer_sources_material` 得 `8 passed`。
- 另有兩處沒有測試:提交說明讀不到時的那一行提示;`[不選:]` 欄內夾 `[[連結]]` 整欄拿掉。
- 引句:「同時是 `[keeps]` 的兩邊都不算(跟有綁測試那組同一條排除)」

**7. 預期值表 S4 ② 與測試夾具對不上**
severity: minor
blocking: 否
- 表寫「加 d2 提交後看」。測試的夾具一開始就含 d2(⑦ 需要它),實際加的是 d3。
- 行為判準相同,只是字面不一致。
- 引句:「②加 d2 提交後看 choice-points」

**沒發現問題的項目**
- 引句拼接句被整段比對收下(S4 ⑦):改成整段比對後 ⑦ 翻紅,有效。我改壞後跑到 `11 passed, 1 failed`,紅的是「S4 ⑦ … 整份拒收 rc2」。
- 舊資料相容:`t_choice_layer_old_doc_no_manual` 有守沒有 `cite_manual`、沒有 `sources` 與 `src_text` 的舊檔。判讀依據指紋對只引計劃的判讀沒有改動,我對照了 `_choice_layer_deps` 的舊版 diff。

severity: major
