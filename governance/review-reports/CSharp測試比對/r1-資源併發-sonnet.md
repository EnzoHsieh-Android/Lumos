severity: major

審查範圍:資源與併發鏡頭。我讀完了整份快照,並對照主線與選擇點那批(l2b `cdd0f361d`)的程式。實驗用 ast-grep 0.51.2 和 corpus-cs 的 Sonarr 裸倉庫跑,事後已刪我的臨時目錄。

1. 自訂屬性名沒有「是屬性類別」的篩選,名單隨專案膨脹,超過約 64KB 後 `git grep` 直接失敗,整次比對記成出錯
severity: major
blocking: 是 — 不改,實作者會照字面把所有繼承 `…Test` 的類別當自訂屬性,在大專案每次推送都比對出錯
引句:「命中檔再用 Python 正則跨行確認是類別宣告、取出屬性名」
- 範圍 1 第 1 步的樣式是 `:` 後接任何以 `Test`、`Fact` 等結尾的名字,所以 `class X : CoreTest<Y>` 這類測試基底類別也會命中。計劃只要求「確認是類別宣告」,沒有要求類別名以 `Attribute` 結尾或實際繼承屬性。
- 實測:Sonarr 裸倉庫 HEAD 的 3013 支 `.cs` 命中 445 支,抽出 432 個不同類別名,沒有一個以 `Attribute` 結尾(例如 `InitialUserServiceFixture : CoreTest<…>`、`MainPagesTest : AutomationTest`)。樣式還會比中字串和三元運算式(`"Sonarr: Test Message …"`)。
- 這 432 個名字拿去組第二輪 `git grep -E` 的樣式,長度約 11.6KB,還跑得動(0.5 秒)。
- 我另用 Sonarr 倉庫測 `Name%d_Fixture` 這種合成名字,到約 3800 個名字、樣式長 63KB 時仍回 rc=1(正常),到 4000 個名字、樣式約 69KB 時 `git grep` 回 rc=128(`fatal: command line, …`)。
- 依範圍 1 第 1 步,rc≥2 當比對出錯,block 專案會被擋。Sonarr 密度推算約 1.7 萬支 `.cs` 的專案就會超過。
- 多層繼承最多追三層,每層名單只增不減。
- 缺的規則:名字上限、`Attribute` 尾或確實有 `: <已知屬性>` 鏈才收、超過上限時的歸屬。

2. 回傳碼 ≥2 被歸成 `cs-parse-error`,工具或設定壞掉會被誤報成「語法樹有錯誤」,單檔時還會擋
severity: major
blocking: 是 — 不改,實作者會把 ast-grep 或規則包壞掉判成剖不出又改到的擋下候選,跟既有「環境不可用→自動放行」分類相反
引句:「逐檔掃描時那支失敗種類是 `rc`(回傳碼 ≥2)」
- 實測 ast-grep 0.51.2:規則 YAML 打錯時 rc=8;有語法錯誤的 `.cs` 在沒有 `syntax-error` 規則時 rc=0(語法錯是靠 ERROR 節點規則的命中回報,不是回傳碼)。所以 rc≥2 是工具、設定或版本不合,不是剖不出。
- 範圍 8 的「回傳碼非 0/1 的歸屬」規定:只有 1 支 C# 檔時一律歸 `cs-parse-error`;再依「改到」規則判成 `tq/unparsable` 候選並擋。換版 ast-grep 後設定不相容、或規則包壞掉,改一支 C# 測試檔就被標成「語法樹有錯誤」擋下,要逐支放行(指紋含新版物件,每改一次再放一次)。
- 2 支以上才走整次出錯。同一個壞法,1 支擋成「剖不出」,2 支擋成「沒跑完」,語意不一致。
- 主線 `_lint_new_tools` 有「環境不可用→自動放行」分流,這裡沒有對應。判法缺口:缺一個能分辨「這支檔壞」與「工具壞」的探針(例如先對內建樣本跑一次)。

