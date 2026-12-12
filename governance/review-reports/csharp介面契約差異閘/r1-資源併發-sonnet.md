severity: major

審查範圍:資源與併發視角,整份逐節讀完。我讀了 `_lint_spawn`、`_lint_wait`、`_lint_wt_begin`、`_lint_wt_on_term`、`_lint_wt_reap`、`_ss_scan`、`_ss_spawn_wait`、`_residual_blob_at`、`_lens_git`、`_push_range_start` 和 pre-push 的秘密掃描段。大檔量測用 oasdiff 1.43.0,在我自己造的 2000 和 8000 個端點的檔上跑。暫存目錄已刪。

## R1 時間預算沒有總上限,「最壞約 17 分鐘」的算法漏掉一大半
severity: major
blocking: 是。照字面實作會得到沒有總上限、最壞可拖到數小時的推送閘,而 spec 對外宣稱的上限是錯的。

- spec 位置:範圍 1「不收 `--push-state`」、範圍 4「每支文件上限 20 秒」、實務隱患〈大文件〉。
- 引句:「文件數最多 50 支,最壞一個 ref 約 17 分鐘(⚠ 只在全部逾時時;實測一支 0.07 秒)」
- 17 分鐘是 50 × 20 秒。它沒算進下面幾項:
  - 每支文件各讀兩版,走 `_residual_blob_at`。它預設 `timeout=60`,失敗後還有 `ls-tree` 的 20 秒,而且 spec 沒給 `deadline`。單支最壞 160 秒,50 支最壞約 8000 秒。
  - 問版本最多 5 秒乘 2 次。
  - `_push_range_start` 內有數次各 20 秒的 git 查詢。
  - 讀三版設定的 git 查詢,同樣沒有共享期限。
- spec 要求「每支文件都比完再彙總」,所以工具第一次逾時後,後面的文件照樣各等 20 秒。
- 一次推多個 ref(`--tags`、`--all`)時,每個 ref 都重跑全套,沒有跨 ref 的共用預算。spec 明說放棄 `--push-state`,理由是「oasdiff 實測 0.07 秒」。這個理由只對工具本身成立,不涵蓋 git 讀取、50 支文件和多個 ref。
- file: `scripts/lumos:73798` `_residual_blob_at` 的 `timeout=60`、`deadline=None`。
- file: `scripts/lumos:61100` 附近 `_ss_scan` 的註解寫明「叫工具之前的 git 查詢各帶上限、不吃共用預算」。這是秘密掃描為了不誤擋才這樣分的,而且它仍有整次推送共用的 `budget_sec`。
- 判不準的部分:這道閘該不該有整次推送共用預算,取決於使用者能接受的最長等待。我只能確認 spec 現在沒定,而且寫出的上限是錯的。⚠ 交編排者。

## R2 讀兩版內容的方式:沒有大小上限、沒有物件編號,大文件會讓每次推送都被擋
severity: major
blocking: 是。照字面實作,有人提交了超過上限的文件後,整個專案每個 ref 的每次推送都會被「沒比到」擋下,連沒碰文件的推送也一樣。

- spec 位置:範圍 3「每支文件用 `_residual_blob_at` 讀兩版」。
- 引句:「任一版超過單檔讀取上限(沿用 `_VAULT_SAFE_FILE_MAX`)→ 沒比到。」
- 引句:「兩版物件編號相同 → 不叫工具。」
- 這兩句和被點名的函式對不上:
  - `_residual_blob_at` 只回 `("ok", 位元組)`、`("missing", None)` 或 `("unreadable", None)`。它沒有大小參數,也不回物件編號。
  - 它用 `subprocess.run(capture_output=True)` 把整個檔讀進記憶體。一個誤提交的 1GB「openapi.json」會在 60 秒內被讀進記憶體兩次,之後才輪到判上限。
  - 「物件編號相同」要拿位元組比內容才做得到,或是另外多問一次 git。
  - 秘密掃描實際用的是帶大小上限的批次讀法,先問大小、再讀內容、交出去的是物件編號。
- file: `scripts/lumos:73798` `_residual_blob_at`。
- file: `scripts/lumos:78642` `_lens_git`,無輸出上限。
- file: `scripts/lumos:60368` `_ss_read_blobs` 用 `_nodehome_cat_blobs_capped`。
- file: `scripts/lumos:650` `_VAULT_SAFE_FILE_MAX = 2 MiB`,註解寫明是「防失控設計值,不是量測容量」。
- 2 MiB 的實際位置:我造的簡單端點(每個約 380 位元組)8000 個是 3.0 MB,約 5000 個就碰到上限。真實文件帶描述與範例,一千多個端點就可能超過。
- spec 的順序是「兩版相同 → 不叫工具」排在前面,「超過上限 → 沒比到」排在最後。沒寫兩版相同時要不要先於上限判斷。照字面實作,超過上限的文件即使完全沒改,也會讓每次推送都被擋。
- 擋住之後的出路只有 `LUMOS_SKIP_CONTRACT_DIFF=1` 或把設定拿掉。「沒比到」沒有指紋,不能 `lint-waive`。
- 同一個根因也讓「這次推送沒動任何文件」不是近乎零成本,詳見 R7。

