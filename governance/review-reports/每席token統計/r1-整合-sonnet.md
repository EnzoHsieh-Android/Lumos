severity: major

**F1 乾淨輪被排除,折入數中位數會偏高**
severity: major
blocking: 是——「每輪折入數中位數」是總綱撤除條件的判讀依據,實作者照字面做出的數字會系統性偏高,且折入量一降就量不出來。
引句:「`folded_set` 不是清單或沒有載體的輪不算」
- 段落:範圍 5「折入數取那一輪載體的 `folded_set` 條數,載體照 `_review_yield_round` 認:那一輪第一筆帶 `findings_set` 的帳;`folded_set` 不是清單或沒有載體的輪不算」。
- 問題:
  1. 載體條件是 `r.get("findings_set")`,空清單 `[]` 為假,沒有發現的乾淨輪因此「沒有載體」。
  2. 照範圍 5 字面,這類輪整輪不進折入數樣本,等於折入數 0 的輪被丟掉。
  3. 既有程式對同一情況的處理相反。`_cap_hint_round` 把「沒載體、但各席 `findings` 全是 0」的輪算成折入 0、已記帳。
  4. 範圍 5 沒有引用或複製這條規則。
  5. 總綱撤除條件看「折入數掉三成以上」。折入量下降時,新增的乾淨輪恰好被排除,中位數不會跟著降,條件就失去判別力。
- 佐證:
  - file: `scripts/lumos:20378`(`_review_yield_round` 用 `findings_set` 真值認載體)。
  - file: `scripts/lumos:20428`(`_cap_hint_round` 的 `elif all(... findings == 0)` 分支記 `folded, recorded = 0, True`)。
  - 實查 `docs/.canary-log.jsonl` 的代碼審輪:共 1103 輪,其中 88 輪無載體,88 輪裡有 47 輪是各席 `findings` 全為 0 的乾淨輪,約佔無載體輪的 53%。

**F2 統計段的插入位置沒定,S2 情境會被「窗口內無資料」提前 return 吃掉**
severity: major
blocking: 是——S2 的輸入就是這個情境,照最自然的位置(`_render_gov_stats` 尾端)實作會讓條款紅燈,或讓安靜窗口下整段消失。
引句:「之前,另留一份審查帳的列給這一段用,不重讀檔,才看得到上線前那 90 天」
- 段落:範圍 2(「`cmd_gov` 在套 `--since` 篩選之前,另留一份審查帳的列給這一段用」)、驗收條款 S2、`gov --stats --node` 等其他旗標。
- 問題:
  1. 範圍 2 只說在 `cmd_gov` 另留一份列,沒說怎麼傳進 `_render_gov_stats`,也沒說統計段印在哪個位置。
  2. `_render_gov_stats` 的簽名沒有承載這份列的參數,spec 沒提要加參數。
  3. `_render_gov_stats` 開頭有 `if not ded and not rows: print("  窗口內無資料"); return`。S2 的輸入是 `--since 30` 而唯一一筆審查帳在 60 天前,窗口內沒有列,函式在這裡就 return。
  4. 實作者若把新段落放在函式尾端(跟「審查有沒有用」同區),上線前那格永遠印不出來。放在 return 之前則 spec 沒交代。
  5. `--node X` 時,傳進函式的 `_raw` 會被 `stem(node) in r["nodes"]` 過濾。canary 列的 `nodes` 恆為 `[]`,所以 `_raw` 裡沒有任何 canary 列。若新段落改吃 `_raw`,整段為空。
  6. 若新段落吃另留那份列,`--node` 的提醒行寫「以下數字只看它,不是全庫」,卻接一段全庫數字。spec 沒說該段在 `--node` 下印、不印,或標註。
- 佐證:
  - file: `scripts/lumos:19374`(`not ded and not rows` 提前 return)。
  - file: `scripts/lumos:20015`(`_raw` 吃 node 縮限)。
  - file: `scripts/lumos:20016`(`_render_gov_stats` 唯一呼叫點)。
  - file: `scripts/lumos:19889`(`--since` 篩選那一行)。
  - 既有測試 `scripts/test_lumos.py:110723`、`scripts/test_lumos.py:180391` 用 `lambda rows, ded, *a, **k` 或 `render.call_args.args[0]` 取列,所以多一個 kwarg 不會壞它們。

**F3 「上線後」的時間窗與跨切點的輪沒有定義**
severity: minor
blocking: 否——數字會差一些,但不會做出壞系統。
引句:「切點後 90 天內、**同一輪(迴圈加輪次)至少有一筆帶 `evidence_path`** 的輪」
- 段落:範圍 3「上線前 = 切點前 90 天內……上線後 = 切點後 90 天內」。
- 問題:
  1. 「切點後 90 天內」可讀成「切點到切點加 90 天」,也可讀成「最近 90 天裡切點之後的部分」。
  2. RETIRE-IF 是證據包上線滿六個月才判讀,兩種讀法在那時給出不同的樣本。
  3. 時間是逐列用 `_loop_ts_key` 比,而「上線後」的資格是逐輪(同輪至少一筆有 `evidence_path`)。一輪的席帳若跨切點,切點前的列進上線前、切點後的列進上線後,同一輪被切成兩邊。
  4. 條款 S2、S3 都沒有釘住這兩點。
- 佐證:範圍 3 全文;`scripts/lumos:22326`(`_loop_ts_key` 逐列回秒數,沒有輪層級的時間定義)。

