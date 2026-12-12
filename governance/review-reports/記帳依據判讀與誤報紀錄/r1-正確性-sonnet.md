severity: major

審查範圍:逐節讀完 spec。已對照 `scripts/lumos` 查證 `_visible_lines`、`_fence_regions`、`_report_severity_lines`、`_report_items`、`_fix_dispatch_base`、`_fix_ls_tree`、`_finding_seat_required_block`、`_review_yield_round`、`cmd_gov` 的 canary mapper、`_GOV_FIELD_TYPES`、`loop replay --freeze` 的閉包。也核對了證據包計劃的鍵名與編號算法。本席沒有建任何檔案,只讀了 repo。

**F1 S6 要核對證據包的 base,但範圍 2 沒有可比對的來源**
severity: major
blocking: 是——實作者照範圍 2 寫完,S6 與預期值表第四例過不了,或得自己編一個 base 來源,算出會做錯決定。
1. spec 位置:〈驗收條款〉S6、〈預期值表〉S6 第四例、〈範圍〉2。
2. S6 要求「證據包檔頭的 base 或 head 不是這個迴圈本輪凍結 patch 的範圍兩端」時記判不了。範圍 2 實際只核對三件事:`format`、`head` 等於派工單 `base_commit`、`base`/`head` 是 40 碼十六進位。`base` 沒有任何比對對象。
3. 輸入:head 對、base 錯的合法證據包。例如 base 是 head 的父提交,或是上一輪的 base。照範圍 2 這包全過,不記判不了。
4. 壞處:`file:` 的「不是 base..head 新增或修改的行」就用這個沒核對的 base 去 diff。base 設成 head 時 diff 為空,所有被改過的行都會被判成「有依據」。預期值表 S6 第四例「base 是上一輪範圍的合法證據包」也會因此判錯。
5. 佐證:
   - `scripts/lumos:24551`:`_fix_dispatch_base` 只回一個 `base_commit`(派工當下的 HEAD),沒有 merge-base。
   - `scripts/lumos:21327`:`cmd_canary` 的 `--snapshot` 凍結 patch 是另一個可能的來源,但 spec 沒讀它。

引句:「證據包檔頭的 base 或 head 不是這個迴圈本輪凍結 patch 的範圍兩端時也一樣」
引句:「`base`、`head` 都是 40 碼十六進位」

另外,`format` 版本不對、`head` 不是 40 碼兩種判不了情況,S6 與預期值表都沒列測試。

**F2 `repro:` 讀「下一個圍欄」:指定的函式分不出圍欄,而且沒綁在本條區塊內**
severity: major
blocking: 是——S5「沒附輸出圍欄應記沒依據」在跨條輸入下會判成「有」,指定的讀法也做不出來。
1. spec 位置:〈範圍〉1、S5。
2. spec 說用 `_visible_lines(keep_fenced=True)` 讀 `repro:` 的下一個圍欄。`keep_fenced=True` 只是把圍欄內的行混進結果,圍欄標記行被跳過,沒有任何「這行在圍欄內」的標記。實作者要靠 `_fence_regions` 另算區段,spec 沒提。
3. 輸入:第 1 條 `依據: repro: pytest -k x`,後面沒有圍欄;第 2 條 `severity:` 行之後有一個引程式碼的圍欄。「下一個圍欄」沒限制在本條區塊內,會讀到第 2 條的圍欄,第 1 條被記成 `has`。
4. 同一條裡 `repro:` 與輸出圍欄之間隔著別的敘述時也一樣,spec 沒定義「下一個」的距離。
5. 佐證:
   - `scripts/lumos:5501-5540`:`_scan` 的輸出只有 `(行號, 行)`,圍欄內外沒有區別。
   - `scripts/lumos:5544`:`_fence_regions` 才回區段。

引句:「例外是 `repro:` 要讀它下一個圍欄的內容(`_visible_lines(keep_fenced=True)` 那一份)」

**F3 `file:` 判法沒分檔案類型,也沒分「檔不在」與「git 呼叫失敗」**
severity: minor
blocking: 否——只影響少數輸入的判讀正確度,記帳照常寫入。
1. spec 位置:〈範圍〉2 的 `file:` 判法、S4。
2. spec 只寫「檔要在、行號在檔長內」。輸入 `` file: `scripts:3` ``(目錄):`git show <head>:scripts` 會印出 tree 清單,行數夠就被判「有」。符號連結指向的路徑,blob 內容是一行目標路徑,`:1` 也會過。
3. `git show` 因 head 提交不在本機物件庫、逾時或 git 失敗而回非 0 時,spec 的二分法(合格/沒依據)會把它記成「沒依據」。但 spec 只把整包證據包失效記成「判不了」,所以編排者會被提示「降成建議」。
4. `路徑:行號` 的行號形式也沒定義:`10-20`、`0`、前導零,各自判什麼不明。
5. 佐證:`scripts/lumos:24590` 附近的 `_fix_ls_tree` 已能回 `blob100644` / `link` / `tree` / `commit` / `None`,可直接判型別。它對「不在」與「git 失敗」都回 `None`,所以分類還要自己補。

