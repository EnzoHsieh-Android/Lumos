severity: major

## 1. 分層與依賴方向

**整批放行的寫入與確認沒講要接哪條既有路**

severity: minor
blocking: 否 — 結構方向對,只是計劃沒寫明要接既有函式,可能長出第二份「讀改寫加鎖」。
引句:「現在只有逐筆加的函式,改成一次收多筆、已經放行過的跳過」
引句:「先列出來再問一次確認」
佐證 file: `scripts/lumos:51632`(`_lint_waivers_add` 讀改寫上鎖;重複的鍵回「已經放行過了」錯誤)
佐證 file: `scripts/lumos:50267`(`cmd_lint_waive` 的人或 AI 判定走 `_lint_waive_origin`,沒有互動終端就記成 AI 放的)

- 鄰居的分層:`cmd_lint_waive` 依鍵前綴派工(`choice:`、`kt-situation:`、`secret:`、`contract:`),寫入只走 `_lint_waivers_add`,事件只走 `_gate_event_or_warn`。
- 新增 `choice-clause:` 前綴放進同一個派工是一致的。
- 缺的是依賴方向。「問一次確認」要沿用 `_lint_waive_origin` 的人或 AI 判定,否則 AI 放行不會被 `--ack` 追蹤。「一次收多筆」要把 `_lint_waivers_add` 泛化,不要另寫一支複製上鎖那段。
- 計劃只講了「逐筆那條路行為不變」,沒講共用。

**排序取危險詞前三類,沒說要共用既有篩選**

severity: minor
blocking: 否 — 呼叫的掃描函式對,但前三類的篩選可能被再抄一份。
引句:「詞表全庫一份,Android 端到端驗收已有只取前三類的先例」
佐證 file: `scripts/lumos:56320`(`_e2e_one_way` 用 `zh2en` 反查加 `E2E_ONE_WAY` 過濾;`_door_keyword_hits` 在 `scripts/lumos:15120`)

- 計劃在排序那一行用了 `_door_keyword_hits`,這一點跟鄰居一致。
- `_e2e_one_way` 的簽名綁著 e2e 情境(`fn, cn, c`),新碼不能直接呼叫。
- 計劃沒說前三類的過濾要抽出共用,還是照抄 `zh2en` 與 `E2E_ONE_WAY` 那幾行。
- 建議在計劃寫明共用 `E2E_ONE_WAY`,這是依賴方向的落點。

## 2. 命名與錯誤處理

**判讀收件從「整份拒收」改成「部分收件」,三處跟鄰居的規則不同**

severity: minor
blocking: 否 — 前綴、離開碼家族、輸出管道都沿用,是規則內容有分歧。標 ⚠:鄰居之間本來就有第一筆算、整份拒收兩套。
引句:「合格的照記,不合格的逐筆列出原因(不再只列前 10 條)」
引句:「同一個鍵出現兩次以上,那個鍵的每一筆都退」
佐證 file: `scripts/lumos:96265`(`_choice_layer_reject`:前綴「擋下:」、標準錯誤、最多列 10 條、整份回 2;註解寫明照情境題盲判)
佐證 file: `scripts/lumos:96219`(`_choice_layer_item_errs`:同鍵第二筆才退、第一筆照收)
佐證 file: `scripts/lumos:90228`、`scripts/lumos:90232`、`scripts/lumos:90243`(情境題盲判:整份沒寫;同一格只認第一筆)

- 計劃改了三件事:取消 10 條上限、同鍵整組退、新增「收一部分回 1」。
- 情境題盲判與 `choice-layer` 是同一家族的收件,改完會變成兩種收件語意。
- 前一輪架構對齊已要求「照情境題盲判」,計劃的 WHY 與〈依據來源〉只引了 AWS 批次回報,沒說明為何不跟鄰居。
- 計劃沒寫新增的列原因與「還沒判讀的位置」走標準錯誤還是標準輸出。鄰居的擋下訊息都走標準錯誤,「…另有 N 處」也是,新輸出要照這個管道。
- 建議:在 WHY 記下偏離理由,並寫明這些輸出走標準錯誤。

## 3. 第二種做法

