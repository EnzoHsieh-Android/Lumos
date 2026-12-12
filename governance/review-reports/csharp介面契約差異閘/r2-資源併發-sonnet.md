severity: major

我逐節讀完整份 spec,並開檔核對重用的函式。spec 引用的函式與常數都存在。以下是資源、時間、併發面的 finding。

## U1
severity: major
blocking: 是:照字面實作會讓同一次推送裡一支文件的單檔逾時拖垮後面所有 ref,實作者會做出過擋的行為。

節:範圍 1〈時間預算〉「狀態檔」與「預算用完」;範圍 4〈定版叫法〉。

引句:「同一次推送後面要叫工具的 ref 一看到狀態檔記了逾時或剩下 0 秒,直接判沒比到、不叫工具」

問題:
- spec 同時有兩種逾時,卻沒定義哪一種會寫 `timed_out`。
  - 一種是每支文件 20 秒的單檔上限。
  - 另一種是共用預算用完。
- 照搬 `_ss_main` 的 `except _SsNotScanned as e: if e.timed_out: _ss_state_save(..., timed_out=...)`,任何一次叫工具逾時都會把整次推送標成 `timed_out`。
- 例子:`budget_sec` 60,第一個 ref 的某支文件跑到 20 秒單檔上限,預算其實還剩 40 秒。後面每個 ref 的每支文件都會被判「時間已用完」而被擋,訊息還寫成「用了幾秒、上限幾秒」,跟事實不符。
- 驗收條款 S5、S43 只涵蓋預算 3 秒、工具睡 5 秒的「預算耗盡」那一種。單檔逾時但預算未盡時 `timed_out` 該不該寫、同一 ref 其餘文件是否繼續,沒有任何條款。
- spec 要明定:只有共用預算耗盡才寫 `timed_out`(或單檔逾時只記 `used`),並補一條條款。

file: `scripts/lumos:61290-61293`(`_ss_scan`)與 `scripts/lumos:61019-61021`(`_ss_main`)。逾時走 `_SsNotScanned(timed_out=True)`,`_ss_main` 無條件存 `timed_out`。

## U2
severity: minor
blocking: 否:spec 自己宣稱「都在這個截止時間之內」,實作者照「原樣叫」會超出,但超出量有界,也不影響判定對錯。

節:範圍 1〈時間預算〉第二點;範圍 3〈取檔〉第 1、4 步;範圍 4〈找工具〉;〈重用與抽共用〉表。

引句:「從這一刻起算截止時間,問大小、讀內容、問版本、每支文件叫工具都在這個截止時間之內」

問題:spec 說原樣叫的函式,有三個沒有接受共用截止時間的參數。
- `_nodehome_cat_sizes(repo_root, specs, timeout=60, pre=())` 沒有 `deadline` 參數。只有 `_nodehome_cat_blobs_capped` 有。照 spec「兩版物件一起交 `_nodehome_cat_sizes`」寫,預設逾時是 60 秒,不看剩餘預算。局部複製時它還會連遠端抓缺的物件(限制⑱)。
- `_ls_tree_items(..., timeout=120)` 預設 120 秒。spec 最壞時間按 20 秒算「兩版檔案清單共 4 次」,實作者不明傳 `timeout=each` 就是 120 秒。
- `_ss_tool_version` 固定 5 秒、重試一次,不帶 deadline。這段又在 `t_tool` 之後,會計入 `used`。
- 後果:`oasdiff --version` 卡住時,每個 ref 白燒約 10 秒並記為「沒檢查」(不擋)。約 6 個 ref 後 `used` 超過 60 秒,之後的 ref 變成「預算用完 → 沒比到 → 擋」。同一個「工具壞掉」的原因,前面不擋、後面擋。
- spec 要逐個寫明「呼叫時傳 `timeout=min(each, 剩餘)`」,並決定問版本的耗時要不要計入 `used`。

file: `scripts/lumos:55374`(`_nodehome_cat_sizes` 簽章)、`scripts/lumos:52416`(`_ls_tree_items` 預設 `timeout=120`)、`scripts/lumos:60755-60765`(`_ss_tool_version` 用常數 `_SS_VERSION_TIMEOUT`)、`scripts/lumos:60800-60803`(`_ss_run_tool` 先問版本才檢查剩餘時間)。

