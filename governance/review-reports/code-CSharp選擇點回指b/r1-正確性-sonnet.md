severity: minor

審查範圍是 r1-pack-L1.patch 全文,整份讀完。我只找到一條 minor,沒有 major 或 blocker。

## 發現

1. 帶引號的 `none` 被擋,而且訊息說「設成(沒有值)」,使用者看不出該怎麼改。
   - 輸入:`run_cmd = dotnet test --blame-hang-timeout 5m --blame-hang-dump-type "none"`,單引號寫法 `'none'` 也一樣。
   - 路徑:`_choice_cs_cmd_problem` 的取值正規式 `(?:(?:\s+|=|:)([A-Za-z0-9_-]*))?` 遇到引號只收到空字串,`mm.group(1) or None` 變成 `None`。這一筆被算進 `bad`,於是印出「設成 `(沒有值)`(不是 none)」。
   - 我實跑確認:兩個輸入都回傳這句訊息。使用者明明寫了 none,卻被告知沒有值,這條路上沒有「拿掉引號」的提示。
   - 擋下的方向是多擋,不會放過危險寫法,所以只算 minor。程式註解已承認「只會多擋」,缺的是訊息指引。
severity: minor
   blocking: 否
   引句:「vals = [mm.group(1) or None for mm in re.finditer(_CHOICE_CS_OPT_L + re.escape("--blame-hang-dump-type") + _CHOICE_CS_OPT_R」
   file: `/Users/enzo/harness/lumos-csharp-l2/scripts/lumos:30002`(行號為近似值,以引句為準)

## 逐題走查,判為正確的部分

**結果檔歸因(鏡頭 4)**
- 判定順序照計劃:編譯錯誤行,再沒有結果,再離開碼 0 判存活,最後才是同名弱證據與歸因。
- 同名:只綁方法名、基準那次跑到兩個以上類別時,一律走 `killed_unattributed`,不會判殺掉。
- 被跳過:綁定的那支全是 NotExecuted 時判 `error`,不會判存活。離開碼 0 時 `why` 不會被清掉。
- 被清掉的情況:離開碼非 0、有結果、且有別支失敗,這時才落到弱證據。
- 參數化:一筆跳過、一筆通過算有被執行,存活;一筆跳過、一筆失敗判殺掉。測試對得上。
- 綁定名對到兩個類別的情形:`all` 與 `any` 的分流正確。基準那次已用 `base_why` 先擋下同名有被跳過的情況,壞法那次不會因此誤判。
- 結果檔解析:我造了 trx 實測,DTD 被拒收(`files` 為 0)。結果筆數、單檔大小、合計大小的上限都有記進 `limits` 並帶進原因。結果的 testId 對不到 UnitTest 時,只會產生空名稱的失敗列,走未歸因弱證據,不會丟例外。

**資源與例外**
- `_ChoiceCsRun.run` 的暫存結果資料夾在 `finally` 刪除,逾時、中斷、例外都收得到。
- 被期限壓小的逾時,是在檔案還原之後才呼叫 `_choice_cs_halt`,所以不會留髒檔。
- `_kill_run` 的 `extra_env` 蓋在 `_choice_shard_scrub_env()` 回傳的新字典上,不會污染 `os.environ`。
- 非 UTF-8 的 C# 檔記為 `drifted`;非 C# 檔照舊往外丟例外,與改動前一致。
- `_platform_declares` 接住了 `TypeError` 與 `RecursionError`。

**基準快取的風險點**
- 我先懷疑合併快篩或準備物件會繞過 `cr.baseline`,先寫入 `baselines[cmd]`,導致後面 `cr.info[cmd]["seen"]` 丟 `KeyError`。
- 查證:`_choice_merge_shape` 只認 Gradle 指令,dotnet 指令回 None,所以合併快篩不啟用。C# 那一列的 `coverage` 與 `compile_batch` 都是 False,準備物件不會量基準,`_InfectPrep` 也要求 Gradle 形狀。
- 所以目前不可達,不報。
- 這個前提只靠語言表的欄位維持。日後若有人放寬合併形狀,這裡會 `KeyError`。

**C# 字串剝除**
- 我實跑了逐字字串、內插字串、原始字串、字元 `'"'`、空字串、跳脫引號、`$$"""`、四個引號,結果都合理。
- 掃描是線性的,沒有回溯風險。

**換行**
- 整檔 CRLF 時寫回 CRLF;混用或有落單 CR 時寫成 LF。
- BOM 在解碼、編碼間保留。
- 寫到一半被中斷只會損壞隔離工作樹,原檔不受影響。

**新舊互讀**
- 新程式讀舊帳:`cs_why` 與 `compile_error` 都是選填鍵,有條件才寫入,`--json` 輸出會過濾 `_cs_why`。這部分舊帳讀得過。
- 舊程式讀新紀錄:我沒走完,這條不下結論。

**測試品質**
- `t_cs_choice_fix2_bound_skipped` 與 `t_cs_choice_fix3_same_name_skipped` 各有反例對照(離開碼 0、沒有失敗列、全跳過)。判準來自真實樣本庫,不是把實作重寫一次。
- `t_cs_choice_newlines` 涵蓋 CRLF、落單 CR、BOM。
- `_cs_strip_spans` 沒有獨立的單元測試,只經 `_choice_strip` 與整合路徑間接涵蓋。我手測沒有找到會壞的輸入,所以不列發現。

**時間鏡頭**
- `_CHOICE_SINCE_CSHARP` 的常數宣告與比對邏輯不在這個包的 hunk 內,我沒有用台北凌晨 1 點走一遍,這條不下結論。

## manifest 與圖譜

- **manifest 4 條 pitfalls-builtin**:我無法逐條判定。`/tmp/lumos-seat-staging/…/manifest-builtin.json` 被席位守衛擋下(Read 與 Bash 都拒絕),所以沒有讀到內容。需要的話請編排者把內容貼進派工詞再判。
- **圖譜鏡頭**:派工詞寫明這次沒附固定席節點(鏡頭計算超時),所以沒有殘留段可逐條答,這一項略過。
- **角色卡(be-api-compat、be-authz)**:這份 diff 是單檔 CLI,沒有新增或改動的對外端點、欄位或授權檢查,兩題都不適用。

severity: minor
