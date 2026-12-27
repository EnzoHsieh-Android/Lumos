severity: minor

## F1 ⚠ 判「條款或列裡有沒有寫著這個值」另寫了一套比法,跟既有的 `_SoSource.has` 規則不同
severity: minor
blocking: 否
引句:「return not keys.isdisjoint(_SoSource.key(*a) for a in atoms)」
file: `scripts/lumos:20631`
依據: file: `scripts/lumos:16383`
歸因:有證據的修復回歸

- **不一致在哪**:專案裡問「這份文字有沒有這個值」,是用 `_so_source_of(atoms).has(kind, v)`,例如 `_so_claim_judge`(`scripts/lumos:20966`)。它的規則是數字、英數詞、符號要整段相等,中文片段只要「包含」就算。
- **新寫法**:`_pq_item_texts` 裡的區域函式 `has` 只借了 `_SoSource.key`,改成集合取交集,所以中文片段也要整段相等。
- **實測**:`_so_prose_values` 抽出「訂單已完成」後,`src.has("cjk","已完成")` 這類子字串會算有,新的比法不會。
- **維護後果**:同一支檔對「寫著這個值」有兩套答案。之後改 `_SoSource` 的比對規則(大小寫、中文包含、deny),這裡不會全部跟著改。
- **可能的對齊寫法**:每條條款或每列用 `_so_source_of(...)` 建來源,再對那一題的值逐個問 `.has(...)`。
- **⚠ 交編排者**:整段相等的比法在專案裡也有先例(同函式 `scripts/lumos:20969` 的 `human.key(k, v) in human.deny`,以及 `_so_items` 用 `key` 分組)。所以我判 minor,沒當成「第二種做法」的 major。如果這裡本來就該照「算出處」的規則比,應升為 major。

## 三問

**1. 分層與依賴方向:對齊。**
- `_pq_plan_read`(`scripts/lumos:16363`)直接用既有的 `_so_targets`(`scripts/lumos:20991`),先做 `nfc`,跟 `_so_claims_report`(`scripts/lumos:21819`)一樣。
- `_PqMoved.stuck` 由登記時的 `_pq_item_refuse` 和列清單時的 `keep_group`、`keep_value` 共用,判斷只有一份。
- `_so_items` 新增的 `_seen`、`_clauses` 沿用底線開頭的內部欄位慣例(`_anchor`、`_key`),`_so_jsonable`(`scripts/lumos:22096`)會自動濾掉。
- `_pq_` 與 `_so_` 互相呼叫已裁定,不再提。

**2. 命名與錯誤處理:對齊。**
- `stuck` 回「一句原因或 None」,跟 `_pq_same_text`、`_pq_handed_quote` 所在那一組的回原因寫法一致。
- 寫入端照舊丟 `ValueError`,並接 `_PQ_HANDED_REFUSED`。
- 行號清單用「、」串接、超過五個加「…」,跟既有訊息一致(例如 `scripts/lumos:1691`、`6279`)。
- `_so_occs` 的 `clause` 改成 `clauses`,文件字串和既有測試 `t_spec_origin_hard_stop` 都一起改了。
- 新測試沿用 `_hd_` 輔助函式和 `t_handed_item_*` 命名(`scripts/lumos_tests/test_handed_to_ai.py`)。
- 新的 PITFALL 行有 `[出處:]`、`[根因:]`、`[test:]`,格式跟同篇其他行一致。

**3. 第二種做法:只有 F1 一處值得提。**
- `_pq_plan_read`:解析沒有自寫,用的是 `_so_targets`。`_so_report` 手上的 `rep` 其實已有解析結果,這裡等於再解析一次。但 `_sd_push_remind`(`scripts/lumos:23250`)這個呼叫端只傳 `quotes`,拿不到解析結果,所以我不列。
- `_PqMoved.stuck`:鄰居沒有同功能的函式。
- `_pq_item_texts`:測試到條款的對應沿用 `_so_bind`(`scripts/lumos:21846`)的結果。只有其中的值比對如 F1 所述。

不對齊共 1 條,其中 major 0 條(F1 帶 ⚠,請編排者裁)。

我只讀了程式,另跑了一段唯讀的 Python 片段確認 F1 的比法差異,沒跑測試。沒有建立臨時目錄,所以沒有需要清的東西,repo 內的檔也沒改。
