severity: major

這輪我沒有逐條跑出重現指令。下面各條的佐證都是讀程式與對照 spec 得來的。

## 逐節讀過、無 finding 的段落
已讀:front matter 與 d1–d5、白話、為什麼、PRIOR-ART/RETIRE-IF、範圍 4 與 5 的主文、回退、已裁、不做、舊否決比對、依據來源,都沒有新的 finding(範圍 4 的資安去向另見 F7)。已核對:`HOOK_BUDGET["dispatch-lens-hook.py"]` 是 60,內層比例 0.7,所以約 42 秒;`_home_cache_read/_write` 存在;`_LENS_TEXT_MAX` 是 24000;鏡頭快取的預設有效期 1200 秒;`_REPLAY_ENGINE_REV`、`_FINDING_SEAT_SINCE`、`report-normalize --items` 也都存在。

## 固定席節點逐條判
- `Issues/hook卸載殘留註冊`、`Systems/hook逾時預算`:不影響。spec 沒有新增 hook 註冊,只重用現有 60 秒預算,並明說證據包不在 hook 內現場跑。
- `Systems/lumos-cli-lifecycle` 的 ★INVARIANT★(re-inject 只覆蓋 sentinel 之間的內容):不影響,spec 不碰 CLAUDE.md 注入。
- `Systems/lumos-cli-read` 的 ★INVARIANT★(search 排除 superseded):不影響,spec 不碰 search。
- `Systems/測試假綠形態` 的 ★INVARIANT★(還原翻紅釘要配前置斷言):不影響。但 S7–S25 實作時要各自帶「現場成立」的前置斷言。
- `Systems/design-loop` 的處置閘第五步(審材要是 .md 計劃):不影響,本計劃是 .md。但 spec 往處置閘加的新步驟會牽動第九步,見 F2。
- `Systems/codex-harness`、`Systems/csharp規則包`:舊否決比對已涵蓋,不影響。

## 實務隱患逐類
- 對外送出:站不住,見 F6。
- 自我治理:站不住,見 F1、F2、F7。
- 不可逆:站不住。warn 期不寫帳,而 block 期要讀「帳上記的依據狀態」,這兩者的銜接是空的,見 F1。
- 金流:無,spec 不碰付款與點數,「已排除」成立。

---

**F1 依據判讀沒有「原報條目→發現 id」的對應來源,S7、S17 寫不出確定行為**

severity: major
blocking: 是——實作者拿不到「哪條原報 minor/major 沒依據」就無從實作 S7、S17,或會憑猜測自造對應。

1. 範圍 3 說依據「以 `report-normalize --items` 列的序號為準」,是一條原報條目一個依據。
2. 同段又說「判讀結果在記帳時寫進帳(每個發現 id 一個依據狀態)」。條目序號到發現 id 的橋,現況只有載體的 `--finding-source`。
3. `_minor_release_check` 在 `scripts/lumos:41536` 對沒帶 `finding_sources` 的載體直接 skip。
4. `_mr_refs` 在 `scripts/lumos:41555` 起的迴圈中,要求來源的 id 必須在 `findings_set` 裡,所以 refuted-set 的 id 掛不上來源。
5. 具體場景:一輪全是 minor,沒帶 `--finding-source`。spec 沒說「依據判讀開 block 時 `--finding-source` 變必填」。這時 S7「原報 minor 沒依據」對不到任何 id,沒辦法寫「沒依據」。
6. S17 的「不在 findings-set、也不在 refuted-set」那一列更糟:這條 major 沒有 id,gate 不知道它存在。
7. spec 沒說對應從哪來,也沒說判讀要不要擋記帳。

引句:「判讀結果在記帳時寫進帳(每個發現 id 一個依據狀態),處置閘與回放讀帳上記的結果,不讀當下的設定。」

佐證:
- file: `scripts/lumos:41536` 的 `載體沒帶逐條來源` 分支回 skip。
- file: `scripts/lumos:41555` `_mr_refs` 對不在 F 的 id 報錯。

---

**F2 「沒依據的 minor 自動放行」與既有逐條放行核對(第九步)和 blocker 輪規則衝突,而 spec 寫「不改」**

severity: major
blocking: 是——同一輪出現「沒依據的 major 重現不到」加「沒依據的 minor」時,依 spec 做出的系統過不了自己的閘。

