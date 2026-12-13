severity: major

我把規格逐節讀完,函式、常數和旗標都對照程式現況查過。下面 8 條發現,7 條是 major、1 條是 minor。

**F1. 「判讀不擋記帳」只在三種失敗上寫明,其餘寫法會讓記帳當場失敗,而且「檔不在」和「git 失敗」分不開**
severity: major
blocking: 是 — 實作者照字面寫,證據包形狀怪或 git 出錯時記帳會直接崩,或把判讀失敗記成「沒依據」,編排者因此把真發現降級。
1. 對應段落:範圍 2 的末句、〈不做〉第三條「不擋記帳:依據判讀任何錯誤都只印說明」、S6。
2. 規格只列了四種「判不了」,都是證據包本身的問題:沒帶、被擋、不是合法 JSON、三項核對不過。下面這些輸入沒有處理規則:
   - `items` 不是 list,或其中的元素不是 dict。
   - `id` 是 list,拿去做成員比對會丟 `TypeError`。
   - 1 MB 的深層巢狀 `[[[…` 讓 `json.loads` 丟 `RecursionError`。
   - 規格沒有要求「整段判讀包 `except Exception`,出錯一律記判不了」。
3. `file:` 要用 head 的樹跑 `git show <head>:<路徑>`,現成的 `_nodehome_git` 對下面三種情況全回 `None`:路徑不在樹裡、git 逾時(預設 20 秒)、git 回傳碼不是 0。規格只規定「檔不在」記「沒依據」,沒說 git 失敗記什麼。
   - 結果是 head 物件缺失(淺複製)或逾時,會被記成「沒依據」。
   - 範圍 4 接著印「沒依據的 major 先重現再降」,真發現可能因此被降級。
   - 這是守衛面最糟的方向:判讀出錯,編排者放掉了真發現。
4. 規格沒有為這些情況寫「判不了」分支,也沒有對應測試。
5. 佐證:
   - file: `/Users/enzo/harness/lumos-evidence-first-design/scripts/lumos:54211` 的 `_nodehome_git`,returncode 不是 0 就回 `None`。
   - file: `/Users/enzo/harness/lumos-evidence-first-design/scripts/lumos:24551` 的 `_fix_dispatch_base` 明確寫了 `except (OSError, ValueError, RecursionError)`,可見這個坑是已知的。

**F2. S6 要求核對 base,範圍 2 只核對 head,base 只驗是 40 碼十六進位**
severity: major
blocking: 是 — 條款和內文互相矛盾,實作者只能猜一邊,兩種猜法都有洞。
引句:「證據包檔頭的 base 或 head 不是這個迴圈本輪凍結 patch 的範圍兩端時也一樣」
1. 範圍 2 的核對只有:`format`、`head` 等於派工單的 `base_commit`、`base` 與 `head` 都是 40 碼十六進位。
2. 程式裡只有 head 的來源:`_fix_dispatch_base` 只回 `base_commit`,也就是凍結 patch 的頭。base 端沒有可比對的來源。
3. 所以 S6 的預期值表「base 是上一輪範圍的合法證據包」那一列,其實是靠 head 不等才擋到,base 端根本沒被驗。
4. base 沒驗的後果,在 `file:` 判法的「那一行不是 base..head 新增或修改的行」直接出現:
   - `base` 等於 `head` 時 diff 為空,任何 `file:行號` 都算「有依據」。
   - `base` 設成不存在的 40 碼時,git diff 失敗,結果見 F1。
5. 要嘛規格說明 base 從哪裡取得並比對,要嘛把 S6 的「base」拿掉。
6. 佐證:file: `/Users/enzo/harness/lumos-evidence-first-design/scripts/lumos:24551` 只回 `base_commit`。證據包計劃第 44 行寫的是核對「dispatch-lens 算出的範圍兩端」,本計劃沒有同等的來源。