## U3
severity: minor
blocking: 否:最壞時間的數字寫錯,實作行為(照 `_ss_git_each`)不受影響。

節:範圍 1〈時間預算〉第一點與〈最壞時間〉。

引句:「每次都卡到 20 秒的病態最壞約 14 分鐘一個 ref」

問題:
- 同一節第一點說上限是「`_ss_git_each` 的上限(20 秒與 `budget_sec` 取大的)」。預設 `budget_sec`=60,所以 `each` 是 60 秒,不是 20 秒。
- 40 次查詢乘 60 秒約 40 分鐘一個 ref。
- 依 spec 的出路調高 `budget_sec` 到 600,每次查詢上限就變 600 秒;設到 86400 就是一天。
- spec 要把這個代價寫進 Systems/contract-diff,而且寫成 14 分鐘是錯的。
- 「時間用完 → 調高 `budget_sec`」這條出路會連帶放寬叫工具之前所有 git 查詢的上限,出路文字沒講。

file: `scripts/lumos:60074-60078`(`_ss_git_each` 回 `max(_SS_GIT_EACH, budget)`)。

## U4
severity: minor
blocking: 否:記憶體與暫存碟峰值有界(兩版共 100 份,每份不超過 2 MiB),只是 spec 宣稱的上限比實作實際的鬆。

節:範圍 3〈取檔〉第 4、5 步;實務隱患〈大文件與時間〉。

引句:「交 `_nodehome_cat_blobs_capped(根, 物件編號, _VAULT_SAFE_FILE_MAX, deadline=截止時間, sizes=上一步問到的大小)`」

問題:
- spec 說這是「秘密掃描 `_ss_read_blobs` 用的同一支」,但漏了秘密掃描另外傳的 `max_total_bytes=_SS_READ_TOTAL`(64 MiB)。
- `specs` 最多 50 支,兩版共 100 份,每份最多 2 MiB。`cat-file --batch` 的 `capture_output` 加上 `out[pos:pos+size]` 的複本,峰值約 400 MB。接著 100 份各寫一次到暫存。
- 要不要傳總量上限、超過時哪幾支判沒比到,spec 沒寫。
- 「錯誤輸出只取最後一行」也沒給讀取上限。重用的 `_ss_read_text(path, limit)` 讀的是檔頭,不是檔尾;錯誤輸出超過上限時最後一行會被切掉。
- spec 要明寫總量上限的值,以及錯誤輸出改讀檔尾的作法。

file: `scripts/lumos:60364-60366`(`_ss_read_blobs` 傳 `max_total_bytes=_SS_READ_TOTAL`)、`scripts/lumos:55397`(`_nodehome_cat_blobs_capped`,`max_total_bytes` 選填預設無)、`scripts/lumos:60830`(`_ss_read_text(err_path, _SS_ERR_READ_MAX)` 讀檔頭)。

## U5
severity: minor
blocking: 否:欄位約定寫得跟共用函式的實際格式相反,但實作者先看到函式驗證就會發現。

節:範圍 1〈時間預算〉「狀態檔」。

引句:「這道閘只寫 `used` 與 `timed_out`,不寫 `tips`。狀態檔讀不到或內容壞掉當成沒有(方向是多等,不會少比)」

問題:
- 共用的 `_ss_state_load` 要求 `tips` 必須是列表,缺欄位就回 None,也就是「當成沒有」。`_ss_state_save` 永遠寫出 `"tips": []`。
- 如果實作者為了「不寫 tips」改掉 save 或另寫,load 會判壞檔,每個 ref 都從零開始算預算。整次推送合計的上限就失效,最壞變成 ref 數乘 `budget_sec`。
- 狀態檔寫不進去(碟滿)時也一樣無聲失效,spec 說的「整次推送合計不超過 `budget_sec`」只在寫得進去時成立。
- spec 要改成「`tips` 欄固定寫空列表、這道閘不使用」,並註明寫入失敗時上限失效。

file: `scripts/lumos:60697-60713`(`_ss_state_load` 的 `tips` 驗證)、`scripts/lumos:60717-60730`(`_ss_state_save`)。

