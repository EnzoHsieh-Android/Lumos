severity: minor

我拿 w17 的真實 .trx 樣本(`11-theory-one-row-red`,四筆 `DiscountRate_Threshold`,一筆 Failed、三筆 Passed)把結果改成三種組合,各自跑一次。程式是把 `_choice_trx_read`、`_choice_cs_bound_hit`、`_choice_cs_no_result`、`_test_ref_method` 從選擇點那批複製出來,判定表照計劃七列順序寫。這三種組合我只改了結果欄位,沒動別處。

| 組合(結束碼都當 0) | 照判定表得到 | 對預期值表 |
|---|---|---|
| 綁的那支同時有 Failed 與 Passed | 紅(第 2 列,沒有原因碼) | 預期值表只有「單筆 Failed」那列,同類別的 Failed 加 Passed 沒有列。S1 條款文字涵蓋它,結果對得上。 |
| 同時有 NotExecuted 與 Passed:同一類別 | 綠(第 3 列,`any` 成立) | 預期值表沒有這一列。S1 條款寫「都是 Passed 或 NotExecuted、至少一筆 Passed」,對得上。 |
| 同時有 NotExecuted 與 Passed:兩個同名類別各一筆 | 沒證據(`_choice_cs_no_result` 回「分不出」),但表上沒有哪一列明確接住它(見第 1 條) | 預期值表有這一列,卻沒寫原因碼。 |
| 同時有 Failed 與 NotExecuted | 紅(第 2 列),不論 NotExecuted 在哪個類別 | 預期值表沒有這一列。S1 條款涵蓋它,結果對得上。 |

另外,把 Inconclusive、Timeout、Aborted、Error、Pending、Completed、Warning、NotRunnable、Disconnected、PassedButRunAborted、InProgress、空字串、小寫 `passed` 逐個放進單筆,都判紅。

我想到一個影響範圍較大的擔憂(第 1 條),但沒有具體失敗輸入可重現,所以不列成 finding,請編排者核對:NUnit 或 MSTest 把被略過的測試記成 NotExecuted 以外的值時,會被這條判紅規則擋成紅。計劃〈實務隱患〉已承認這一點,並把驗證留給 S3 手動做。

1. 判定表沒有一列明確接住「同名跨類別、有 Passed 也有 NotExecuted」
severity: minor
blocking: 否 — 括號補述能讓實作者推出 `not-executed`,但推出來的原因碼、說明文字和第 7 列的條件互相打架,實作者要自己猜。
引句:「綁的那支有筆、全部是 NotExecuted(含同名跨類別有被跳過的)→ 沒證據,原因碼 `not-executed`。」
- 輸入:只綁 `M5`,`N.ATests.M5` 是 NotExecuted,`N.BTests.M5` 是 Passed,結束碼 0。
- 第 2 列不中。第 3 列是 `all(...)`,有被跳過的那筆讓它不中。第 4、5 列不中(`limits` 為空、`files` 是 1)。第 6 列不中(有命中的筆)。第 7 列的條件是「全部是 NotExecuted」,這裡有一筆 Passed,字面上也不中。
- 只有第 7 列括號裡的「含同名跨類別有被跳過的」能把它撈進去,而且它的說明文字會變成 `_choice_cs_no_result` 的「分不出綁定的測試有沒有被執行…改綁類別.方法」,不是計劃寫的 `not-executed` 修法。
- 三個大類別各跑一次,輸出都是 `none` 加「falls off」(我的判定表沒有 else 才會落到這裡),證明表上這個組合沒有明確的歸屬。
- 預期值表第三列(`ATests.M5` Passed、`BTests.M5` NotExecuted)沒有寫原因碼。S5 的 `cs_reasons` 也沒有這個組合的列。
- 帳上記的原因碼(`not-executed` 還是別的)沒有規格可依。

2. 預期值表漏掉被點名的三種組合,也沒有「Passed 加 NotExecuted 同類別判綠」這個決定
severity: minor
blocking: 否 — S1 條款文字已涵蓋三種組合的判定,只是測試沒有表格可照著寫。
引句:「指令吞掉結束碼(rc 0),結果檔裡綁的 `M5` 一筆 Failed」
- 預期值表只有單筆 Failed 那一列。
- 把第 2 列改成「任一筆是 Failed」,所有表格列照樣綠,但 Error、Aborted、Timeout 等其他非 Passed 值會漏判成綠,變成假綠。
- 另一個隱含決定:同一類別的 Passed 加 NotExecuted(例如被略過的 Theory 資料列)判綠,表上沒寫,測試也不會釘住。
- 我用真樣本的 `Failed, NotExecuted, Passed, Passed` 組合實測,判紅。