**F3. `repro:` 的「下一個圍欄」無法用規格指定的 `_visible_lines(keep_fenced=True)` 判出來**
severity: major
blocking: 是 — 按規格寫,S5「有指令沒輸出應判沒依據」會失敗。
1. 對應段落:範圍 1 末段、S5。
2. `keep_fenced=True` 只是把圍欄內的行混進輸出,連圍欄開始與結束的標記行本身都略過,回傳是 `(行號, 行)`,沒有任何邊界資訊。
3. 具體輸入:`repro: pytest x` 後面接一段說明文字,再接一個與 repro 無關的程式碼圍欄。從可見行裡看不出哪行是圍欄內容,也就分不出「repro 後面緊接圍欄」和「很遠以後的某個圍欄」。
4. 沒圍欄時,後面的散文行會被當成「輸出」,於是 S5 的「沒附輸出圍欄 → 沒依據」會判成有依據。
5. 規格也沒說「下一個」是緊鄰,還是區塊內任何一個圍欄都算。
6. 要判這個得用 `_fence_regions`(給圍欄起訖行索引),規格指名了錯的函式。
7. 佐證:file: `/Users/enzo/harness/lumos-evidence-first-design/scripts/lumos:5501` 的 `_visible_lines`:`if i == start or i == end or not keep_fenced: continue`,標記行永遠不輸出。`_fence_regions`(同檔約 5535 行)才回區段。

**F4. 迴圈的第一筆記帳沒有「首筆帳」可讀,生效日判斷在這裡有歧義**
severity: major
blocking: 是 — 實作者照字面寫,每個新迴圈第一席的判讀會被靜默丟掉,帳本只追加,補不回來。
1. 對應段落:範圍 8:「比的是迴圈首筆帳的 `ts`(`_loop_ts_key`);首筆帳讀不出時間時當生效前(不判)」。
2. 每個迴圈的第一次記帳,帳上沒有任何列(`_lrows` 為空),「首筆帳」就是正要寫的這一筆。規格沒說這時看本筆的 `ts`。
3. 照字面「讀不出就當生效前」,第一席永遠不判、不寫五個欄位,第二席起才判。
4. 既有的 `--finding-seat` 做法明確處理了這點,規格說「比照」卻沒帶過來:「帳上沒有任何一筆才看本筆」,而且「首筆」定義成帳上時間最早的一筆,不是檔案順序第一筆。
5. 規格也沒說「首筆帳」是按檔案順序還是按最小時間。
6. 佐證:file: `/Users/enzo/harness/lumos-evidence-first-design/scripts/lumos:20880`:`first = min(good) if good else (rec_k if not keys else None)`。

**F5. 〈實務隱患〉宣稱「帳欄有上限」,但只限了筆數,字串長度沒限,而且 `理由` 會被複製到每個編號上**
severity: major
blocking: 是 — 帳本只追加、不可逆,這個放大會永久寫進帳,還會被複製進黃金檔。
1. 對應段落:範圍 5 和範圍 3 的上限、實務隱患「資源:… 帳欄有上限」。
2. 輸入:席報告寫一行 `誤報: E…, E…(共 500 個編號)理由:<很長的一句>`,理由長 10 KB。
   - 規格要求「逐個編號記進帳」,每筆物件都帶 `why`,於是同一段理由被複製 500 次,約 5 MB 寫進一個帳列。
   - 報告大小沒有上限。
   - `basis_items[].why` 同樣沒有長度上限。
3. 這種帳列會有三個影響:
   - 同一份報告通常記兩筆帳(留痕一筆、載體一筆),大小翻倍。
   - 每個讀帳入口(例如 `loop next`、`gov`)都要整本讀進來。
   - 回放凍結會把整列原文放進黃金檔:`"rows": raw`,也就是被提交進 git。