**F4 「代碼審」判法會把兩種歷史迴圈名(`_roster_kind` 回 None)算成代碼審**
severity: minor
blocking: 否——只是上線前樣本多混了少數舊輪。
引句:「`_roster_kind(<迴圈>)` 不是 `"design"` 的」
- 段落:範圍 3「`_roster_kind(<迴圈>)` 不是 `"design"` 的」。
- 問題:
  1. `_roster_kind` 回三值:`"code"`、`None`、`"design"`。
  2. `None` 是以 `code` 開頭但不帶連字號的歷史迴圈。
  3. 「不是 design」會把 `None` 也算進代碼審,但依據判讀只在代碼審寫 `evidence_path`,spec 自己的理由(兩段才可比)被這條推翻。
  4. 實查帳上有 `codestage`(9 筆)、`code側刪除傳播守衛`(7 筆)這兩個迴圈名。
- 佐證:file: `scripts/lumos:23875`(`_roster_kind` 三值判法)。

**F5 同席同報告去重時,token 取哪一筆沒說**
severity: minor
blocking: 否——只是少算幾筆樣本,但會讓 S4 的「只算一次」有兩種實作。
引句:「同一迴圈、同一輪、同一席、同一份報告(`report_sha256`)的多筆帳只算一次 token」
- 段落:範圍 4「同一迴圈、同一輪、同一席、同一份報告的多筆帳只算一次 token」。
- 問題:
  1. 去重只說「算一次」,沒說拿哪一筆的 `tokens`。
  2. 實查帳上同鍵重複共 107 組,其中 3 組是先留痕那筆有 `tokens`、後面載體那筆為 `None`。
  3. 若實作取「最後一筆」或「載體那筆」,這 3 組的 token 會整組掉出樣本。
  4. S4 的測試兩筆都是 1000,測不出這個分歧。
- 佐證:file: `scripts/lumos:20364`(`_review_yield_round` 只去重 `reported`,不碰 `tokens`);帳上實例是 2026-09-08 18:27:41 與 18:28:26 那兩筆。

**F6 「上線後」靠 `evidence_path` 認證據包輪,但它不隨 `evidence_pack.gate` 寫入**
severity: minor
blocking: 否——⚠ 交編排者確認寫入端行為。
引句:「沒有證據包的輪不算進上線後(免得把沒用證據包的輪混進去)」
- 段落:範圍 3「同一輪至少有一筆帶 `evidence_path`」、範圍 5「`evidence_pack.gate` 是 off 時……多印一行」。
- 問題:
  1. 記帳依據判讀計劃範圍 8 的寫入條件是「`review_basis.gate` 為 on、帶 `--evidence`、檔讀得到」。
  2. 證據包產生計劃的 `evidence_pack.gate` off 只影響 lumos 不附證據包段,沒有擋 `canary record --evidence`。
  3. 若 `evidence_pack.gate` 是 off 但記帳照傳 `--evidence`,席位沒收到證據包,帳上卻有 `evidence_path`。這種輪會被算進「上線後」,而這正是範圍 3 要排除的「沒用證據包的輪」。
  4. 範圍 5 只印「目前 evidence_pack 關著」,不改變歸類。
- 佐證:file: `docs/lumos-toolchain-knowledge/Projects/記帳依據判讀與誤報紀錄_計劃.md:51`、`docs/lumos-toolchain-knowledge/Projects/證據包產生與派工注入_計劃.md:47`。

**F7 兩個 `_*_config` 的警告由誰印沒說**
severity: minor
blocking: 否——實作會自己選一種,頂多警告重複或不印。
引句:「讀法用兩份計劃各自的 `_evidence_pack_config`、`_review_basis_config`」
- 段落:範圍 5「讀法用兩份計劃各自的 `_evidence_pack_config`、`_review_basis_config`」。
- 問題:
  1. 兩個函式照 `_note_lint_config` 的形狀回 `{"mode","warnings"}`,警告由呼叫端印。
  2. spec 沒說 `gov --stats` 是否印這些警告。
  3. 唯讀報表印出兩份設定的警告,跟「只印不擋」不衝突,但實作者會得到兩種做法:不印而吞掉警告,或在每次 `--stats` 重印。
- 佐證:file: `scripts/lumos:13228`(`_note_lint_config` 形狀,警告放在 `warnings` 清單)。

各節核對:
- 白話、為什麼、PRIOR-ART、RETIRE-IF:已讀,無 finding。
- 範圍 1:已讀,無 finding。映射多帶欄位無害,`tokens` 與 `evidence_path` 沒有被 `_gov_event_types_ok` 擋掉。`tokens` 不在 `_GOV_FIELD_TYPES`,spec 已自述;`evidence_path` 之後登記為字串,型別錯的整列會被略過。
- 驗收條款、預期值表:已讀,S2 與 S4 的缺口已併入 F2、F5。
- 實務隱患:已讀,四個命中風險類(金流、對外送出、不可逆、自我治理)的答法站得住。自我治理的處理(只量審查員控制不了的數)成立,但 F1 會讓折入數這一半失真。其餘三類「已排除」成立:只讀帳、不寫帳、不碰金流或對外送出。
- 回退、不做、依據來源:已讀,無 finding。
- 固定席節點:`Systems/reversibility-governance-ledger` 掛 0 份計劃、0 條合約,spec 只擴充 `gov --stats` 的唯讀輸出,不改任何帳欄或閘,判「不影響」。

總結:最嚴重等級 major,blocking 共 2 條
