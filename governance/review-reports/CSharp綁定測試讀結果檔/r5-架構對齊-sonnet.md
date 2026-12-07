severity: major

結論用白話講:名字清理放在讀結果檔那一處,位置是對的,沒有另起一套比對。但差異有兩個洞。一是「線性」的宣稱漏算了重複次數,二是落點與回退沒有交代這次改了選擇點那批已在主線的函式。

## 1. 分層與依賴方向:對齊,但有一處效能宣稱不成立

- 讀者與比對的分工是:`_choice_trx_read` 讀檔並產出 `(類別, 方法, 結果)` 列,`_choice_cs_bound_hit` 只比名字。
- 程式位置:
  - 讀者 `_choice_trx_read`:file: `scripts/lumos:29726`
  - 比對 `_choice_cs_bound_hit`:file: `scripts/lumos:29819`
  - `_choice_cs_seen`:file: `scripts/lumos:29811`
- 三處吃同一份 `rows`:`_choice_cs_no_result` 在 `scripts/lumos:29784`,`_choice_cs_judge` 在 `scripts/lumos:29858`,`_choice_cs_seen` 在 `scripts/lumos:29946`。
- 在讀檔那一處清理,三個讀者一次受益,沒有跨層直呼。
- 整字相等沒動,綁定名側的 `+` 換 `.` 也沒動。S11 各列我逐列推過,都對得上:
  - `ns.Foo<Int32>+Bar` 變成 `ns.Foo+Bar`,綁 `Bar.G` 和 `Foo.Bar.G` 都中。
  - `Param10(1)` 變成 `Param10`,不中 `Param`。

**finding 1**
severity: major
blocking: 是
引句:「掃描一遍、線性,名字長度已受單檔上限約束。」
引句:「兩個名字各過一次同一支正規化函式」
說明:計劃說線性,漏算了重複次數。
- 現行程式每筆 `UnitTestResult` 各產一列:`out["rows"] += [(*st.defs.get(tid, ("", "")), oc) for tid, oc in st.results]`。
  - file: `scripts/lumos:29726`(`_choice_trx_read` 內)
  - file: `scripts/lumos:29689`(`_TrxStream.defs`)
- 同一個 `UnitTest` 的名字可以被很多筆結果引用。單檔上限 `_CHOICE_MERGE_FILE_MAX` 是 8MB(file: `scripts/lumos:30513`),結果筆數上限 `_SECEV_FACTS_MAX` 是 100000(file: `scripts/lumos:9072`)。
- 一個幾 MB 的 `name` 加上幾萬筆引用它的結果,純 Python 逐字元掃描會變成約「名字長度 × 筆數」,不是線性,會讓讀結果檔卡死。這是從程式推出來的,沒有實際跑過。
- 鄰居的做法是限長或用 C 層函式:
  - `_tg_skip_generic` 有 `_TG_MAX_GENERIC_CHARS = 400` 並用 `find`/`count`:file: `scripts/lumos:58401`、`scripts/lumos:58280`
  - `_rg_balanced` 的說明寫著深巢狀不能變平方級:file: `scripts/lumos:57522`
- 建議:每個 `UnitTest` 定義只清理一次,放在 `_TrxStream` 收 `defs` 時,或快取;再加名字長度上限,超過就當不成對、取第一個括號之前的那段。

## 2. 命名與錯誤處理:大致對齊

- 錯誤處理對齊:`_choice_trx_read` 的契約是「不丟例外、壞的當作沒有」(file: `scripts/lumos:29726` 的說明)。括號不成對時取第一個括號之前,比不中就落 `no-match`,是 fail-closed,跟鄰居一致。
- 命名:`_cs_trx_name_norm` 的 `_cs_trx_` 前綴跟本計劃自己的 `_cs_trx_run`、`_cs_lang_row` 一致。repo 裡 `_cs_*` 現有函式是掃 C# 原始碼(file: `scripts/lumos:7234`、`scripts/lumos:7270`),兩種前綴都有人用,計劃已寫「名字照實作定」,不算不對齊。