1. spec 說沒依據的 major 重現不到就列進 refuted-set,又說沒依據的 minor 由處置閘「當已放行」。
2. 處置集合步驟要求 `FO|AC == F`,且 accepted 要有理由。這在 `scripts/lumos:41867` 附近。
3. 同一處規定,輪內有 major 席時 accepted 必須帶 `finding_sources` 走第九步。
4. 第九步的 `_mr_major_errs`(`scripts/lumos:41486` 起)要求每條原報 major 都被折入的 id 指到。
5. refuted-set 的 id 不在發現清單,所以那條被 refuted 的原報 major 沒人指到,第九步 fail。
6. 既有計劃 `Projects/代碼審minor解綁_計劃.md:51` 與 S6 就是這樣定的:有原報 major 重現不到時,這輪不能走逐條放行,照舊全折。
7. 所以具體場景是:seat A 報 major、沒依據、MISS;seat B 報 minor、沒依據。依 spec 後者要自動放行,依既有核對後者必須折,放行不被接受。
8. blocker 輪另一處:accepted 必須為空。spec 沒說自動放行的 minor 在這兩種輪次怎麼處理。
9. S17 第二列的「可過」只在 accepted 為空時成立。
10. 這與 spec 自己「沿用代碼審minor解綁既有的核對,不改」互相矛盾。

引句:「沿用代碼審minor解綁既有的核對,不改」

佐證:
- file: `scripts/lumos:41867`:`FO | AC != F`、blocker 輪 accepted 為空、major 輪 accepted 要有 `finding_sources`。
- file: `docs/lumos-toolchain-knowledge/Projects/代碼審minor解綁_計劃.md:51`:refuted 的原報 major 一定沒人指,第 4 點擋下。

---

**F3 證據包段上限(總上限的一半)加圖譜段「照舊用原本的上限」,與既有的整段總量上限衝突,S19「圖譜固定席不被截」做不到**

severity: major
blocking: 是——照 spec 實作,證據包長度一變,圖譜固定席就被尾端截掉,S19 會紅,或要偷改總上限。

1. 既有 `cmd_dispatch_lens` 對整段 `_text` 呼叫 `_lens_text_cap(_text, tail=_asks)`(`scripts/lumos:78479`)。
2. 這個上限是 24000 字,從尾端截,並在「讀快取」時再截一次(`scripts/lumos:78346`)。
3. spec 的算術:證據包段上限 12000,圖譜段「照舊」24000,合計可達 36000,超過整段總上限。
4. 證據包排最前,所以超額時被截掉的是尾端的圖譜固定席與必答題。
5. 「兩段各自截、不互擠」在整段上限仍存在時無法成立。
6. spec 沒說要提高整段上限,還是讓圖譜段改用「總上限減證據包實際用量」。
7. 範圍 2 也沒說與 `_LENS_TEXT_MAX` 的 r7、r8 設定(每席派工詞都背這份)的取捨。

引句:「圖譜段照舊用原本的上限,兩段各自截、不互擠」

佐證:
- file: `scripts/lumos:78479`、`scripts/lumos:77392`、`scripts/lumos:77403`(`_lens_text_cap` 對整段尾端截)。

---

**F4 席位看到的證據包(讀快取)與判依據用的 rN-evidence.json 可能是兩份不同的證據包**

severity: major
blocking: 是——席位引用的 E 編號可能不在判依據那份檔裡,真問題會被誤降成「沒依據」。

1. 範圍 2 說「派工當下編排者把同一份存進」`rN-evidence.json`。
2. 但每席派工詞是 `dispatch-lens` 各自「對證據包只讀快取」組出來的。
3. 含「沒檢查」的快取只有 20 分鐘。
4. 具體時序:T0 暖出含沒檢查的包;編排者在 T0+5 分存卷證並派 seat 1–5;T0+25 分派 seat 6。快取已過期,seat 6 的派工詞是「證據包沒附上」。
5. 反向時序:快取過期且下一次暖鏡頭重跑時,掃描逾時不穩定,第二份包的條目不同,E 編號集合與卷證那份不同。
6. 判依據只讀卷證那份,所以 seat 6 引用的新編號走 S8 的「當成沒依據」。
7. 若該條是 major,走 F2 的 refuted-set 路徑。
8. spec 沒規定派工詞要從卷證那份讀,也沒規定同一輪內的席位共用一份。

引句:「lumos 組字時對證據包只讀快取、不現場跑掃描」