## U6
severity: minor
blocking: 否:SIGKILL 殘留是 spec 已承認的限制,缺的是回頭條件;設定檔讀取也只是沿用秘密掃描的既有風險。

節:範圍 1〈暫存資料夾與收尾〉;〈重用與抽共用〉表 `_residual_blob_at` 那列。

引句:「只有 SIGKILL 或斷電會留下」

問題:
- 殘留的暫存資料夾沒有任何清掃者。專案規則是承認風險要附回頭條件。
- 殘留量實際上有界。`base/`、`rev/` 同名檔重用,工具輸出檔最多約 65 MiB(`RLIMIT_FSIZE`)。每次殘留約 70 MB。
- 另一點:spec 說設定檔經 `_ss_cfg_at` 讀,理由是「設定檔小」。`_residual_blob_at` 是 `git show` 整檔讀入、沒有大小上限。
- 這會對最多 8 個主線候選版本、加被推版本、加基準版本各讀一次。
- 這一段每個 ref 都會跑,連沒開閘的專案也一樣。「小」只是假設。這是秘密掃描已有的風險,這份是照搬。
- spec 要補一行 `REVISIT` 或寫出不處理的理由。

file: `scripts/lumos:73809-73811`(`git show` 無上限)、`scripts/lumos:59994`(`_ss_cfg_at` 呼叫 `_residual_blob_at`)。

## 逐節結論
- 摘要、白話、為什麼、用詞、實測、〈結果種類〉、〈沒裝沒比到〉、〈每樣接在哪一道〉:已讀,無 finding。
- 範圍 2(設定)、5(放行)、6(掛鉤)、7(抽共用)、8(文件):已讀,與資源併發無關,無 finding。
- 範圍 6(掛鉤)我核對了 pre-push 的 `$_PP_TMP`:每次推送由 `mktemp -d` 新建,EXIT 陷阱整個刪除。所以狀態檔不會殘留到下一次推送,也不會和 `secret-scan-state.json` 互踩,檔名不同。這部分沒問題。
- 範圍 3(基準與取檔)、範圍 4(叫工具):U2、U4。
- 〈照實講的限制〉、〈自建的機制〉、〈不做〉、〈依據來源〉、〈舊否決比對〉、驗收條款:已讀。條款缺 U1 說的那一條。

## 實務隱患逐類
- **時間**:U1、U2、U3。
- **記憶體**
  - 工具端有 `_SS_RSS_MAX`(2 GB)輪詢。
  - lumos 端解析 64 MiB 的 JSON 輸出,我實測峰值約 393 MB 常駐。這個量有界,可接受,無 finding。
  - 取檔的峰值見 U4。
- **磁碟**:`base/`、`rev/` 同名檔重用、工具輸出 `{name}.out` 重用,所以不隨文件數累加。無 finding。
- **子程序**
  - `_lint_wait` 逾時、例外、`BaseException` 都會 `_kill_proc_group`;`_lint_spawn` 用新 session 與 `RLIMIT_FSIZE`。與 spec 描述一致。
  - 暫存資料夾四種情況(正常、逾時、例外、被中斷)由 `finally` 的 `rmtree` 加 `_lint_wt_end`/SIGTERM 的 `_lint_wt_reap` 處理,屬實。
  - 我另外用 YAML 別名炸彈餵 oasdiff,它在 0.13 秒內以 102 拒絕,峰值 0.7 MB。
- **一次推送多個 ref、狀態檔**:U1、U5。
- **掛鉤被中斷**:已核對,無 finding。
- **固定席節點(bound-tests-gate)**:不影響。
  - 它宣稱的 INVARIANT 是 `code-loop check` 對固定席合約綁的測試逐支真跑。
  - 這份設計只在 pre-push 加一段、CI 加一個安裝步驟、並改 `_CI_TEST_TOOL_STEPS` 那一組守衛,沒有碰 `code-loop check` 的判定路徑。
  - 〈連帶要改的〉第 7 項只改該節點 WHY 摘要裡的閘數,不動 INVARIANT 行。

最高等級:major;blocking 共 1 條