## R3 印出量:WARN 沒有上限,超過 20 筆也沒有「還有 N 筆」
severity: minor
blocking: 否。只影響輸出可用性,不影響判定的正確性。

- spec 位置:範圍 4〈印法〉。
- 引句:「WARN 的每一筆印成提醒,不擋、不算指紋。INFO 不印。」
- 引句:「清單每支文件最多列 20 筆,每筆兩行」
- 20 筆上限只寫在擋下清單上。WARN 讀起來是每一筆都印,50 支文件加上成千上百筆 WARN,輸出量沒有上限。
- 擋下清單超過 20 筆時,spec 沒說要印「還有 N 筆沒列」。使用者放行 20 筆再推才看得到下一批。
- 量測:我造的 2000 個端點各刪一個必填欄位,oasdiff 輸出 0.69 MB、1.7 秒、常駐 238 MB。要放行這 2000 筆,得跑約 100 輪「放行加重推」。
- `--ack --all` 已在範圍 5 排除,也沒有「這次推送整批放行」的路徑。實際的出路只有環境變數略過。
- 指紋計算是線性的,這點沒問題。

## R4 收尾覆蓋:登記表的暫存目錄欄位與測試涵蓋範圍
severity: minor
blocking: 否。機制本身已存在,缺的是 spec 說明與測試。

- spec 位置:範圍 1「暫存資料夾」、實務隱患〈資源釋放〉。
- 引句:「正常、例外、Ctrl-C、SIGTERM、SIGHUP 都刪(登記進既有的工作樹登記表)」
- 登記表的 `temps` 欄用 `os.unlink`,只能刪檔案。目錄要放進 `work` 欄,由 `shutil.rmtree` 收。這是單一欄位,只有 `own`(登記表原本是空的)時才設。spec 沒寫該放哪一欄。
- file: `scripts/lumos:47277` `_lint_wt_reap`。
- file: `scripts/lumos:61154` `_ss_scan` 的 `_LINT_WT_REG["work"] = tmp`。
- 訊號處理器要等 `_lint_wt_begin(abort_msg=…)` 才裝。秘密掃描是在 `mkdtemp` 前才裝,之前的 git 查詢階段收到 SIGTERM 會走預設動作(shell 看到 143)。這個行為本身沒問題,但 spec 沒寫處理器在哪一步裝。
- 驗收只有 S25(SIGTERM)和 S24(正常結束後暫存已刪)。SIGHUP、Ctrl-C、例外三條路徑沒有測試,但實務隱患那句宣稱都會刪。〈回退〉的殺傷力清單也只列了 S25。
- 處理器用 `os._exit`,不會等 `_lens_git` 的 git 子程序。這點不構成問題,只是 spec 沒提。

## R5 工具路徑的判斷根:工作目錄移到暫存後,「工具在不在專案裡」的檢查會失效
severity: minor
blocking: 否。秘密掃描現有的呼叫順序其實已經對,但 spec 沒寫明,實作者順序做反就會出洞。

- spec 位置:範圍 4「找工具照秘密掃描」與「工作目錄是暫存的空資料夾 `cwd/`」。
- `_lint_spawn` 內的 `_lint_wt_resolve_tool(argv[0], repo_root)`,第二個參數同時是工作目錄和「專案根」。工作目錄設成 `tmp/cwd` 後,這個檢查的根就變成暫存。
  - 傳裸名 `oasdiff` 時,PATH 裡的相對項會在空的暫存目錄解析,找不到就被靜默略過。
  - PATH 上落在 repo 內的絕對項會通過,因為它不在暫存底下。
- 秘密掃描的做法是先用真的 `repo_root` 解出絕對路徑,再把絕對路徑交給 `_ss_spawn_wait`。spec 只寫「找工具照秘密掃描」,沒寫必須先解析、再交絕對路徑,也沒有驗收條款覆蓋「PATH 有 repo 內的 oasdiff」。S7 只測「找不到」。
- file: `scripts/lumos:48240` `_lint_wt_resolve_tool`。
- file: `scripts/lumos:60739` `_ss_spawn_wait` 用 `cwd or tmp/src`。
- file: `scripts/lumos:61140` 附近 `_ss_scan` 先 `_lint_wt_resolve_tool(_SS_TOOL, repo_root)`。

