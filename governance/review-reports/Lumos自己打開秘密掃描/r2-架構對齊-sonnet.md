severity: major
claude-sonnet-5-6

## F1 `GIT_ATTR_SOURCE` 指到空樹擋不住使用者的合併程式

severity: major
blocking: 是(照字面實作,掃描時會執行使用者設定的合併程式,違反 S16)
引句:「重做時不執行使用者設定的合併程式:用 `GIT_ATTR_SOURCE` 把屬性來源指到空樹。」
file: `scripts/lumos:66705`
file: `scripts/lumos:80206`

- **輸入**:`merge.evil.driver` 設成建立記號檔的指令,指到它的方式是下面三種之一。合併有衝突,照計劃帶 `GIT_ATTR_SOURCE=<空樹>` 跑 `git diff-tree --stdin --always --remerge-diff`。
- **經過**:我在本機 git 2.54.0 實測,三種都建出了記號檔,也就是合併程式被執行了:
  1. `.git/info/attributes` 寫 `* merge=evil`。
  2. `core.attributesFile` 指到的檔寫同一行。
  3. 只設 `merge.default=evil`,完全不用屬性檔。
- **壞在哪**:`GIT_ATTR_SOURCE` 只換掉樹裡的 `.gitattributes`。計劃的限制節只寫「git 太舊時照舊執行」,新版 git 一樣會執行。S16 的測試若只用工作樹的 `.gitattributes` 當 fixture,會是綠的。
- **鄰居**:
  - `_nodehome_merge_own_changes` 做同一件事(remerge-diff)前,先用 `git config --get-regexp ^merge\..*\.driver$` 查有沒有自訂驅動器,有就不重做。
  - `_NOTE_REREAD_FP_GIT` 另外帶 `core.attributesFile=/dev/null`,它的說明也寫明 `info/attributes` 照舊會讀。
  - 計劃另立了第二種防法,而且比既有的弱。
- **怎麼改**:
  - 沿用同一個偵測,抽成共用函式。
  - 查到驅動器時不能照搬「退回舊判法」。可以對每個列到的名字帶 `-c merge.<名>.driver=false`,讓它變成衝突,方向是多掃;或把那些合併當成掃不了。
  - S16 補上面三種 fixture。

## F2 解壓縮另寫一套,沒沿用既有規則,壓縮串流後面接的內容會被當成乾淨

severity: major
blocking: 是(會對沒看到的內容回「乾淨」,正是這份要補的那類洞)
引句:「lumos 自己用 Python 標準庫解開,不靠工具。」
file: `scripts/lumos:48948`
file: `scripts/cloud_run.py:113`

- **鄰居**:
  - `_evidence_xz_stream` 是既有的限量解壓核心:逐塊解、有輸出總量上限、有解碼器 `memlimit`、截斷算讀不到。它的說明明定「串流後面不准有任何多餘資料」,否則讀不到。
  - `cloud_run.unpack` 也把 `unused_data` 當成失敗。
  - 計劃沒提這兩支。依賴方向列出由主程式傳入的東西(開程序、git、暫存登記、指紋),沒有解壓。掃不了的清單也沒有「後面有多餘資料」。
- **輸入與經過**(標準庫行為已實測):
  - 一個合法的 xz,後面直接接一段明文假金鑰:`lzma.open` 只回第一段,不報錯。
  - 兩個 gzip 成員接在一起:`zlib.decompressobj` 只解出第一段,第二段留在 `unused_data`,`eof` 仍是真。
  - 兩個 tar 直接接起來:`tarfile` 只列出第一個的檔。
- **壞在哪**:照「截斷或校驗不符……」那份清單實作,這三種都不算掃不了,結果是乾淨。這支檔原本至少會出現在「含 NUL 位元組」的提醒裡,打開後又被拿掉(「已經打開的壓縮檔不再列進二進位檔提醒」),變成完全沒聲音。
- **怎麼改**:
  - xz 沿用 `_evidence_xz_stream`,由主程式傳進模組。
  - gzip、tar 套同一條規則:合法的下一個成員要接著解,其他多餘的非零資料算掃不了。
  - 在 S18 加這三種輸入。

## F3 `_git_foreign_env()` 做不到計劃說的「不讀使用者設定、不帶掛鉤」

severity: minor
blocking: 否(S13 已把行為寫成條款,缺的是指對既有做法)
引句:「小倉庫的每一個 git 指令、以及對它叫工具那一次,都用既有的 `_git_foreign_env()`」
file: `scripts/lumos:92542`
file: `scripts/lumos:54273`
file: `scripts/lumos:59231`

