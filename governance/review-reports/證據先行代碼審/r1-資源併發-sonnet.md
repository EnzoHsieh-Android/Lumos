severity: major

以下共 6 條 finding,其中 4 條 major、2 條 minor。固定席節點逐條判定放在最後。

**F1. 證據包產生沒有互斥、逾時、收尾,中斷後會永久卡住並漏出暫存工作樹**
severity: major
blocking: 是——實作者會照現有鎖做出「掃描卡住就永遠沒有證據包」的系統。

spec 段落:〈範圍〉2「產生時機沿用派審前『暖鏡頭』那一步」、〈範圍〉6、〈實務隱患〉「Semgrep 基準線模式」。

1. 〈實務隱患〉只寫「證據包一律在乾淨的暫存工作樹裡跑那條命令」,這句不在任何條款(S1–S20)、也不在〈範圍〉6。沒有條款管它,沒有測試會綁它。
2. 兩個會談對同一範圍同時暖鏡頭,spec 沒說證據包產生用不用鎖。現有 `_lens_wait_or_warm` 的 `.warming` 鎖是綁在鏡頭快取檔名上的。證據包在「自己的快取」,所以那把鎖擋不到它。結果是兩個會談各跑一次 gitleaks 或 Semgrep、各建一棵暫存工作樹。
3. 宣告的命令沒有逾時數字。`evidence_pack.security_scan.cmd` 只有命令,沒有 timeout 欄位,也沒說逾時要殺整個行程組。Semgrep 這類會開子行程,只殺主行程會留孤兒。S3、S16 都寫「逾時」,但「多久算逾時」無處定義。
4. 現有鎖設計明文「不自動接手既有鎖」(`scripts/lumos:77948`、`_excl_lock_try`)。若證據包產生沿用這個機制,而掃描器卡死或被 SIGKILL,鎖會留在原地。之後每一席派工都落到「證據包沒附上」,補跑指令也被同一把鎖擋住。
5. 暫存工作樹被強殺後會殘留。現有 `_isolated_worktree`(`scripts/lumos:29484`)只在 `sweep_repo` 有給時才清殘骸,而且清的是超過 `_ISOLATED_WT_STALE_SEC` 的舊物。spec 沒說要用它、沒說傳 `sweep_repo`、也沒說 `.git/worktrees` 登記的處理。

佐證:
- file: `scripts/lumos:77942` 暖機鎖只用 `O_EXCL`,沒有接手邏輯。
- file: `scripts/lumos:29484` `_isolated_worktree` 的清殘骸是選用的。

**F2. 證據包快取鍵漏掉會改變內容的輸入且不過期,「沒掃到」與過期內容會被凍住**
severity: major
blocking: 是——寫錯會把一次性失敗永久快取成事實。

spec 段落:〈範圍〉2「鍵只含 repo、base、head 與證據包格式版本,不含表態紀錄、不設過期」、〈範圍〉1 來源清單、S3、S16。

1. 〈範圍〉1 把「棧別提問表態」列為證據來源,而表態是治理帳裡會變的紀錄。現有鏡頭快取把表態紀錄的 sha256 放進鍵,正是因為內容隨表態改變(`scripts/lumos:78331`、`:76635`)。證據包同樣依賴它,鍵卻排除它並且永不過期。重新表態之後,派給子代理的證據包仍是舊的表態內容。
2. 鍵也漏掉 `evidence_pack.security_scan.cmd`、`secret-scan` 開關、掃描工具版本。
3. 第一次逾時、沒裝、跑失敗,會被存成「資安沒掃到」(S3、S16)並且永久快取。使用者裝好 semgrep 或改宣告後,同一範圍永遠讀到舊的「沒掃到」。spec 沒有 `--force` 或「失敗態不快取」的規則。
4. 附帶:spec 沒說「證據包沒附上」那一行是在讀取時才拼上,還是寫進鏡頭快取的 `text`。若寫進鏡頭快取,鏡頭快取有 20 分鐘 TTL。證據包稍後算完,同一會談仍會拿到含「沒附上」的舊文字(現有快取命中路徑 `scripts/lumos:78346` 只會截斷再原樣輸出)。

佐證:
- file: `scripts/lumos:76635` 現有 `_lens_cache_path` 的鍵含 `extra`(表態 sha256)與 schema。
- file: `scripts/lumos:78346` 快取命中時直接輸出 `cached["text"]`。

**F3. S19 的總量算術做不到,證據包筆數無上限**
severity: major
blocking: 是——實作者無法同時滿足 S19 與〈實務隱患〉的切法。

spec 段落:〈實務隱患〉「派工詞過長」、S19、S2。

1. `_LENS_TEXT_MAX = 24000`(`scripts/lumos:77392`)。spec 讓證據包「先截到總量上限的一半」,即 12000 字。剩下的 12000 字給圖譜固定席。
2. 圖譜固定席現在本來就可能用到 24000 字,所以只要固定席超過 12000 字,仍會被既有的 `_lens_text_cap` 從尾端截掉。S19 要求的「圖譜固定席不因證據包而被截」做不到,除非總上限同時調高。spec 沒有提這件事。
3. 「先丟切片、保留每筆編號、來源、規則與位置」沒有筆數上限。以每筆約 100 字計,Semgrep 基準線在大改動上有幾百筆時,光編號與位置就超過 12000 字。此時 spec 沒說要怎麼辦:保留編號就破上限,守上限就丟編號。
4. S2 的「切片總量有上限」沒有數字,`rN-evidence.json` 的大小也無上限。審查席只看得到被截後的清單,卻可能被要求引用編號。

