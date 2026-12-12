severity: major

我讀完整份 spec,並對照了 `scripts/lumos`。我沒有改 repo,也沒有跑 `git commit` 等操作。

**F1 中位數與 `:g` 格式化遇到大整數會讓 `gov` 整個當掉**
severity: major
blocking: 是——實作者照字面做出來,手改帳上放一筆大整數 tokens,`lumos gov --stats` 就會丟例外中止,不能只靠回傳碼不變來收尾。
引句:「只有 `tokens` 是非負整數(不是布林)的列算進 token 中位數,其他值(沒有、字串、負數)那列不算 token 但照算那一輪」
1. 範圍 4 把 `tokens` 的有效值定成「非負整數(不是布林)」,沒有上限。範圍 5 只說要印「中位數」,沒說怎麼算、怎麼印。
2. 範圍 4 自己承認 `tokens` 不在 `_GOV_FIELD_TYPES`,讀帳不會擋怪值。`canary record --tokens` 只擋負數,沒有上限(`scripts/lumos:21021-21026`)。手改帳可以放 `10**400` 這種數。
3. `json.loads` 對 400 位數的整數能解析,所以這筆會被當成合法 tokens。我實測兩種做法都在帳上有兩筆 `10**400` 時丟 `OverflowError`:
   - `statistics.median([10**400, 10**400])`:偶數筆時中位數是兩數相加再除以 2,結果超出浮點範圍。
   - `f"{10**400:g}"`:專案現有的印法 `f"{statistics.median(xs):g}{unit}"`(`scripts/lumos:19160`)用了 `:g`,`:g` 會把整數轉成浮點。
4. `cmd_gov` 呼叫 `_render_gov_stats` 時沒有 try 包住(`scripts/lumos:20016`),例外會一路冒到 `gov` 外面。spec 的 S1–S5 沒有任何一條用巨大整數、也沒有奇數筆的邊界案例,所以紅綠測試抓不到。
5. 另外,超過 4300 位的整數在 `json.loads` 階段就拋 `ValueError`,而 `_drift_jsonl_iter` 會吞掉這個例外,整列被略過。這部分不當機,但那筆席帳靜默消失,這份計劃也沒有任何地方提到。
佐證:
- file: `scripts/lumos:19154-19160`:同檔 `_render_gov_choice` 的 `med()` 就是這個會出事的寫法。
- file: `scripts/lumos:21021-21026`:`canary record --tokens` 只擋負數。

**F2 去重與「tokens 有效才算」的先後順序沒寫,同鍵兩筆 tokens 不同時算出的數字不確定**
severity: minor
blocking: 否——這會改變數字,但只在同一席同一份報告記了兩筆、而且 tokens 不一致時才發生,實作者隨便挑一種也只是印出的中位數略有出入,不會做出壞系統。
引句:「同一迴圈、同一輪、同一席、同一份報告(`report_sha256`)的多筆帳只算一次 token」
1. 範圍 4 寫「同一迴圈、同一輪、同一席、同一份報告的多筆帳只算一次 token」,又寫「只有 tokens 是非負整數的列算進 token 中位數」。
2. 兩句都沒說先去重還是先濾 tokens,也沒說同鍵兩筆 tokens 值不同時留哪一筆。
3. 具體場景:同鍵先留痕一筆 `tokens:"500"`(字串),再當載體一筆 `tokens:1000`。
   - 先去重並留第一筆:這一席 token 被丟掉。
   - 先濾 tokens 再去重:算 1000。
4. 範圍 4 說去重照 `_review_yield_round`,但那支是先到先留(`seen` 集合,`scripts/lumos:20364-20375`)。它的鍵是 `(auditor, report_sha256)`,沒有 sha 時 `(auditor, None)` 也會被去重。範圍 4 卻寫「沒有 `report_sha256` 的列不去重、各算一筆」,跟引用的先例相反,理由沒交代。S4 只測了同值 1000 與 1000、以及兩筆各 400 的無 sha 案例。
佐證:
- file: `scripts/lumos:20364-20375`。
- 實測帳(`docs/.canary-log.jsonl`)有 2005 筆帶 `tokens`、全是整數。其中 15 筆帶 loop 而沒有 `report_sha256`,所以無 sha 的列會真的被各算一筆。