佐證:
- file: `scripts/lumos:76662`:`_lens_cache_read` 預設 `ttl_sec=1200`。
- file: `scripts/lumos:78346`:快取命中時直接回快取內容。

---

**F5 證據包段與鏡頭快取的邊界沒寫:段被烘進快取文字就會讓「沒附上」的說明過期**

severity: minor
blocking: 否——只造成一次派工的提示過期或失準,可由編排者重暖,不產生錯誤帳。

1. 鏡頭快取的檔名鍵是 `_lens_cache_path(root, base_sha, head_sha, extra=_disp_key)`(`scripts/lumos:78346` 前一段),不含證據包鍵。
2. 範圍 2 說證據包另開背景行程暖,與鏡頭暖機並行。
3. 若實作把證據包段(含「證據包沒附上」那行)加進快取的 `text`,場景是:鏡頭快取在 T 寫入時證據包還沒好,於是烘進「沒附上」,證據包在 T+30 秒好了。之後 20 分鐘內命中鏡頭快取的派工,看到的仍是「沒附上」。
4. spec 沒要求證據包段在快取命中後才組、也沒說快取要不要把證據包鍵加進檔名鍵。S5 和 S4 只測單次。

引句:「產生時機沿用派審前「暖鏡頭」那一步,但另開背景行程、不佔鏡頭的等待時間」

佐證:
- file: `scripts/lumos:78346`:命中快取就直接 `print(cached["text"])`。

---

**F6 密鑰命中的切片「前後各 5 行」只遮命中那行,鄰近未命中的秘密會進派工詞與已提交的卷證**

severity: major
blocking: 是——實作會把 head 已刪掉的檔的鄰近明文行寫進證據包。這份檔會進派工詞,也會被提交進 repo 與推送。

1. 場景:第一個提交放 `.env`,其中 10 行是 `API_KEY`、`DB_PASSWORD` 等,gitleaks 只命中 3 行;第二個提交刪掉 `.env`。
2. 證據包對每筆命中,取「命中所在提交那一版」的檔,附命中行與前後各 5 行。命中行整行遮罩,而且依實務隱患,「同切片裡命中密鑰掃描的其他行」也換成遮罩。
3. 沒被 gitleaks 認出的鄰行(自訂格式的密碼、`token=` 沒命中規則)原樣進切片。
4. 這些行在 head 已經不存在,審查席本來不會讀到,所以隱患節寫的「審查席本來就會讀到這些檔,不新增曝露面」不適用這類切片(隱患節自己承認「可能是 head 已刪的內容」)。
5. 範圍 1 要求把證據包存進卷證 `rN-evidence.json`(跟席報告一起被提交進 repo)。
6. 於是被刪掉的秘密鄰行進了 git 歷史,也送到子代理與外部模型。
7. S14 的預期值只驗「那串假密鑰」不出現,沒覆蓋「鄰行的其他明文」。

引句:「所以這類切片只附遮罩後的那一行與前後各 5 行、命中那行整行遮罩」

佐證:
- file: `scripts/lumos:20111` 附近沒有現成的切片遮罩工具可沿用(`secret-scan` 還在分支 `csharp-sec-b`,主線沒有 `cmd_secret_scan`)。

---

**F7 「資安證據每筆要有去向」沒說看哪些輪,與判定輪常是單席 delta 輪衝突;筆數上限也沒有**

severity: major
blocking: 是——S11、S21 的「同輪」落在 delta 輪時,實作者無法確定預期;筆數一多就變成永遠判不過。

1. 既有 `_disposal_security_step` 的 docstring 寫明「看整個迴圈不是每一輪(判定輪常是只派一席的 delta 輪)」(`scripts/lumos:41389`)。
2. spec 的 S21 要求「同輪所有席報告」都沒處理才判不過。S11 要求「記帳席名不同的另一席」複核。
3. 沒說 `rN-evidence.json` 的範圍是整份 base..head,還是該輪 delta。
4. 若每輪重算整份,delta 輪的單席要重新處置前幾輪已處置過的所有資安筆,還要另一席複核。
5. 若只含 delta,早輪的資安命中在判定輪不在包裡,永遠沒人再看,S21 就在判定輪空轉。
6. 範圍 4 沒有任何一次處置可以涵蓋多筆的批次寫法。證據包也沒有筆數上限(密鑰掃描涵蓋範圍內每個提交)。
7. 具體場景:vendored 資料夾裡 1000 筆密鑰命中,每筆都要有一行 `誤報:`,每筆還要另一席一行 `複核:`。
8. 唯一的出口是把 `review_basis.gate` 設成 off。