**F4 新欄位實際有七個,生效日與開關只管「五個」**
severity: minor
blocking: 否——只是哪些迴圈要記誤報的口徑含糊,S13 的測試兩種做法都過。
1. spec 位置:〈範圍〉3、5、8、S13、〈回退〉。
2. 範圍 3 的五個欄位是 `basis_items`、`basis_total`、`basis_rev`、`evidence_path`、`evidence_sha256`。範圍 5 另加 `false_positives` 與 `false_positives_total`,共七個。
3. 範圍 8 與 S13 只寫「不寫五個新欄位任何一個」。生效前的代碼審迴圈、或 `review_basis.gate` 為 off 時,席報告有 `誤報:` 行會不會記進 `false_positives`,沒有答案。
4. 〈回退〉另寫「`gov --stats` 照讀誤報段」,暗示 off 時仍記誤報。兩種做法都過 S13,但統計口徑不同。

**F5 `clean` 條在 `basis_items` 裡沒有位置,條數口徑與截斷後的提示來源也沒定**
severity: minor
blocking: 否——都是欄位語意的空缺,實作者補一個解釋就能過 S8。
1. spec 位置:〈範圍〉1、3、4、S8。
2. `n` 序號讓 clean 佔位(與 `_report_items` 一致),但 `state` 只有 `has`、`none`、`undetermined` 三值。clean 條要不要寫進 `basis_items` 沒說。
3. `basis_total` 算不算 clean 也沒說,而 `_report_reported_count` 是排除 clean 的。S8 的「250 條」會因此有兩種數法。
4. 超過 200 筆時,〈範圍〉4 的提示是用完整清單算,還是用截斷後的 200 筆算,沒定。第 201 條起的沒依據 major 可能完全沒有提示。
5. 同一條有多行 `依據:`,一行判不了、一行沒依據,最終 `state` 取哪個,也沒定。

**F6 帳欄只限筆數,不限字串長度**
severity: minor
blocking: 否——正常報告不會觸發,但帳只能追加,寫壞改不回來。
1. spec 位置:〈範圍〉3、5、〈實務隱患〉最後一條「帳欄有上限」。
2. `basis_items[].why` 與 `false_positives[].why`(取自報告 `理由:` 文字)只限筆數(200、500),沒限長度。`誤報:` 行的理由若是數 MB 的長行,審查帳會多一整行同等大小的資料。
3. 載體會記兩筆,`loop replay --freeze` 又把整行原樣收進 golden 的 `rows`。
4. 佐證:`scripts/lumos:1441-1445`:golden 存的是原始整行與 `all_row_shas`。

**F7 「迴圈首筆帳」的語意沒定,與 spec 自稱照抄的先例不同**
severity: minor
blocking: 否——測試一跑就會暴露,實作者補一個解讀即可。
1. spec 位置:〈範圍〉8、S13。
2. 新開迴圈記第一筆時,帳上還沒有任何列。照字面讀「首筆帳讀不出時間當生效前」會讓每個新迴圈的第一席永遠不判。先例要處理這個情況。
3. 先例還處理了「帳上有壞時間的列、但也有好時間的列」。spec 寫「首筆帳讀不出時間時當生效前」,與先例的 `min(good)` 取法不同。
4. 佐證:`scripts/lumos:20885-20888`:`first = min(good) if good else (rec_k if not keys else None)`,帳上沒有任何一筆才看本筆。

**F8 密鑰去向清單每輪都會重印前一輪已處置的命中**
severity: minor
blocking: 否——只是印出的清單有雜訊,不擋記帳。
1. spec 位置:〈範圍〉6、S11。
2. 證據包範圍是 merge-base..HEAD 的完整範圍(證據包計劃範圍 1)。r1 席已用 `誤報:` 處置的密鑰命中,r2 的證據包仍然包含。
3. r2 的席多半審修補差異,不會再提到那個編號。r2 載體記帳讀的是「同一輪」報告,於是又把它印成沒去向。
4. 每輪都重印已處置的命中,清單的信號會被雜訊蓋掉。