**F3 「代碼審」的判準寫成「`_roster_kind` 不是 design」,會把 `None`(未定)的舊迴圈名也算進來**
severity: minor
blocking: 否——只影響歷史上極少數開頭是 `code` 但沒有連字號的迴圈,數字略有汙染,可修一個比較式。
引句:「只算代碼審迴圈(`_roster_kind(<迴圈>)` 不是 `"design"` 的」
1. 範圍 3 寫「`_roster_kind(<迴圈>)` 不是 `"design"` 的」,同一句卻說「只算代碼審迴圈」。
2. `_roster_kind` 有三個回傳值:`code`、`None`、`design`。`None` 是 `code` 開頭但沒有連字號的歷史迴圈,例如 `codestage`(`scripts/lumos:23875-23882`)。
3. 「不是 design」會把 `None` 的算進去,跟「只算代碼審」矛盾。這些迴圈的審查沒有證據包機制,上線後會因為沒有 `evidence_path` 被排除,但上線前那段會被混進去,兩段不可比,正是範圍 3 想避免的。
4. `loop` 欄位的型別是 `str | None`。呼叫 `_roster_kind(None)` 會丟 `AttributeError`。範圍 3 雖然寫「帶 `--loop`」,但沒說要先判非空字串。
佐證:
- file: `scripts/lumos:23875-23882`。
- file: `scripts/lumos:19656-19660`:`loop` 是 `(str, type(None))`。

**F4 「同一輪」的鍵沒處理 `round` 欄位的混型別,也沒說跨切點的輪怎麼歸屬**
severity: minor
blocking: 否——只有手改帳或跨切點的那一兩輪會被歸錯,但歸屬規則必須在實作前定好,否則兩段的樣本數不是「幾輪」的穩定定義。
引句:「切點前 90 天內、帶 `--loop` 與 `--round` 的代碼審帳」
1. `round` 的合法型別是 `str | int | None`(`scripts/lumos:19662`)。範圍 3 和 4 都用「同一輪(迴圈加輪次)」當鍵,但沒說 `1` 與 `"1"` 是不是同一輪。若不統一,S3「同一輪至少一筆帶 `evidence_path`」會被拆成兩輪,其中一半被誤排除。實測帳上 `round` 全是字串或 `None`,所以目前只有手改帳會踩到。
2. 範圍 3 的上線前和上線後是用每一列的時間切(「切點前 90 天內」「切點後 90 天內」),但輪卻是用「同一輪至少有一筆帶 evidence_path」來判。當一輪的席帳在切點前、載體帳在切點後(或反過來),折入數取自載體,席 token 取自席帳,兩者落在不同的段。
3. 這份計劃沒定義輪的時間以哪一列為準,所以 5 的「幾輪」樣本數不穩定。
佐證:
- file: `scripts/lumos:19662`。
- file: `scripts/lumos:41362-41380`:`_disposal_round_groups` 對 `round` 直接呼叫 `.startswith`,int 型別會當掉。這是既有缺陷,但說明現有程式沒統一過 round 型別,新段必須自己處理。

**F5 切點常數與時間比較的細節沒寫,切點格式不對時行為不明**
severity: minor
blocking: 否——切點常數由另一份計劃定義,這份只引用,但「用 `_loop_ts_key` 比」這句沒說切點本身怎麼轉成秒數。
引句:「時間用 `_loop_ts_key` 比,讀不出時間的列不算。」
1. 範圍 2 引用 `_REVIEW_BASIS_SINCE` 與環境變數 `LUMOS_REVIEW_BASIS_SINCE`,範圍 3 說「時間用 `_loop_ts_key` 比」。
2. `_loop_ts_key` 只吃帶時區的 ISO 時間字串,沒帶時區就回 `None`(`scripts/lumos:22326-22345`)。如果切點常數是 `2026-12-11` 這種純日期,或環境變數給了一個沒帶時區或格式錯誤的值,結果是 `None`。
3. spec 沒說這時要「整段印不出來」還是「退回字串比對」或「丟例外」,也沒說 `None` 切點時,上線前/後兩段怎麼劃分。
4. 另外 `--since 0` 的情境:範圍 2 已排除這段吃 `--since`,所以不影響,這點是安全的。
佐證:
- file: `scripts/lumos:22326-22345`。

**F6 `gov <節點> --stats` 與統計段的關係沒寫**
severity: minor
blocking: 否——只影響縮限到單一節點時這段印出的數字是否「全庫」,不影響閘。
引句:「這一段不吃 `gov --stats` 的 `--since`(預設 90 天)篩過的列」
1. 範圍 2 說統計段從 `cmd_gov` 讀帳映射、套 `--since` 之前留的那份審查帳列來算。節點篩選(`ded = [r for r in ded if q in r["nodes"]]`)作用在 `ded`,這份留存列不經過。
2. canary 映射的列 `nodes` 本來就是空陣列,所以節點篩選不會剔除它們。但 `_render_gov_stats` 會印「提醒:已縮限到 X 這一篇,以下數字只看它,不是全庫」(`scripts/lumos:19363-19375`)。
3. 若新段照字面實作、不看 `node`,那行提醒底下就印了全庫的每席 token,跟那行提醒自相矛盾。spec 沒寫這段在有 `node` 時要不要印、印的話要不要加註。
佐證:
- file: `scripts/lumos:19363-19375`。
- file: `scripts/lumos:20004-20018`:`gov --stats` 在節點縮限時的呼叫端。

**F7 `evidence_path` 的有效值沒定義**
severity: minor
blocking: 否——只影響手改帳的邊緣,但 S3 的「帶 evidence_path」要一個機械判準。
引句:「後者由 [[Projects/記帳依據判讀與誤報紀錄_計劃]] 寫進帳;沒有就是 None」
1. 範圍 1 說映射帶出 `evidence_path`,「沒有就是 None」。範圍 3 說「至少有一筆帶 `evidence_path`」。
2. `evidence_path` 不在 `_GOV_FIELD_TYPES`,手改帳上它可以是空字串、`0`、`false`、清單。spec 沒說「帶」是「不是 None」還是「是非空字串」。
3. 若用「不是 None」,空字串或 `false` 也會讓那一輪被算進上線後,汙染上線後的樣本。
佐證:
- file: `scripts/lumos:19656-19720`:`evidence_path` 不在型別表內,沒有讀帳時的擋。

**各節檢核**
- 白話、為什麼、PRIOR-ART、RETIRE-IF:已讀,無 finding。
- 範圍 1(映射多帶兩欄):canary 映射現況沒有 `tokens` 與 `evidence_path`(`scripts/lumos:19857-19875`),spec 的「現在沒帶出」屬實,無 finding。
- 範圍 2(不重讀檔):`load` 只讀一次,只要映射時另存一份即可,可行;唯一缺口見 F5、F6。
- 驗收條款與預期值表:S2 沒有 `--since 0`,但該段本來就不吃 `--since`,無 finding。S1–S5 沒有巨大整數或奇數筆案例(見 F1)。
- 實務隱患的各風險類:
  - 自我治理:站得住,只量 tokens 與折入數。
  - 數字可信度:印樣本數的處理站得住,但沒涵蓋 F1 的當機路徑。
  - 對外送出、不可逆、金流:已排除的理由成立(只讀帳、不寫帳)。
  - 資源:「整份審查帳讀一次(目前約兩千筆)」不準,實測 `docs/.canary-log.jsonl` 是 8225 行、約 9MB。這個量級對一次讀取沒有影響,不構成 finding,只提醒數字別照抄。
  - 併發(帳在寫入時被讀、尾端半行):`_drift_jsonl_iter` 逐行容錯,壞行略過,spec 沒新增寫入,無 finding。
- 回退:只印不擋,拿掉那段即可,站得住。
- 依據來源:對照存在,無 finding。
- 內部引用:`related` 與正文引用的筆記都存在(機械 refcheck 已涵蓋),無 finding。
- 固定席節點(`Systems/reversibility-governance-ledger`):這份只讀帳、不改帳欄,所以不影響該節點宣稱的行為與合約。

總結:最嚴重等級 major,blocking 共 1 條