引句:「資安來源(密鑰、資安掃描)的每一筆證據都要有去向:某席把它報成發現,或判誤報;沒去向的處置閘判不過。」

佐證:
- file: `scripts/lumos:41389`:`_disposal_security_step` 的 docstring 寫判定輪常是 delta 輪。
- file: `scripts/lumos:41867`:處置步驟只讀 `latest`(判定輪)的列。

---

**F8 鎖檔「逾時上限」沒有定義,接手動作沒有原子性**

severity: minor
blocking: 否——最壞結果是同範圍多跑一次掃描,不會寫錯帳。

1. 範圍 2 的鎖檔時限是「掃描逾時上限加 60 秒」。
2. 新增告警閘可宣告多條命令,各有自己的逾時,spec 沒說「掃描逾時上限」是單條上限還是加總。
3. S25 只測「只有一個程序跑」與「過期鎖被接手」,沒測兩個程序同時看到同一把過期鎖的情形。
4. 若接手寫成「刪鎖、再建鎖」,兩個接手者可能互相刪對方剛建的鎖,兩個都開始掃描。
5. 「剛好到時限」也沒指定 `>` 還是 `>=`。

引句:「同一範圍同時有兩個會談暖鏡頭時用鎖檔只讓一個產生」

佐證:
- file: `scripts/lumos:76673`:`_home_cache_write` 只提供原子寫檔,沒有現成的鎖檔函式可套。

---

**F9 `evidence-pack` 的邊界輸入沒有規定:base 等於 head、base 不在主線、零筆**

severity: minor
blocking: 否——只是行為不確定,不會造成錯帳。

1. 既有 `dispatch-lens` 對 base==head 回 rc 2 的「empty_range」,對 base 不在主線回 rc 4(`scripts/lumos:78325` 起)。
2. spec 沒說 `lumos evidence-pack` 遇到同樣輸入怎麼辦,也沒說零筆時 `rN-evidence.json` 是空陣列還是不存。
3. S8 的「載體帳記 rN-evidence.json 不存在……記帳應擋下(回 2)」若在零筆或空範圍時沒存檔,會把正常空輪擋掉。
4. spec 也沒說證據包的範圍要不要跟 `dispatch-lens` 一樣只信主線可達的 base,以及快取鍵用的是解析後的 sha 還是字面 `HEAD`。

引句:「把現有工具的結果收成一份結構化證據包」

佐證:
- file: `scripts/lumos:78325`:`base_not_mainline` 與 `empty_range` 的擋法。

---

**F10 `gov --stats` 的前後兩段沒定義空段與缺 token 的輸出**

severity: minor
blocking: 否——只影響統計輸出,不擋推送。

1. S13 要印每席 token 中位數與折入數。`--tokens` 是選填。
2. 某個 90 天窗內零筆有 tokens 的席時,中位數沒有定義。spec 沒說印「—」還是略過。
3. 折入數「取載體那筆的 folded_set 條數」,沒載體的迴圈(例如 vacuous 的零發現輪)算 0 還是排除,沒寫。
4. 生效日 `_REVIEW_BASIS_SINCE` 是「依據判讀」的生效日,而 token 比較要比的是「證據包上線前後」。`evidence_pack.gate` 與 `review_basis.gate` 是兩個獨立開關,warn 期的帳也算在「後」那段。
5. RETIRE-IF 用「每席 token 中位數」判撤除,這個口徑問題會讓撤除判斷失準。

引句:「`gov --stats` 讀審查帳算每席中位數,折入數取載體那筆的 folded_set 條數」

佐證:
- file: `scripts/lumos:41486`:現行載體選取是「恰一筆帶 findings_set 的列」,無載體的輪沒有 `folded_set`。

---

總結:最嚴重等級 major,blocking 共 5 條(F1、F2、F3、F4、F6、F7 之中標 blocking 是的共 6 條,以下以編號為準:F1、F2、F3、F4、F6、F7 共 6 條)。

更正:blocking 共 6 條,即 F1、F2、F3、F4、F6、F7。

總結:最嚴重等級 major,blocking 共 6 條