## R6 oasdiff 本身沒有記憶體上限,輸出讀取上限也沒定
severity: minor
blocking: 否。2 MiB 輸入加上現有寫檔上限,實際用量在可接受範圍內。

- spec 位置:範圍 4「判讀」,以及實務隱患〈大文件〉。
- 秘密掃描對 gitleaks 設了 2 GB 的常駐記憶體上限(`_SS_RSS_MAX`),因為實測一支 239 MB 的檔吃掉 1.3 GB。spec 的呼叫沒帶 `rss=True`,也沒提記憶體。
- 我的量測:
  - 0.77 MB 的文件,常駐 238 MB。
  - 3.1 MB 的文件(8000 個端點),常駐 774 MB、5.2 秒。
  - 兩者的記憶體大致隨輸入線性成長,上限內的最大值約 0.5 GB。
- 讀工具輸出時 `_ss_read_text(path, limit)` 需要一個上限,spec 沒給。工具輸出由 `RLIMIT_FSIZE` 擋在約 65 MB,超過就被訊號停掉,走「被訊號結束 → 沒比到」。上限取太小時,合法的長 JSON 會被截斷,判成「輸出讀不懂 → 沒比到」,不會變成乾淨。
- 超長輸出的 `json.loads` 加上走訪 `$ref`,在深層巢狀輸入下會丟 `RecursionError`(它是 `Exception`)。這會落到最外層接例外,判「lumos 內部錯誤 → 沒比到」。方向安全,但驗收條款沒有深層巢狀或超大輸出的案例。

## R7 每次推送的固定成本:沒有「沒碰文件就近乎零」的路徑
severity: minor
blocking: 否。成本可接受,spec 也已承認每個 ref 啟動一次 lumos。

- spec 位置:實務隱患〈守衛面〉。
- 引句:「每個 ref 多啟動一次 lumos(秘密掃描量過約 1.1 秒)」
- 沒開這道閘的專案也要付這 1.1 秒:掛鉤只看 lumos 原始碼有沒有註冊字樣,有就對每個 ref 啟動 lumos。一次推 100 個 tag,就是 110 秒的純開銷,而且和秘密掃描疊加。
- 閘開著而這次推送沒碰任何文件時,仍會跑 `_push_range_start`(數次 git 查詢)和每支文件的兩次 `git show`。檢查「這次推送有沒有碰到 `specs` 路徑」不需要整檔內容,取物件編號就夠。這是 R2 的同一個根因。

## 逐節結論
- 摘要、白話、為什麼、用詞、實測:已讀,無 finding。
- 範圍 1:R1、R4。
- 範圍 2(設定):已讀,無 finding。50 支上限和格式檢查與 R1 的總預算有關,已併入 R1。
- 範圍 3:R1、R2。
- 範圍 4:R5、R6、R3。
- 範圍 5、6:已讀,無 finding。掛鉤對離開碼 1 與 128 以上的對映,與現有秘密掃描一致。我對照了 `scripts/hooks/pre-push:811-828` 的秘密掃描段。
- 範圍 7、8:已讀,無 finding。
- 重用與抽共用:已讀,無 finding。引用的函式與常數都找得到,只有範圍 3 用的 `_residual_blob_at` 與 spec 對它的描述不符(R2)。
- 結果種類、沒裝沒比到怎麼講:已讀,無 finding。
- 照實講的限制、自建的機制、不做:已讀,無 finding。
- 實務隱患:R1、R2、R6、R7(「大文件」「守衛面」「資源釋放」三條的描述各有缺漏)。
- 舊否決比對、依據來源、驗收條款、預期值表、落地順序、回退、要人裁:已讀,無 finding。驗收條款缺少時間總預算、大文件讀取、SIGHUP/Ctrl-C 與路徑解析根的測試,已分別併入上面各條。

## 固定席節點
- `Systems/bound-tests-gate`:它的 INVARIANT 是「code-loop check 對 impact 固定席合約綁的測試逐支真跑」。這份設計只在推送前掛鉤新增一段,不碰 code-loop check 的判定,不影響。
- `Systems/room-guard`、`Systems/test-guard`:這份設計只借用它們「跟分岔點比」的決策,不改它們的程式,不影響。
- `Systems/pitfalls-lint-adapter`:設計新增放行檔的 `contract:` 桶並改 `_lint_waivers_split`。我只從 spec 層面判斷會多一桶,既有四桶的計數邏輯需要在實作時回歸測試,現階段不構成破壞。
- 其餘節點(`secret-scan`、`reversibility-governance-ledger`、`hook逾時預算`、`csharp規則包`、`Issues/推送前其他閘的範圍在合過主線時會多算`、`棧別提問表態閘`):我沒有逐篇讀全文,只從 spec 引用處判斷,沒看到會破壞它們宣稱行為的地方。

最高等級:major;blocking 共 2 條
