severity: major

## 逐節結果

- 摘要、白話、為什麼、用詞、實測:已讀。除 C1 外無 finding。
- 範圍 1(判定順序、時間預算、狀態檔、離開碼、帳):已讀。前四步、離開碼表、十二種結果的對應我都推演過。C4 是小問題,其餘各列都有接住的結果。
- 範圍 2(設定與文件清單):C2、C5。
- 範圍 3(基準與取檔):C2、C3。
- 範圍 4(叫工具與判讀):C1。
- 範圍 5(放行):已讀,無 finding。我核對了 `scripts/lumos` 裡 `_lint_waivers_split` 的讀寫點,清單沒漏。
  - file: `scripts/lumos:47775` `_lint_waive_show` 取 `[3]`,spec 有列。
  - file: `scripts/lumos:47864-47873` `_lint_waive_ack` 的 `--all` 跳過邏輯與 `kind` 字樣,spec 有列。
  - file: `scripts/lumos:47951` `cmd_lint_waive` 的 scope,spec 有列。
  - file: `scripts/lumos:60910` `_ss_ai_note` 取 `[3]`,spec 有列。
  - file: `scripts/test_lumos.py:159563` 與 `scripts/test_lumos.py:188963` 兩處四元解包與長度斷言,spec 有列。
- 範圍 6 到 9、連帶要改的既有守衛、重用表、每樣接在哪一道、結果種類表、沒裝沒比到表、限制、自建機制、不做、依據、驗收條款、預期值表、落地順序、回退、要人裁:已讀。除下列 finding 外無 finding。
  - 引用核對:文件內交叉引用都對得上,spec 引用的既有函式與常數都存在。
  - 數字核對:`INDEX.md` 現為 4498 字,頂層指令數寫死 106,CI 的 `gh release download` 步驟現為 6 個,三項都和 spec 說的一致。
  - 簽章:`_lint_spawn` 與 `_lint_wt_begin` 的簽章與 spec 用法相符。

## Findings

### C1
severity: major
blocking: 是。照字面實作會把一類合法的破壞性改動變成永遠擋、又放行不了。

範圍 4〈判讀〉要求輸出每一筆都有字串的 `operation`、`path`,缺任何一個就判沒比到。但 oasdiff 對元件層級的 ERR 不輸出這兩欄。

引句:「每一筆要有字串的 `id`、`text`、`operation`、`path` 與 `level`」

我用 oasdiff 1.43.0 實跑,只把 `components.securitySchemes.key` 從 `apiKey` 改成 `http`,帶 spec 定版的旗標:

```
[{"id":"api-security-component-type-changed","text":"…","level":3,"section":"components","baseSource":{…},"revisionSource":{…},"fingerprint":"ac955c7ba3b3"}]
rc=1
```

- 這一筆是 level 3、離開碼 1,但沒有 `operation`、`path`、`operationId`。
- 照字面,這個合法 ERR 被判成輸出讀不懂,走「沒比到」。訊息會叫人「換回 1.43.0 或回報」,方向是錯的。
- 〈沒比到的出路〉明說沒比到不印放行指令,所以這筆沒有指紋可放行。只剩單次略過或 `warn`。
- 實測 E4 的「每筆欄位」是對這類輸出過度概括。
- 預期值表 S6 的「缺 `id`」那列,也沒有涵蓋「缺 `operation`、`path` 但合法」這個反例。

### C2
severity: major
blocking: 是。「該擋卻放行」,而且輸出還印「沒有要比的」這種看起來正常的結果。

範圍 2 規定文件清單只取被推那一版與基準那一版的聯集,主線候選不貢獻清單。閘的開關卻照三版取最嚴,主線候選會貢獻開關。

引句:「遠端舊值那一版(基準不是它的時候)與主線候選那幾版**不貢獻文件清單**。」

推演:

1. 主線已在 M2 開了 `gate: block`,清單列文件 A。
2. 分支在開閘之前從 M1 切出,被推那一版與分岔點(M1)都沒有 `contract_diff` 段。
3. 分支把 A 改壞(刪必填回應欄位)。A 在兩版都存在。
4. 判定順序③:gate 由主線候選取到 block,不是關。
5. 判定順序⑧:清單 = 被推那一版(沒開,不收)∪ 基準那一版(沒開,不收)= 空集合。
6. 判定順序⑨:「全部不用讀且沒有被刪」對空集合成立,記 `passed`(why `nothing-to-compare`),離開碼 0。