4. 另外,席報告有上萬條發現時,「最多 200 筆」是取前 200 筆,規格沒寫要優先保留 major 和沒依據的。事後人工抽查看到的反而是前面的 `has`,最需要看的被截掉了。`basis_total` 只知道總數,不知道哪些被截。
5. 規格要補:每個 `why` 與誤報理由的長度上限、重複編號去重、截斷時 major 與 none 優先保留。
6. 佐證:file: `/Users/enzo/harness/lumos-evidence-first-design/scripts/lumos:1440` 附近,凍結 verdict 帶 `"rows": raw`。

**F6. 每條發現各跑一次 git 與條款解析,沒有任何快取或總量上限,上限只管寫進帳的筆數**
severity: major
blocking: 是 — 記帳時間會隨報告條數線性變慢,最壞情況是逾時加上滿屏提示。
1. 對應段落:範圍 2 的 `file:` 與 `rule:` 判法、範圍 4。
2. 報告有 10,000 條、每條 `file:` 指向不同檔案時:
   - 規格要求逐條 `git show <head>:<路徑>`,另外要判「是不是 base..head 新增或修改的行」,但沒說 diff 是整份取一次還是逐檔取。
   - 每個子程序最多 20 秒,最壞情況下單單這一段就是十幾萬秒。
3. `rule: Projects/<計劃>#S<n>` 每條都要 `git show` 那份計劃再跑 `_clause_rows_noindex`(完整解析條款)。同一份計劃被 10,000 條重複引用就重複解析 10,000 次。
4. `file:` 指向超大檔(例如 2 GB 的 blob)或二進位檔:`_nodehome_git` 把整個輸出讀進記憶體,規格沒有大小上限,也沒說二進位檔怎麼數行。
5. 規格沒說判讀有沒有總條數或總時間上限,上限 200 只管寫進帳的筆數。
6. 提示印幾次沒寫。S9 說「各自的處理提示」,可以讀成每條各一行,會有 10,000 行。
7. 規格該寫:依檔案與計劃快取、取 diff 一次、blob 大小上限、判讀預算逾時後後面的條目記判不了。
8. 佐證:file: `/Users/enzo/harness/lumos-evidence-first-design/scripts/lumos:54211`,`_nodehome_git` 預設逾時 20 秒,回傳 `r.stdout` 全文。

**F7. 密鑰去向清單可能「假乾淨」,而且只印一次,不留在帳上**
severity: major
blocking: 是 — 這是 d7 唯一的機械保證,出事的方向是「編排者以為都處理完了」。
1. 對應段落:範圍 6、範圍 2 的證據包鍵名清單、S11。
2. 規格只讀證據包的 `format`、`base`、`head`、`items`,不讀來源狀態列。證據包計劃明寫了兩種情況:
   - 密鑰命中最多 2000 筆,超過的靠狀態列記「另有 N 筆沒寫進來」。
   - `secret-scan` 狀態是 `timeout`、`error`、`not-installed` 時,證據包記「資安沒掃到」,`items` 裡零筆命中。
3. 兩種情況下,本計劃的清單都是空的或缺漏的,卻沒有任何訊息。編排者看到空清單會以為沒有未處置的密鑰。
4. 清單只在載體記帳那一刻印一次,沒有存進任何帳欄,也沒有可以重印的唯讀指令。帳列已經追加成功、但輸出遺失(程序被中斷、對話被壓縮)時,資訊就丟了。重記同一輪會被「載體最後記」那條擋。
5. 載體記帳時是「讀同一輪已記帳的所有席報告」,沒有規定要不要核對那些報告的 sha256(帳上有 `report_sha256`)。兩個會談同時記帳,載體看到的席集合可能不完整,清單可能多列已被處置的。
6. 實務隱患只列「守衛面、不可逆、自我治理」,沒有任何一條處理併發、載體看到不完整席集合、輸出遺失這類情況。
7. 佐證:證據包計劃第 37 行(來源狀態列、2000 筆上限、「另有 N 筆」)和第 46 行(`secret-scan --json` 狀態不是 `scanned` 或 `nothing` 時標「資安沒掃到」)。