3. 「記憶體尖峰是單檔」的宣稱與設計矛盾,串流讀取也沒說先看表頭大小再讀
severity: minor
blocking: 否 — 數字只是宣稱錯,實作者仍會照 `_TG_MAX_TOTAL` 保留內容,但串流讀法若先 `read(size)` 再比上限會被一個巨檔撐爆
引句:「這樣記憶體尖峰是單檔(≤ `_TG_MAX_BYTES`),正式碼不排擠測試檔的額度(S49)。」
- 判成測試檔的內容要保留到後處理(新舊兩版都要比對),上限是 `_TG_MAX_TOTAL` 的 200MB,不是單檔。
- 轉成字串並統一換行後,Python 側可能是這個量的 2 到 3 倍。S28 只量 2MB 的情境,沒有任何接近上限的記憶體量測。
- 範圍 1 第 2 步只說「先讀表頭再讀內容」,沒說表頭的大小超過 `_TG_MAX_BYTES` 時要分塊丟棄、不先讀進記憶體。主線既有的 `_nodehome_cat_sizes` 先問大小就是為了這個,新串流讀法沒有對應規定。
- 判法缺口:一支 1GB 的 `.cs` blob(例如產生檔)走進去就吃掉 1GB。

4. 時限與兩版掃描的接線沒定義,S28 的 120 秒跟掃描自己的 120 秒重疊
severity: minor
blocking: 否 — 實作者可自行補,但會把常數與參數接線散在選擇點那批的共用函式裡,而且 S24 要「把常數調小」卻沒名字
引句:「`lumos test-guard` 單獨跑(`cmd_test_guard` 現在呼叫 `_tg_analyze` 不帶截止時間)時給 120 秒,**只當 C# 掃描那一段的總時限**」
- 單獨跑時 C# 掃描最多 120 秒,另加分類讀取、兩輪 `git grep`、後處理,這些都沒有時限。S28 卻要求整次 `lumos test-guard` 在 120 秒內結束。兩者不重疊才成立,但計劃沒說。
- 「六成」「30 秒」沒有常數名字,S24 卻寫「測試裡把單檔上限常數調小」。
- 範圍 2 的 `_choice_scan` 要改四處的清單裡沒有「單檔 30 秒上限」。現況 `_choice_scan_each` 把整個剩餘時間給每支檔。這個上限要加在 `_choice_scan_each` 呼叫 `_choice_scan_one` 的那一行,而且預設不能動到選擇點的行為,計劃沒指明。
- 新舊兩版如何餵進 `_choice_scan` 沒寫。現況 `texts` 是 `{路徑: 文字}`,同一路徑的兩版會相撞。掃描檔數是 2×N。
- S28 的「500 支」沒說是一版還是兩版。我量到 3 條簡單規則下輸出約為原始碼的 34 倍(1000 支共 1.27MB 產生 43.7MB),比計劃引的 28 倍高。依此,500 支×4KB=2MB 的新版單版就約 70MB,超過 64MiB,所以 S28 的標準情境整批一定退回逐檔。計劃說這是常態,但整批那次是白跑。
- 逐檔我實測每支約 8ms,量級可接受。

5. 掃描失敗改成結構化原因,但只改了四個函式,沒提既有呼叫端與測試
severity: minor
blocking: 否 — 實作時測試會紅,但計劃寫「選擇點照舊」卻沒列要同步的呼叫端
引句:「第三個回傳值 `bad` 現在是 `{檔: 自由文字}`,改成 `{檔: (種類, 文字)}`」
- l2b 的兩個呼叫端把 `bad[rel]` 當文字用。一處是 `_choice_scan` 的選擇點呼叫端(`bad.update({rel: str(e)…})` 加 `res["unverified"].append((rel, bad[rel]))`),另一處是 `_choice_compute`。
- l2b 的 `test_lumos.py` 至少有十餘處 `_choice_scan(...)` 呼叫,其中數處斷言 `bad` 的內容。
- 計劃只說選擇點「傳型錄前綴」,沒有列要跟著改的呼叫端與測試,也沒有說選擇點那邊是否要保留文字版回傳。