3. 判定表的輸入沒列 profile 參數,綁中文方法名會被誤判成沒命中
severity: minor
blocking: 否 — 傳了 profile 就沒事,只是規格沒要求傳。
引句:「輸入是讀取配套在不在、`_choice_trx_read` 的回傳(`files`、`rows`、`limits`)與綁定名,命中的筆由它呼叫 `_choice_cs_bound_hit` 算。」
- `_choice_cs_bound_hit(bound, profile, cls, name)` 必須傳 C# 的 profile,否則 `_test_ref_method` 退回非 C# 路徑,只在 `_dotted_ident`(ASCII 識別字)成立時才切出方法段。
- 綁 `OrderTests.計算總額` 且 profile 是 None 時,整串被當成方法名,對不到結果檔裡的 `計算總額`,落成 `no-match`。w17 本身有這型樣本,目錄 `11-chinese-method`。
- file: `scripts/lumos:27848`(選擇點那批,位於工作樹 `/Users/enzo/harness/lumos-csharp-l2b`,提交 `cdd0f361d`)的 `_test_ref_method`,和 `scripts/lumos:29726` 的 `_choice_cs_bound_hit`。

4. `_ran_evidence_check` 的 C# 分支在正式路徑上是死碼,而且二元組表達不出紅
severity: minor
blocking: 否 — 正式路徑直接叫判定表,這個分支只有 S7 那一列測試會碰到。
引句:「已解析的結果是 None(沒有讀過)時判沒證據,說明與原因碼同 `no-reader`。」
- 範圍 1 說 `results` 迴圈對 C# 直接叫判定表,而主線 `scripts/lumos:78778` 是 `_ran_evidence_check` 唯一的正式呼叫端。所以 C# 帶 `read_results` 的分支正式路徑永遠走不到。
- 它回 `(判定是不是綠, 說明)`,沒有「紅」的位置,也沒有地方帶原因碼;文字卻寫「說明與原因碼同 `no-reader`」。
- 預期值表 S7 最後一列用關鍵字 `method="M5", parsed=None`,範圍 1 寫的是「加收方法名與已解析的結果兩個參數」,沒給名字。

5. 解析失敗的檔(半份、DTD、壞位元組)被當成不存在,說明講錯原因;主機當掉且結束碼被吞時也講錯
severity: minor
blocking: 否 — 這幾種都判沒證據,沒有假綠;錯在說明文字誤導人,方向偏安全。
引句:「`files` 是 0(結果夾裡一份可解析的結果檔都沒有)→ 沒證據,原因碼 `no-trx`。」
- 結果夾裡只有一份 .trx,被砍成一半(寫到一半被殺):`files=0`,判成 `no-trx`,說明教人「拿掉自帶的 `--logger`、`--results-directory`、測試在容器」,實際原因是檔案不完整。
- 帶 DTD 的 .trx、含非 UTF-8 位元組的 .trx 結果相同。UTF-16 帶 BOM 的、UTF-8 帶 BOM 的、不帶 BOM 的都能正常解析,不構成問題。
- w17 的 `07-stackoverflow-filter`:兩份 .trx 都是零筆,其中一份 `ResultSummary outcome="Failed"`。指令被 `|| true` 吞掉結束碼時走進 `no-match`,說明教人「核對綁定名」,實際是測試主機當掉,`ResultSummary` 沒有被讀。〈實務隱患〉只處理結束碼非 0 的情況。
- 同類:專案沒裝測試適配器、`dotnet test` 印 "No test is available" 且回 0,也會落在 `no-trx` 或 `no-match`,修法同樣講錯。
- 其他邊界的實測結果:空結果夾落 `no-trx`;巢狀 100000 層落 `over-limit`,但說明教「收窄篩選」,對深度上限沒用;結果夾裡塞帶 Passed 的夾具 .trx 而真實那份零筆時判綠,這一條計劃已承認,回頭條件是〈到期重看〉最後一行。

6. 事件只在沒有紅時才寫,`cs_reasons` 會少算,到期重看的數字有偏差
severity: minor
blocking: 否 — 影響的是量測,不影響判定。
引句:「這一筆裡有 C# 綁定證不出時帶兩欄:`lang`(值固定 `"csharp"`)與 `cs_reasons`」
- file: `scripts/lumos:79087`。`_bound_tests_check` 只要 `red` 非空,就記 `red-blocked` 或 `red-advisory` 並提早 return,後面的 `unfilterable` 事件根本不寫。
- 同一次推送一支 C# 綁定判紅、另一支 `no-trx`:帳上只有紅那筆,沒有 `cs_reasons`。
- 〈到期重看〉第一行要數的 `no-trx` 專案數、4 個日期,以及 RETIRE-IF 抽樣的 `unfilterable` 母體,都用這個欄位,混著紅的推送會被漏掉。計劃沒承認這個缺口。