**F8. `gov --stats` 的 canary mapper 只做頂層型別檢查,`false_positives` 內部元素壞了會讓整個 gov 當掉**
severity: minor
blocking: 否 — 要壞帳才觸發,而且影響的是統計工具,不影響記帳或閘;但規格該補一句元素檢查。
1. 對應段落:範圍 3 和範圍 5(型別登記)、範圍 7(mapper)。
2. `_GOV_FIELD_TYPES` 只檢查頂層型別。`false_positives: (list,)` 無法擋 `["x"]` 這種元素不是 dict 的情況。
3. `cmd_gov` 的 mapper 只接 `(ValueError, KeyError)`。後面對元素做 `.get`,碰到字串元素會丟 `AttributeError`,整個 `gov` 崩潰。
4. 既有的 `finding_sources`、`finding_seats`、`pairs` 都在 `_gov_event_types_ok` 裡額外檢查元素,就是為了避免這個。規格沒要求為新欄位照做。
5. 佐證:file: `/Users/enzo/harness/lumos-evidence-first-design/scripts/lumos:19715`(`_gov_event_types_ok`)和 `/Users/enzo/harness/lumos-evidence-first-design/scripts/lumos:19775` 的 `except (ValueError, KeyError)`。

### 檔案讀取的附帶疑慮(併入 F1 一起處理)
1. 規格沒說證據包的 `evidence_sha256` 是對「已解析的那份位元組」算的。既有的 `--report`、`--snapshot`、`--intake` 迴圈會把驗證時的雜湊和之後的重新雜湊比對,`--evidence` 沒在那個迴圈裡。
2. 證據包在解析途中被換掉時,帳上記的雜湊可能跟判讀依據的內容不一致。這個空窗只影響審計欄位。
3. 超過 1 MB 的證據包記成判不了,但規格寫「讀得到時才寫路徑與雜湊」。要不要為了寫這個雜湊去讀完整個超大檔,規格沒說。
4. 派工單注入的標記行帶 sha256(證據包計劃第 44 行)。這份計劃只收 `--evidence <路徑>`,不要求跟那個 sha 比對,所以記帳時用的證據包是否就是席位看到的那份,沒有驗。

### 逐節與固定席對照
- 〈白話〉〈為什麼〉〈舊否決比對〉〈範圍〉1、3、4、5、8、〈驗收條款〉、〈預期值表〉、〈回退〉、〈不做〉、〈依據來源〉:已讀,除上述各條外沒有別的 finding。
- 內部交叉引用:`d1` 到 `d7`、範圍編號、`S1` 到 `S13` 都指得到。
- 引用的函式與常數都存在:`_report_severity_lines`、`_visible_lines`、`_SEV_SUMMARY_LINE_RE`、`_fix_dispatch_base`、`_clause_rows_noindex`、`_GOV_FIELD_TYPES`、`_FINDING_SEAT_SINCE`、`_finding_seat_since_key`、`_roster_kind`、`_note_lint_config`、`_review_yield_round`、`_STACK_QUESTION_SPECS`、`_PITFALL_QUESTIONS`、`_loop_ts_key`。`_review_basis_config` 是新函式。
- 風險類:
  - 金流、對外送出:已排除的理由站得住,只讀本機檔案。
  - 正式環境不可逆:帳本只追加,見 F5 和 F4。
  - 自我治理:見 F1、F2、F7。
  - 守衛面:見 F1 和 F7。
- 回退:開關 off 能真的退。判讀停止、不寫欄位。已寫的帳列因為閘不讀新欄位而不影響判定,但已寫入的肥大帳列退不掉(F5)。
- 固定席節點(`Systems/loop-convergence-recording`、`Systems/reversibility-governance-ledger`):0 條合約、0 份計劃,這份設計不影響它們宣稱的行為。這份設計沒有改處置閘、凍結判定、回放的判定邏輯。凍結閉包只收 `report` 與 `snapshot` 兩個路徑,新增的 `evidence_path` 不進閉包,凍結不受影響。

總結:最嚴重等級 major,blocking 共 7 條