6. 擋下事件每候選一筆,沒有上限,而且每筆可能各開一個 `git rev-parse`
severity: minor
blocking: 否 — 候選數少時沒事,但剖不出的專案(計劃自己舉 npgsql 146 支)一次改動可寫出上百筆
引句:「`_codeloop_lint_new_step` 對每筆擋下的 C# 候選各記一筆 `blocked-cs-candidate`」
- 主線 `_gate_event` 在沒帶 `head_sha` 時每次呼叫都執行 `git rev-parse HEAD`(`scripts/lumos` 的 `_gate_event` 本體)。
- 計劃沒說要預先算好 `head_sha` 傳入,也沒說上限或彙總。
- 同一候選在 pre-push、`--keep-going`、`code-loop pass` 各記一次(S44 已承認),所以筆數是候選數×路徑數,寫進版控治理帳。
- 判法缺口:沒有每次事件數的上限或彙總規則。

7. 分類讀取先做嚴格解碼,舊編碼的正式碼 `.cs` 全部變成「測試檔沒檢查到」
severity: minor
blocking: 否 — 只報不擋,但會製造大量雜訊
引句:「有 BOM 以外的 UTF-16/32 特徵或嚴格 UTF-8 解碼失敗 → `cs-unreadable`(子類 `encoding`)。」
- 分類在判有沒有測試屬性之前就解碼,所以 Big5 或 Latin-1 的舊正式碼 `.cs`(沒有任何測試屬性)也歸 `cs-unreadable`,進 `unseen`,誠實層算成「C# 沒檢查到」。
- 計劃自己的樣本就有 Big5 檔(S23)。
- 先判屬性(測試屬性名是 ASCII)、判成測試檔才要求嚴格解碼,可以避免這件事。計劃沒做這個順序。

8. `_lint_new_clean_stale` 的新分支位置沒指定,放在 `.lumos` 早退之後會讓 S40 的場景失效
severity: minor
blocking: 否 — S40 的測試會抓到,但計劃沒寫位置
引句:「所以**擴充它加一個「系統暫存區目錄」分支**,認得上面的比對專用前綴」
- 現況函式在處理完系統暫存區的 `lumos-lint-*.sarif` 之後,遇到 `.lumos` 不存在就 `return`,才處理 `lintbase-*`。
- S40 場景是「沒宣告檢查工具的專案」,通常沒有 `.lumos`。新分支必須放在那個 `return` 之前,計劃沒寫。

併發與其他資源面,已讀無 finding 的部分:
- 兩次推送同時跑:暫存夾用 `tempfile.TemporaryDirectory` 隨機名,`_LINT_WT_REG` 是每個程序自己的全域,不共用。我查了 `_lint_new_guard` 的呼叫點,只有判定函式與關閘路徑兩處。`_lint_new_wt_verdict` 沒有呼叫它,所以「外層已在工作樹模式」那條分支對這功能不會走到,SIGTERM 收尾成立。治理帳寫入是 `O_APPEND` 單次寫。
- 超過一天的清殘骸用目錄 mtime,不會誤刪另一個正在跑的掃描。
- Ctrl-C:`_choice_scan` 的 `finally` 加 `_choice_sg_run` 的 `except BaseException` 會收掉 ast-grep,沒有新問題。
- 逐檔 8ms 與 `git grep` 兩版(corpus 各倉庫 0.03 到 0.2 秒)沒有量級問題。

子一範圍:共用清單那份 `_cs_test_attr_pattern()` 接受的額外名字沒有數量上限或長度上限。本份第 1 步會餵它大量名字(見 finding 1),交編排者判斷要不要在共用清單加上限。

實務隱患逐類:
- 金流、對外送出、不可逆:排除理由成立。比對只讀 git 物件,寫自己的 `/tmp` 暫存夾,`_lint_wt_resolve_tool` 不吃 repo 內的同名執行檔。唯一刪檔動作是清自己前綴的殘骸。
- 守衛面:沒有排除,該節有答。上面幾條是補的洞。

圖譜鏡頭:
- Systems/test-guard 的「比對出錯不 fail-open」:計劃以部分偏離記錄(`cs-scan-timeout`、`cs-no-tool` 只報不擋),並在落地時 `decision-add`。不新增破壞,但 finding 2 會讓這條合約被誤觸發(工具壞變成 `tq/unparsable` 擋下)。
- Systems/規格閘的整批掃與退回逐檔:共用,不破壞。finding 5 的 `bad` 形狀變更會影響它的呼叫端。

最嚴重等級 major,blocking 共 2 條(1、2)。