7. 平台根的相對路徑沒定義根在 repo 外、或 repo 路徑含符號連結的寫法
severity: minor
blocking: 否 — 只在特定設定下才會碰到。
引句:「平台根是相對 repo 的路徑、用 `/` 分隔,等於 repo 根時寫 `.`」
- file: `scripts/lumos:6564`。平台的 `root` 是 `(repo_root / root_str).resolve()`,已解析符號連結。
- 平台設定 `"root": "../shared"`,或 repo 路徑本身經過符號連結(macOS 的 `/tmp` 對應 `/private/tmp`),取相對路徑會丟 `ValueError`。這發生在 `_bound_tests_check` 組帳的階段,測試已經跑完,閘會崩而不是記帳。
- 規格只寫了「等於 repo 根時寫 `.`」,沒說根在 repo 外時鍵怎麼寫。

8. `TreatNoTestsAsError` 提醒只認指令字串,`=false` 與 `.runsettings` 兩種情況會誤報或漏報
severity: minor
blocking: 否 — 提醒不擋,影響的是提示的準確度。
引句:「消費專案自訂的 C# 測試指令含 `TreatNoTestsAsError` 時,綁定測試閘提醒一行」
- 指令寫 `-- RunConfiguration.TreatNoTestsAsError=false` 時仍會印「篩選對不到的那個專案會回 1」,是誤報。
- 把這個設定放在 `.runsettings` 檔、用 `--settings x.runsettings` 帶進來,指令字串不含這個詞。多專案方案照樣回 1、判紅,閘不印提醒,人看到的是 `rc=1 …`。
- 兩種都是計劃沒處理的邊界。

9. 〈依賴項〉漏列 `_classify_test_refs` 的 profile 改動,而 `外層+內層.方法` 的寫法靠它才過靜態檢查
severity: minor
blocking: 否 — 前提是整批選擇點程式先合進主線,實作時會一併帶到;只是依賴清單不完整。
引句:「所以 `外層+內層.方法` 篩得到也比得中;`外層.內層.方法` 篩選對不到(dotnet 的全名是 `外層+內層.方法`),落 `no-match`,說明教人改寫」
- 主線 `scripts/lumos:78280` 的 `_classify_test_refs` 判 real 靠 `_dotted_ident(method)`,這個正規式只認 ASCII 識別字加 `.`。`外層+內層.方法` 含 `+`,主線會判 dangling,在真跑之前就被擋。
- 選擇點那批 `scripts/lumos:78778`(`cdd0f361d`)改成走 `_test_ref_method(method, profile_of(plat))`,`+` 才過得了。
- 〈依賴項〉只列了 `_test_ref_method` 與讀結果檔那幾支,沒有 `_classify_test_refs` 的 `profile_of` 這一步。
- 另外,範圍 1 用「〈要人裁〉第十二項的代裁清單不含它」把 `_ChoiceCsRun` 排除,卻同一段借了 `_choice_trx_limit_note`、`_CHOICE_TRX_NOT_FAILED`,兩者也不在第十二項列的那五個名字裡。排除理由套用不一致。

**已讀,無 finding 的節**
- 摘要。
- 白話。
- 為什麼。
- 〈用詞與出處〉。
- 〈回退〉:第 4 項列的條款編號與 S1 到 S10 一致;第 7 項描述的 REVISIT 與 RETIRE-IF 處理,和〈到期重看〉、〈不做〉對得上。
- 〈對不上〉。
- 〈原計劃條款對照〉。
- 〈舊否決比對〉。
- 〈審計修正紀錄〉。

**其他已核對**
- 內部引用都存在:S1 到 S10、〈要人裁〉七、十二、十三、十七、十八、`_NAME_COLLISION_TAG`、`_cl_ok_forward_re`(`scripts/hooks/pre-push:36`)、`_isolated_worktree_sweep`、`_BtProcs`、`_bt_run_workers`。
- 「不用 ThreadPoolExecutor,daemon 執行緒往外丟」和主線 `_run_bound_tests` 的描述一致。
- 說到 `_kill_run` 的 `extra_env`、`_choice_trx_read`、`_CHOICE_TRX_NOT_FAILED` 等,都在選擇點那批(`cdd0f361d`)存在,主線沒有,和計劃的標示一致。

**子一範圍:** 無。這輪沒有碰到共用清單已定案的 `TEST_METHOD_RE`、`_cs_test_attr_pattern()` 形狀。

**風險類(金流、對外送出、不可逆):**
- 金流:排除理由成立。
- 對外送出:排除理由成立。
- 不可逆:排除理由成立,殘骸只在暫存區,一天後由 `_isolated_worktree_sweep` 收。
- 守衛面(推送前的閘):這份就是改它,各類不確定來源(解析失敗檔、host 當掉、結束碼被吞)都落在「沒證據」或「紅」這一側,我沒找到能判綠的輸入,假綠風險只剩計劃已承認的 `.trx` 夾具缺口。

**圖譜鏡頭(`Systems/bound-tests-gate` 的 ★INVARIANT★「任一紅/懸空/偽證據/證不出跑過 → blocked」):** 這份設計不會破壞它。紅、沒證據、`no-reader` 這幾路在 `_bound_tests_check` 內仍走同樣的擋下路徑;`unfilterable` 擋或不擋的分流不變。

最嚴重 severity:minor;blocking 共 0 條。
