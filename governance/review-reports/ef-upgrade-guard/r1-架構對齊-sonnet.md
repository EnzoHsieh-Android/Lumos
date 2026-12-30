severity: minor

**1. 分層與依賴方向:跟鄰居一致。** 主程式留指令入口、讀設定、記帳,再把既有函式交給 `ef_guard.py`。模組不匯入主程式,載入時用內容指紋核對,跟證據補取那支相同。
- 對照:`scripts/evidence_sparse.py:61`
- 對照:`scripts/lumos:120283`
- 讀取器放 `scripts/templates/`,靠主程式記的指紋鎖住,有既有的 `_bundle_read` 可用(`scripts/lumos:120515`)。

**2. 命名、離開碼、錯誤訊息、記帳:大致一致。** `ef_guard.gate`、`budget_sec`、`LUMOS_SKIP_EF_GUARD`、放行前綴、閘名表、本機帳名單都照鄰居。掛鉤把非 0 一律擋,規格有寫明是刻意的;別道確實是其他非零就放行(`scripts/hooks/pre-push:948`),理由出自協調者裁示,屬實。沒蓋到的部分見 F2、F4。
- 對照:`scripts/lumos:97257`
- 對照:`scripts/lumos:2011`

**3. 有沒有第二種做法:沒有整套另起的。**
- 閘的設定沿用 `_ss_settings`,只把預設上限改成呼叫端可給,抽法合理(`scripts/lumos:72273`)。
- 起點從 `_es_judge` 抽成共用,合理(`scripts/lumos:73864`)。
- 放行讀被推那一版,有現成先例與解析函式(`scripts/lumos:60602`、`scripts/lumos:115471`)。秘密掃描與介面契約讀的是工作目錄。
- 偏離處見 F1、F3。

**4. `lands_in` 新開 `Systems/ef-guard`:合理。** Room 守衛、秘密掃描、介面契約各有自己的家,這道是獨立的一閘(`docs/lumos-toolchain-knowledge/Systems/room-guard.md:6`)。塞進 `bound-tests-gate` 只該補閘清單那幾句,規格已經這樣寫。

### F1 啟動專案清單的取版規則跟鄰居讀清單不同 ⚠
severity: minor
blocking: 否
引句:「`projects` 讀被推那一版,再加上主線那一版列了、而且現在還在的,免得從清單拿掉就躲過。」
佐證:
- `scripts/lumos:73691`:`_cd_settings` 的清單取被推版、遠端舊值、主線的聯集,基準版在 `_cd_run`(`scripts/lumos:74169`)另外併入。
- 同一段規格裡,`gate` 也是三版都看。這裡少了遠端舊值,規格沒講理由。
- `scripts/lumos:72232`:共用的 `_ss_cfg_parse` 只解 `gate` 與 `budget_sec`。`projects` 型別寫錯時算不算讀不懂,規格沒寫。
- 建議照介面契約那套取版。

### F2 沒寫 lumos 自己出錯時先看閘開沒開 ⚠
severity: minor
blocking: 否
引句:「離開碼非 0 一律擋(128 以上照舊整支停下)」
佐證:
- `scripts/lumos:73290` 與 `scripts/lumos:74045`:秘密掃描、介面契約都在最外層接例外。還不知道閘有沒有開時回 3 放行,已知開著才擋。
- 規格引的「判不出就擋」只解釋閘開著的情況。這道預設 `off`,加上掛鉤非 0 全擋,內部錯誤或用法錯會擋到沒開的專案。
- 建議補一句比照鄰居的三分法。

### F3 沒寫叫 dotnet 沿用既有的子程序環境與收尾
severity: minor
blocking: 否
引句:「自帶空的共用設定檔,不吃專案的),建置後執行」
佐證:
- `scripts/lumos:36224` 與 `scripts/lumos:36237`:既有做法是叫 dotnet 時給專屬暫存目錄、關常駐建置節點與編譯伺服器,跑完刪掉。
- `scripts/lumos:36292`(`_kill_run`)與 `scripts/lumos:93877`(`cmd_dotnet_sarif`)都走這套。
- 規格只講用共用隔離工作樹,沒指定開程序與逾時收尾用哪一支。建議寫明沿用。

### F4 要一起改的登記清單漏了證據補取那兩張表
severity: minor
blocking: 否
引句:「一起改的地方:主程式的閘名表、治理帳閘名、本機帳名單、掛鉤介面版本」
佐證:
- `scripts/lumos:120224`:`EVIDENCE_FREE` 與 `EVIDENCE_NEEDS`。
- `docs/lumos-toolchain-knowledge/Systems/審查證據補取.md`:每新增一支子指令要登記到其中一張,否則在沒取出證據的工作樹會被擋下。
- 規格範圍 1 的「照它登記」指的是模組的指紋、簽章、安裝,沒涵蓋指令登記。

不對齊共 4 條,其中 major 0 條。實際模型編號:`claude-sonnet-5-6`。

我只做了唯讀查閱,沒有建臨時目錄、沒有開建置或測試,所以沒有東西要清。