**用檔名找筆記是第三套「從筆記抓檔名」的抽取**

severity: major
blocking: 是 — 引入了第二種做法:計劃自己引用既有反查做法,卻另寫整字比對,沒有重用既有抽取。標 ⚠:鄰居自己已有兩條抽取路(`_impact_reverse_lookup` 自建了第二條)。
引句:「全文(含開頭欄位)整字出現」
引句:「反查筆記既有做法:裸檔名要全庫唯一才算」
佐證 file: `scripts/lumos:80360`(`_impact_reverse_lookup`:只認 inline-code,裸檔名要在 `git ls-files` 唯一,不唯一就不比對)
佐證 file: `scripts/lumos:57737`(`_nodehome_refs`:用 `_node_code_ref_tokens` 抽,裸檔名要在受版控檔裡唯一)
佐證 file: `scripts/lumos:45051`(`_node_code_ref_tokens`)
佐證 file: `scripts/lumos:57716`(`_home_map_from_notes`:家節點資格)

- 鄰居的做法:兩支都先過 `_node_code_ref_tokens`,只看反引號裡的路徑或裸檔名,再用「全庫唯一」控管同名。
- 計劃的做法:對筆記全文做自訂字元邊界的整字比對(前後字元不是英文字母、數字、底線、減號)。這是第三種抽取,邊界字元集也跟 `_PATH_SEG_CHARS` 的排除法不同。
- 計劃的取捨(不認反引號外的檔名)有實測依據,但它沒有說為什麼不用 `_node_code_ref_tokens` 的 `bare_text=True`。這個參數可能剛好吃全文。
- 同名檔的判定(只認完整路徑)也沒說是否重用 `_impact_repo_files` 的唯一性表。
- 建議:要嘛重用 `_node_code_ref_tokens(bare_text=True)` 加既有唯一性表,要嘛在 WHY 的〈不選〉記為何自建。

**讀筆記全文的來源描述與資料結構不符**

severity: minor
blocking: 否 — 結構方向對,只是描述的讀法與 `Note` 實際能做的不符。
引句:「筆記在記憶體裡的那棵樹讀,不碰硬碟」
佐證 file: `scripts/lumos:619`(`Note.__slots__` 沒有 body 欄位)
佐證 file: `scripts/lumos:1034`(`env_text`:記憶體 Env 取 `_texts`,磁碟 Env 回頭讀檔)
佐證 file: `scripts/lumos:80391`(`_impact_reverse_lookup` 因為「Note 不存 body」重讀盤)

- 計劃說只讀記憶體樹,但 `Note` 不存內文。
- 既有的全文讀法是 `env_text(env, rel)`:提交樹的 Env 在記憶體,磁碟 Env 會讀硬碟。
- 建議計劃寫明走 `env_text`,並更正「不碰硬碟」那句,因為磁碟 Env 會碰。

## 4. 落點

**lands_in 兩篇大致夠用,但放行檔欄位格式的歸屬沒寫**

severity: minor
blocking: 否 — 不用另開節點,只是 `clause` 欄的格式要寫進現有的家。
引句:「放行檔與治理帳多記 `clause_confirmed`(真或假)」
佐證 file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md:277`(放行檔格式與讀改寫上鎖的說明)
佐證 file: `scripts/lumos:51600`(`_lint_waivers_parse` 只讀 `key`,多的欄位會被容忍,所以不會壞舊讀端)

- 現有節點 `Systems/規格閘`(`about_code: scripts/lumos`,333 行,已有 99 處 choice)與 `Systems/棧別提問表態閘`(`lint-waive` 與選擇點段)是對的主落點。
- `.lumos/lint-waivers.json` 的欄位說明現在寫在 `Systems/pitfalls-code-loop`。新增的 `clause`、`clause_confirmed` 欄要寫到那裡,或在 `規格閘` 用 `[[連結]]` 指過去。
- 不寫的話,放行檔格式會有兩處說法。
- `規格閘` 已偏大。這份往裡加〈要人處理的〉、〈待看〉、併題、旁證四塊,建議計劃預留拆一篇的判準(例如超過某行數就另開),不用現在就拆。

不對齊共 6 條,其中 major 1 條。