**finding 2**
severity: minor
blocking: 否
引句:「雙引號內的括號不算、反斜線跳過下一個字元」
說明:掃描規則只涵蓋雙引號,NUnit 參數若是字元字面值(例如 `')'`)深度會算錯。
- 這時退路「取第一個括號之前」剛好救回正確結果,所以結果沒錯,只是靠退路而不是靠規則。
- 「反斜線跳過下一個字元」沒說是不是只在引號內。

**finding 3**
severity: minor
blocking: 否
引句:「放在讀檔那一處、不放 `_choice_cs_bound_hit`」
說明:清理只套在結果檔一側,綁定名一側不清理。
- `_test_ref_method` 容許句子式測試名(file: `scripts/lumos:27931`)。句子式的綁定名若帶括號,就比不中,落 `no-match`。
- 這是 fail-closed 且罕見,計劃沒提,只是不對稱,建議補一句說明。

## 3. 第二種做法:不算另起爐灶,但沒寫為什麼不借

- repo 裡有幾支括號掃描,但沒有一支能直接用:
  - `_rg_balanced`(file: `scripts/lumos:57522`):只找對應右括號,字串要先剝掉。
  - `_tg_skip_generic`(file: `scripts/lumos:58401`):只處理 `<`,同一行、限 400 字。
  - `_ns_paren_groups_only`(file: `scripts/lumos:55175`):只判整串是不是括號群。
  - `_drift_parens_balanced`(file: `scripts/lumos:66259`):只回成對與否。
- 計劃要的是「兩種括號共用深度、引號內不算、不成對時取第一個括號之前」,現有函式都沒有。所以新寫一支不算第二種做法,沒有 major。
- 但 PRIOR-ART 與〈依據來源〉那一列只引 NUnit 文件和實測,沒寫查過這些現有掃描函式、為什麼不借。這是對未查證宣稱的觀察,建議補一句。

## 4. 落點合不合理:不對齊

**finding 4**
severity: major
blocking: 是
引句:「選擇點那批不另改。改完選擇點那批既有的 `t_cs_choice_*` 測試要照綠」
引句:「選擇點那批同受益」
說明:這次改的是選擇點那批已在主線的 `_choice_trx_read`,會影響它的所有讀者,但落點、回退、落地順序都沒交代。
- 正規化只出現在範圍 1 那一條(snapshot 第 83 行),以及驗證與隱患的補述。
- 〈逐篇寫回什麼(r4 A3)〉那張清單沒寫這件事要寫進哪一篇。依本計劃的寫法,最合理是 `Systems/guard-kill`(選擇點那批讀結果檔的家,`lands_in` 已有),另在 `Systems/bound-tests-gate` 留連結。
- 〈落地順序〉「共用函式與兩處測試」那條(snapshot 第 137 行)列了 `_cs_trx_run`、`_cs_lang_row`,沒列「改 `_choice_trx_read` 與新增名字清理函式」。
- 「落點與代價(0b 裁示)」寫選擇點那批不另改,這次名字清理卻改了那批的函式行為,兩處互相矛盾。要嘛 0b 裁示補一句例外,要嘛在選擇點回指那份計劃留一筆指回來。
- 〈回退〉各項沒有名字清理。只退綁定測試那一半時,清理會留在選擇點那批的函式裡。這點我判不準,請編排者確認。
- 測試 `t_bound_tests_cs_trx_name_normalize` 已列在 S11,但沒列進〈落地順序〉的測試清單。

⚠ 判不準交編排者:
- 選擇點那批現有的 `t_cs_choice_*` 測試夾具裡,我 grep 沒找到名字帶括號的樣本,所以「應照綠」大概成立。
- `_choice_cs_judge` 的說明文字會把失敗的測試名 `類別.方法` 印給人看(file: `scripts/lumos:29863`),清理後 `Param(1)` 會變成 `Param`,資訊變少。這是行為變化,計劃沒提。

不對齊共 4 條,其中 major 2 條。

我沒有改任何檔,也沒有動紅線內的工作樹。臨時目錄已用指定的字面指令刪除。引句已逐條用 grep 在 r5-snapshot.md 驗過,各出現 1 次。