- 這和 S38 不同。S38 的文件在兩版都不存在。這裡 A 在兩版都有,且主線已經在管它,改壞卻放行。
- 〈為什麼不能用三版〉列的兩個誤擋情境,都可以用既有的「只有某一版列、兩版都沒有 → 不比不印」規則解掉。主線候選貢獻的路徑,只在兩版都有該檔時才算數,就不會誤擋。
- 照現在的寫法,這是 spec 沒有列進〈限制〉的無聲放行路徑。分支要等合入 main 後再推 main 才會被看到。PR 流程下 main 由伺服器推進,本機掛鉤那一次不會發生。

### C3
severity: minor
blocking: 否。出路有寫(單次略過、`warn`),只是頻率被低估。

範圍 8〈採用說明〉叫舊 Swashbuckle 專案改產 OpenAPI 3。基準是 Swagger 2.0、被推那一版是 OpenAPI 3 時,「兩版都要過」認不過就判沒比到。

引句:「**認 OpenAPI 3**(兩版都要過,不過就沒比到」

- 基準是分岔點,所以這條分支每一次推送都被擋,直到合入主線,而不只遷移那一次。
- 限制⑮只舉「基準是壞掉的 YAML」,沒列這個 spec 自己推薦的遷移路徑。

### C4
severity: minor
blocking: 否。只影響「沒檢查」與「沒比到」的分類。

判定順序⑩把找工具排在大小、讀內容、認 OpenAPI 3 之前,工具沒裝直接當沒檢查。

引句:「進共用預算:找工具(沒裝或太舊是沒檢查)、問版本、問大小、讀內容、認 OpenAPI 3、逐支叫工具」

- 全部是被刪且已放行,或只剩工具不需要看的文件時,仍會因為工具沒裝回離開碼 3。
- 範圍 1 的順序(問版本在問大小之前)與範圍 3 取檔的順序(沒提問版本)也不一致。
- 結果走哪一種,取決於實作者怎麼排,不是 spec 定的。

### C5
severity: minor
blocking: 否。文件精度問題。

範圍 2 寫「`gate` 是 `off` 的那一版不驗也不收 `specs`」,沒講 `budget_sec`。

引句:「**`gate` 是 `off`(或段裡沒有 `gate`)的那一版不驗也不收 `specs`**」

- 既有 `_ss_cfg_parse` 先驗 `budget_sec` 再看 `gate`,關著的版本帶壞的 `budget_sec` 也會被判讀不懂。
- file: `scripts/lumos:59961` `_ss_cfg_parse`。
- 抽成共用驗證函式後,off 的版本要不要驗 `budget_sec` 要講明,S28、S39 才釘得住。
- S43 條款寫「已用秒數加這一個 ref 要用的超過」,但正文與預期值表都是「剩下 ≤ 0」,條款字面和正文不一致。

## 實務隱患逐類

- **金流、個資**:無,spec 已排除,我不另補。
- **對外送出**:無新增。`--open` 與 `--allow-external-refs=false` 的處理與實測相符。
- **不可逆**:無。放行綁指紋的性質限制⑬已寫。
- **守衛面**:有,見 C1、C2。C1 是合法 ERR 被當輸出壞掉;C2 是閘開著但清單為空而放行。
- **誤擋**:C1(無法放行的永久擋)、C3(遷移期每次推送都擋)。
- **假安心**:C2 的 `nothing-to-compare` 輸出會被讀成「沒事」。
- **工具升版**:無新增,限制⑪已涵蓋。
- **併發、資源釋放、大文件與時間**:無。登記表、`work` 欄、預算兩種上限與 `_ss_scan` 的現行寫法一致。

## 固定席節點判讀

- `Systems/bound-tests-gate` 的 ★INVARIANT★ 是 code-loop check 對 impact 固定席上合約綁的測試逐支真跑。
- 這份設計新增的是推送前掛鉤的另一道閘,不改 code-loop check 的判定,也不改合約測試的跑法,所以不影響該合約。
- 設計補在這篇的是「閘的排序與 CI 裝 oasdiff」,CI 多裝工具也不影響合約綁測試。

最高等級:major;blocking 共 2 條