**F9 `依據:` 與 `誤報:` 的格式寬嚴不一,寫法差一點就靜默記沒依據**
severity: minor
blocking: 否——派工詞能規定寫法,但出錯是靜默的,後果是錯誤提示。
1. spec 位置:〈範圍〉1、5。
2. 輸入:`依據:E…`(全形冒號)、`**依據:** E…`(粗體)、`1. 依據:`(編號)。每種都只會被判成沒依據。
3. 提示文字是「降成建議」,沒依據的 minor 會被這樣處置。
4. 〈範圍〉1 允許 `-`、`*`、`+` 列表符號,〈範圍〉5 的 `誤報:` 只寫「行首開頭」,兩者不一致。
5. 對照:`severity:` 寫錯格式會在正規化時被擋下並要求修正,依據判讀則什麼都不擋、只印提示。

**F10 判讀的 git 呼叫沒有逾時,〈實務隱患〉的資源一條漏了 git**
severity: minor
blocking: 否——只在極端大範圍時出現,實作時補逾時即可。
1. spec 位置:〈實務隱患〉的資源一條、〈不做〉最後一條「依據判讀任何錯誤都只印說明」。
2. 資源一條只提報告與證據包的單檔讀取。實際上每筆 `file:` 與 `rule:Projects/…#S<n>` 都要 `git show <head>:…`,還要一次 `git diff base..head`。
3. 範圍含大型產生檔時,diff 輸出沒有上限,也沒有逾時。spec 說「判讀不擋記帳」,但卡住的子程序會直接擋住記帳。
4. 佐證:`scripts/lumos:13228` 附近的 `_nodehome_git` 帶逾時,可以沿用,spec 沒提。

**F11 與總綱子計劃摘要對「新欄位進不進凍結閉包」互相矛盾**
severity: minor
blocking: 否——本份的說法與程式一致,但總綱兩處寫反了,實作者讀總綱會被誤導。
1. 本份 spec 的〈範圍〉3 與〈不做〉第一條說新欄位隨整行進閉包。
2. 總綱拆分第 2 項寫「新欄位不進凍結閉包」,〈不做〉也寫「新帳欄不進凍結閉包」。
3. 程式:`loop replay --freeze` 收整行,所以本份是對的。
4. 佐證:`scripts/lumos:1441-1445`:golden 存 `rows` 原始整行與 `all_row_shas`。
5. 總綱檔 `docs/lumos-toolchain-knowledge/Projects/證據先行代碼審_計劃.md` 第 88、107 行與此矛盾。

**各節已讀結論**
- 〈白話〉、〈為什麼〉、〈舊否決比對〉、〈回退〉、〈不做〉、〈依據來源〉:已讀,無 finding。
- 內部交叉引用:〈舊否決比對〉、文末回頭條件、範圍 1 到 8、S1 到 S13 都存在。總綱 d1、d4 到 d7 也存在。
- 〈範圍〉1 區塊切分:只用 severity 行切,與 `_report_items` 的序號口徑一致。`依據:` 必須以行首開頭,所以「引句行不算」「總結句行不算」的排除是多餘的,不造成錯誤。
- 程式名核對:`_SEV_SUMMARY_LINE_RE`、`_clause_rows_noindex`(回 `id='S3'` 形式)、`_STACK_QUESTION_SPECS`(各棧清單每題有 `id`)、`_PITFALL_QUESTIONS`、`_FINDING_SEAT_SINCE`、`_finding_seat_since_key`、`_loop_ts_key`、`_note_lint_config`、`_review_yield_round`、`_GOV_FIELD_TYPES`、canary mapper,全都存在。
- `--evidence`、`review_basis.gate`、`_REVIEW_BASIS_SINCE`、`_review_basis_config` 目前都不存在,屬待實作。

**實務隱患逐類**
- 併發:不新增共用狀態。證據包是唯讀,載體最後記由既有規則保證。無額外隱患。
- 守衛面(判讀影響編排者放不放行):〈實務隱患〉的處理站得住,閘不改、S7 驗判定相同。
- 不可逆:帳只能追加。字串長度沒限制,見 F6。
- 對外送出、金流:已排除成立,只讀本機。
- 自我治理:只記與印,不改判準,站得住。唯一例外是 F1 的 base 缺口,會讓判讀本身判錯。

**固定席節點判斷**
- `Systems/loop-convergence-recording`:不影響。本計劃只在記帳處多寫欄位,不改讀帳規則與逐輪判定。
- `Systems/reversibility-governance-ledger`:不影響。本計劃沒碰寫帳的原子追加、檔尾換行補齊,新欄位只加進型別登記表。但 F6 的過長整行會讓每筆審查帳變大。

總結:最嚴重等級 major,blocking 共 2 條