- `_git_foreign_env()` 只拿掉指向目前倉庫的變數。全域與系統設定照讀,`GIT_CONFIG_PARAMETERS` 刻意保留,所以全域的 `core.hooksPath` 在小倉庫照樣生效。
- 不執行掛鉤的既有做法是 `_git_untrusted_c()`(`core.hooksPath=/dev/null` 等)。不讀使用者設定另需 `GIT_CONFIG_GLOBAL` 與 `GIT_CONFIG_NOSYSTEM`。
- 叫工具那一次走 `_lint_spawn`,它只收 `env_edit`(加哪些、拿掉哪些),說明寫明「不另組一份」。`_git_foreign_env()` 回的是整份環境,接不上。要改寫成「拿掉的名字清單」。

## F4 狀態檔欄位的說法跟其他段落對不上,也漏了共用者

severity: minor
blocking: 否(欄位給預設值就不會壞)
引句:「推送狀態檔多一格,讀寫兩支都要改」
file: `scripts/lumos:72262`
file: `scripts/lumos:72866`

- 計劃有三件事要記進狀態檔:提交探針結果、略過提醒印過沒、`git ls-remote` 問到的主線。這一句只算一格。
- `_ss_state_load` 與 `_ss_state_save` 也被介面契約差異閘直接呼叫(用另一支狀態檔)。`load` 是嚴格驗型別、不對就整份當沒有;`save` 是從固定三個鍵重組。
- 新欄位要寫明是選填、缺了給預設值,`save` 要帶著舊值往下寫。既有慣例是秒數與頂端照這個形狀累積。

## 其他對齊點(沒有 finding)

- **模組注入與載入**:比照 `evidence_sparse.py`(指紋常數加 `_bundle_read`、主程式傳入函式、例外在模組定義),一致。安裝清單、`ANCHOR_FILES`、兩支掛鉤白名單、3.9 語法檢查這幾處列舉,計劃都點到了。
- **假規則名當命中**:跟 `lumos-document-removed` 加指紋放行同一形狀,一致。
- **兩張表靠測試比對、固定種子假資料**:repo 有同類做法,沒有引入第二套。
- **合併的章魚情形**:跟既有註解一致(git 不重做三個以上來源)。
- **敏感路徑**:用既有的 `.lumos/risk-paths.json` 形狀,六條樣式都過得了「至少兩段」的規則。
- **雲端步驟**:接第 28 條的 `lumos ci-range` 輸出 `before`、`sha`、`branch`,在 review-record-gate 上欄位名對得上。
- **`--json` 欄位改名**:證據包對 `unseen` 的鍵集合做嚴格比對,計劃已要求同一個提交一起改。

## 逐節

- 已讀,無 finding:需求原話、出處舉證、用自己的話重述、為什麼、用詞、範圍、範圍 1、範圍 2、範圍 3、範圍 7、範圍 8、範圍 9、範圍 10、範圍 11、既有的測試與舊條款怎麼改、沒改的既有行為、順序、推翻的舊裁定、不做、依據來源、回退、審計修正紀錄。
- 範圍 4 見 F3、F4;範圍 5 見 F1;範圍 6 見 F2。
- 照實講的限制、驗收條款、預期值表:S16 受 F1 影響,S18 受 F2 影響。

## 風險類

- **並行**:無。暫存資料夾各自獨立,狀態檔沿用既有的原子寫入。
- **效能**:無架構面發現,全部算在既有的時間上限裡。
- **資源釋放**:F2 的解碼器記憶體上限要跟著沿用。暫存登記沿用既有做法。
- **回退**:無。先關閘再還原的順序合理。
- **遷移順序**:無架構面發現。

## 附掛的圖譜節點

- **secret-scan**:不吃專案的工具設定、工具在但證明不了就擋這兩條合約,計劃都保住了。它記的「遠端分支被刪而本機沒清時整條重掃」這個代價會被範圍 7 改掉,落地時要改那一行。F1、F2 落地後寫進這篇。
- **檢查全綠總結**:不影響,`all-green` 名稱與判定不動。
- **審查證據補取**:不影響,只借裝法,不改那支模組。
- **loop-convergence-recording**(★RISK★):不影響,只是間接相依,設計沒動記帳與收斂判定。編號格式改動只碰修正檢查的 `token`。

臨時目錄 `r2-arch` 已刪。repo 沒有改任何檔。

最嚴重等級:major,blocking 共 2 條。
