severity: major
**第 1 問:分層與依賴方向 → 對齊**

- 判定放新檔 `scripts/review_cover.py`,由主程式依內容指紋載入,模組不回頭載主程式,git 由外面傳入。這跟 `scripts/lumos:119804`(`_evidence_module`)與 `scripts/evidence_sparse.py:1` 的方向一致。
- 要不要再看仍只由 `scripts/lumos:25593`(`_fix_recheck_decide`)決定。記通過、`loop next`、處置閘都問它,沒有跨層直呼。
- 凍結是主程式的 `code-loop` 子指令,寫檔共用 `scripts/lumos:100864`(`_review_reports_write`)。
- git 走 `scripts/lumos:80947`(`_note_reread_git`),差異參數抽成共用名字,不抄第二份。

**第 2 問:命名與錯誤處理 → 大致對齊,有 2 條 minor**

- 生效日常數、環境變數與推遲提醒照高風險審查等級那套(`scripts/lumos:101643`)。
- `freeze --out` 的拒絕規則照 `scripts/lumos:100934`。
- 推送檢查的擋下訊息沿用現有開頭。

1. **擋下與拒收的形狀沒點名既有做法。**
   - 記通過的擋下,既有做法是 `scripts/lumos:101859`(`_codeloop_refusal`):代碼、擋下、在意的原因、接下來。計劃只列了檔名、指令與出口,沒有代碼與「在意的原因」。
   - S25 的記帳拒收,鄰居會另寫一筆帶原因碼的 `canary blocked` 事件(`scripts/lumos:27249`),計劃只寫「帳不變」。
   - `freeze` 的拒絕也沒說要不要像 `spec-freeze` 那樣有 `--json` 失敗代碼表(`scripts/lumos:100649`)。

severity: minor
   blocking: 否
   引句:「**擋下時印什麼**(記通過):哪幾支檔、每支的原因(看過之後又改了、接主線時撞到),最多列 10 支、其餘只講總數」

2. **寫入時間另取欄名 `at`。** 同一本治理帳的表態事件,「事件寫入當下的時間」已經叫 `written_at`(`scripts/lumos:101729`),理由也相同:`ts` 是提交時間。

severity: minor
   blocking: 否
   引句:「`at` 要另存,因為紀錄原本的時間是被記那個提交的提交時間,不是記的當下。」

**第 3 問:有沒有第二種做法 → 不對齊**

3. **「算人數的席」另立了一套定義。**
   - 專案裡「算不算進人數」由名冊的 `occupies_w` 決定(`scripts/lumos:29737` 的 `_rseat` 與編制表)。複看輪挑席也用它(`scripts/lumos:25672`)。
   - 計劃改用排除法:「資安與架構對齊以外」就算。兩者結果不同:高風險代碼審的外家 finder、外家否決、spec-conformance 在名冊上是不算人數,照計劃的定義卻算。這會改變哪一輪叫「看完整」、看過的版本是哪個。
   - 認架構對齊席還得新寫一套席名比對。現有的別名表只有資安(`scripts/lumos:49067`、`scripts/lumos:49076`)。
   - 計劃自己的 S14「第一個算人數的席」用的又是名冊那個意思,同一個詞兩種判法。
   - 應改成沿用名冊的 `occupies_w` 加 `_auditor_matches_slot`;若刻意要不同,要換個詞並寫明理由。

severity: major
   blocking: 是
   引句:「算人數的席:資安與架構對齊以外的審查席。輕量迴圈只有一席,那一席就算。」

4. **切材料段落、讀快照沒說用哪一支。**
   - 既有:`scripts/lumos:49111`(`_diff_git_starts`)、`scripts/lumos:49116`(`_patch_file_changes`,含引號檔名還原)、`scripts/lumos:81120`(`_note_reread_split_diff`)、`scripts/lumos:49323`(`_snapshot_read`,含壓縮舊快照)。
   - 新模組不能載主程式,而交進去的清單只寫了 git 與略過判法。照字面做,很容易在模組裡重寫一份解析器。應寫明這幾支也由主程式交進去。

severity: minor
   blocking: 否
   引句:「各席帳上的 `snapshot_path` 逐段對照。同一段給兩席只算一次,漏派的段落不會被別段頂替。」

5. **列還沒提交的檔、判略過的檔沒點名。**
   - 列髒檔已有 `scripts/lumos:30557`(`_dirty_non_bookkeeping`,底層是 `_porcelain_v1_entries`)。但它只扣簿記前綴,沒有扣筆記,簿記資料夾裡的程式檔也不保留。
   - 判筆記有 `scripts/lumos:92054`(`_vault_slug_of`)。
   - 大量讀檔內容有 `scripts/lumos:67096`(`_nodehome_cat_blobs_capped`)。
   - 計劃應寫明擴充這幾支,不另寫。

severity: minor
   blocking: 否
   引句:「1. 工作目錄有還沒提交的已追蹤檔(略過的檔不算)」

6. **人裁那一刻的提交要怎麼讀,沒寫。** 唯一的人裁讀法是 `scripts/lumos:31301`(`_cap_latest_decision_for`),目前只回決定字串。應寫明擴充它多回 `head_sha`,不要另外掃治理帳。

severity: minor
   blocking: 否
   引句:「判定沒過、靠人裁放行的那條路現在不經過決定函式,改成也用同一筆人裁比一次。」

7. ⚠ **起點的算法跟同一支指令裡的其他檢查不同。**
   - `code-loop pass` 現有兩道檢查用 `scripts/lumos:117035`(`_codeloop_default_range`),沒有遠端時不判(`scripts/lumos:117072`)。
   - 新判定用 `scripts/lumos:97448`(`_lens_default_base`)並自訂沒有遠端時的退路。
   - 回頭重讀也是這樣用(不含本機主線),鄰居本身就有兩套,所以不硬判。建議寫一句為什麼不跟 `pass` 的另外兩道一致,「有沒有遠端」沿用 `_codeloop_no_remote`。

severity: minor
   blocking: 否
   引句:「分岔點用 `_lens_default_base`,不含本機主線;一個遠端都沒有時才改成含本機主線。」

**第 4 問:落點 → 對齊**

- `Systems/審過的內容` 目前不存在。新模組 `scripts/review_cover.py` 需要有家,另開一篇合理。
- 記通過的擋下寫進 `Systems/pitfalls-code-loop`,末輪修補複看就記在那裡(`docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md:435`)。
- `loop next` 與決定函式寫進 `Systems/loop-convergence-recording`,現有合約句也在那裡(`docs/lumos-toolchain-knowledge/Systems/loop-convergence-recording.md:35`)。

本次只讀程式與筆記,沒有跑任何測試或實驗,也沒有建立暫存目錄,所以沒有東西要清。

不對齊共 7 條,其中 major 1 條
