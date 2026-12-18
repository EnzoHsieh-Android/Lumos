severity: minor

## 四問

**1. 分層與依賴方向:不對齊。**
- 其他呼叫端都只呼叫包一層的 `_trusted_decl_ref`,用 `why_text` 帶各自的說明表,不直呼底層。
- 這些呼叫端的位置有:file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:49619`(角色鏡頭)、file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:80022`、file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:81862`、file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:88044`、file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:89615`(`_evidence_pack_config`)、file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:95945`、file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:96075`。
- 我用 grep 查過,`_lens_trusted_ref` 只在 file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:79704` 被 `_trusted_decl_ref` 自己呼叫,沒有第二個外部呼叫端。
- 設計要讓 `_evidence_pack_range` 直呼底層,這會成為專案裡第一個跨過包裝層的呼叫。
- 設計要的是原因碼,所以直呼有它的理由。`_trusted_decl_ref` 只回說明文字,不回碼。
- 但 `_trusted_decl_ref` 搭配新的說明表也做得到。傳 `no_mainline_reads_base=False` 加新的 `why_text`,ref 為 None 時用說明文字的內容來分辨「沒主線」「沒共同祖先」「git 失敗」。這樣就能維持同一層。
- 還有一點:`no-base` 原因碼會讓兩層都回 `(None, None)`,設計沒寫這一格怎麼處理。設計說它走不到,理由是「提交不存在」會先擋掉空樹。

**2. 命名與錯誤處理:大致對齊,有兩處小差異。**
- `base_not_mainline` 在 file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:88134` 的意思是「base 不是主線祖先」。
- 證據包原本的用法在 file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:90025`,是同一個意思,還把「找不到主線」也併進這個值。
- 新意思變成「找不到分岔點」。語意不同,但設計用訊息分開講兩種原因,離開碼 4 也沒變,所以這條只算輕微。
- 說明表的寫法:現有常數的樣式是以原因碼當鍵的 dict,用在 `_trusted_decl_ref` 的 `why_text`,分別是 file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:79665`、file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:79669`、file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:89597`。
- 那些表的句子講的是「這次改用預設或不讀宣告」,不是「擋下」。
- 設計說「三句擋下用的說明另寫」,方向對。是否做成同樣的 dict 並交給 `_trusted_decl_ref`,設計沒寫。
- 提醒行:鄰居在 stderr 印「提醒:」,見 file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:7299`。設計寫「標準錯誤印一行以『提醒:』開頭」,對齊。

**3. 第二種做法:有,但設計已經交代原因。**
- 派工鏡頭在 file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:88129` 附近用 `merge-base --is-ancestor`,起點不在主線就擋。
- 證據包改成「找得到分岔點就放行」,「起點可不可信」因此有兩套判法。
- 設計的〈為什麼〉說明了差異:派工鏡頭要從起點那一版讀筆記,證據包不讀。
- 設計也在〈實務隱患〉與 S5 寫明鏡頭仍照舊擋。所以沒有「沒說清楚」的問題。
- 一個沒處理的小處:`_evidence_pack_range` 的 docstring 寫著「範圍檢查照 dispatch-lens」,改完會失真,設計〈範圍〉第 3 點沒列要改這句。

**4. 落點:合適。**
- file: `/Users/enzo/harness/lumos-evidence-base/docs/lumos-toolchain-knowledge/Systems/證據包.md` 共 58 行,負責範圍就寫了「產生證據包卷證檔」。
- 範圍檢查屬於證據包產生,放這篇合理。已有一條講 `evidence_pack.gate` 讀可信版本的 WHY,新增的決定可以併在附近。
- 不需要另開一篇。

## 發現

### a1 範圍檢查直呼底層 `_lens_trusted_ref`,沒走既有的包一層 `_trusted_decl_ref`
severity: minor
blocking: 否 結構上只多一個呼叫點,而且需要原因碼是正當理由,屬於可改的慣例偏離
引句:「`_lens_trusted_ref` 只回原因碼,既有那份證據包用的說明文字講的是「開關退回預設」,不是擋下」
這句說明了設計為何直呼底層。但專案現況是所有外部呼叫端都走包一層的那支(見第 1 問)。建議二選一:改走 `_trusted_decl_ref` 加專屬的 `why_text` 表,或在計劃裡寫明為何破例。

### a2 `base_not_mainline` 語意從「不是祖先」變成「找不到分岔點」,跟派工鏡頭同名不同義
severity: minor
blocking: 否 離開碼與訊息已分開,只是名稱不如鄰居嚴格
引句:「找得到就放行;本機沒有主線、沒有共同祖先、git 失敗照舊回 4 與 `base_not_mainline`」
設計已用訊息分開講兩種原因,所以只需要在說明文字裡注明「這個值在證據包的意思是找不到分岔點」。

⚠ 交編排者:如果要不要新增 `no_merge_base` 之類的失敗值,專案沒有先例可對。`_EVIDENCE_PACK_FAIL_CODES` 在 file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:89576` 是封閉集合,新增值要連動測試與文件。我沒有硬判。

不對齊共 2 條,其中重大 0 條。