佐證:
- file: `scripts/lumos:77403` `_lens_text_cap` 從尾端截,證據包排最前則固定席先被截。
- file: `scripts/lumos:77392` 上限是 24000。

**F4. `rN-evidence.json` 由誰產生、缺檔怎麼辦沒定義,缺檔會把帶 E 編號的發現大批降級進追加帳**
severity: major
blocking: 是——降級紀錄寫進追加帳後改不回來。

spec 段落:〈範圍〉1「另存一份進那一輪卷證 rN-evidence.json(跟凍結快照同時存)」、S8、S20、〈實務隱患〉「不可逆」。

1. 凍結時這份檔是複製快取內容,還是重跑 `lumos evidence-pack`,spec 沒寫。若重跑,等於在凍結步驟再跑一輪外部掃描,沒有逾時。掃描器版本或逾時結果也可能與審查席當時看到的不同,E 編號隨之偏離。S1 只保證「同範圍重算相同」,不保證跨掃描器版本。
2. S8、S20 把「`rN-evidence.json` 沒有那個編號、或規則清單不含該代號」直接當沒依據。若檔案缺失(例如快取沒命中、`evidence_pack.gate` 剛切換,或與寫入競態讀到半份),所有引用 E 編號的發現都被機械降級。
3. 降級寫入的是追加帳。〈實務隱患〉自己承認「改不回來」,對策只有上線前回放,沒有記帳時的防護:缺檔應判「證據檔缺失」而非「沒依據」。`rN-evidence.json` 的寫入沒有要求原子寫。

佐證:
- file: `scripts/lumos:76668` 現有 `_home_cache_write` 是原子寫(`mkstemp` + `os.replace`)。`rN-evidence.json` 是卷證檔,不走這條路,spec 沒要求同等寫法。

**F5. S13 的「證據包上線日」與「折入的發現數」沒有資料來源**
severity: minor
blocking: 否——實作者補得出來,但會各自發明。

spec 段落:S13、〈範圍〉5。

1. S13 把上線日定義為「治理帳第一筆證據包事件的日期」。全篇沒有任何條款或範圍規定證據包產生或使用時要寫治理帳事件,事件名稱與欄位也沒定義。
2. 「折入的發現數」要從席報告的發現狀態來,而 `cmd_canary` 目前只有 `--tokens` 這類欄位(`scripts/lumos:20941`)。spec 只寫「沿用 `--tokens`」,沒說發現數從哪一欄讀。
3. `cmd_gov` 載入帳時整檔 `read_bytes`,沒有大小上限(`scripts/lumos:19736`)。S12、S13 再加 90 天窗口與兩段統計,資料量變大。這一點是既有行為的延伸,不另列為獨立風險。

**F6. 證據包快取沒有清理,會無限累積**
severity: minor
blocking: 否——先累積磁碟,不影響正確性。

spec 段落:〈範圍〉2「不設過期」。

目前 `~/.cache/lumos/dispatch-lens` 已有 875 個檔、約 5.8MB,現有路徑只在讀取時判 TTL、從不刪檔。證據包不過期、含程式切片、每個範圍一個檔,而且沒有淘汰規則,會比鏡頭快取膨脹得更快。spec 沒給淘汰規則。

**已讀且無 finding 的節**
- 白話、為什麼、PRIOR-ART、RETIRE-IF:已讀,無 finding。
- 〈範圍〉3、4、S7、S9、S10、S11、S17、S18:已讀,無併發或資源面 finding。
- S14、S15 與〈對外送出〉:已讀,無 finding。程式切片是改動後檔案的前後 5 行,而審查席本來就會讀到這些檔,沒有新增曝露面。
- 〈回退〉、〈已裁〉、〈不做〉、〈舊否決比對〉、〈依據來源〉:已讀,無 finding。
- 內部交叉引用:〈範圍〉6 對應 S14–S16,〈範圍〉3 對應 S7–S9、S17、S18、S20,d1–d5 都存在。

**風險類逐類**
- 金流:無,spec 已排除,不碰付款。
- 對外送出:密鑰與 SARIF 的 message、snippet 已用 S14、S15 處理。切片之外的送出面見 F1 之外的「無」判斷,詳見上方 S14、S15 條。
- 正式環境不可逆:追加帳降級改不回來,見 F4。spec 的回放對策是事前人工,缺記帳時的缺檔防護。
- 自我治理:S7、S8、S17、S20 改處置閘的判法,見 F4。

**固定席節點逐條判**
- `Issues/hook卸載殘留註冊`:不影響。spec 不新增 hook 註冊,只讀快取,`HOOK_BUDGET` 不變。
- `Systems/hook逾時預算`:不影響。派工掛鉤只讀存檔,不現場掃描,維持原預算。
- `Systems/lumos-cli-lifecycle`(re-inject 的 INVARIANT):不影響。spec 不碰 sentinel 之間的注入。
- `Systems/canary-audit`:不影響前提是 S10 的誤報紀錄走既有 `canary record`,並維持「回報成功 ⟺ 已落盤可讀回」。spec 沒指定寫入路徑,實作時需遵守。second 純 telemetry 的不變量也不受影響,因為 S11 只加在處置閘的同輪複核,不改 second 紀錄。
- `Systems/design-loop`(處置閘第五步):不影響。S17 只管 code 開頭的迴圈,第五步管的是非 code 迴圈與 .md 計劃審材,兩者互不重疊。
- `Systems/lumos-cli-read`(search 排除 superseded):不影響,spec 不改 search。
- `Systems/codex-harness`、`Systems/csharp規則包`:不影響,spec 的「舊否決比對」已沿用其消毒原則與不接 Semgrep 社群版的決定。

總結:最嚴重等級 major,blocking 共 4 條
