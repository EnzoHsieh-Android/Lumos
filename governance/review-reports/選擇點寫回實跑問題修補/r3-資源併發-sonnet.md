severity: major

我讀完了整份 r3-snapshot.md,對照 `scripts/lumos` 看過 `_kill_measure_singles`、`_KillPrep`、`_KillCovBase`、`_choice_tree_oids`、`_drift_list`、`_situation_rule_point_seg`、`_situation_rule_cands_reach`。固定席節點:

- 〈Systems/規格閘〉:不影響。這份只改父條款候選與寫回判法,沒動它列的合約。
- 〈Systems/guard-kill〉:不影響。兩條 INVARIANT 是 guard kill 的 rc 優先序,以及 `--json` 成功跑完時 stdout 恰一行 JSON。計劃只在 `_kill_measure_singles` 多一個選用參數,新增的訊息都走 stderr,兩條合約都碰不到。

1.
severity: major
blocking: 是。照字面實作,在「快取資料夾有、但每支測試都存不進去」的專案上,每次跑都白白花掉一半時限,而且訊息說謊。
範圍 4 把「能不能存」的條件寫成只看資料夾拿不拿得到,實際上要看每支測試存不存得進去。
引句:「只在續跑快取資料夾拿得到(`self.cache` 不是 None)時才把它傳進去」
file: `scripts/lumos:31519-31523` `_KillPrep._cache_path` 在 `blob_of` 沒有該測試、或值含 `_CHOICE_TESTS_UNKNOWN` 時回 None,就算 `self.cache` 不是 None 也一樣。
file: `scripts/lumos:32431-32436` `store` 這時改把覆蓋資料檔寫到 scratch,不進續跑快取,基準檔也不存。
file: `scripts/lumos:90510-90511` `_choice_test_blobs` 在 git 逾時或「測試路徑裡找不到那支」時,把全部測試記成 unknown。
時序:預設 1800 秒,R 約 1700。資料夾拿得到,但整批 blob 都是 unknown(例如 sourceSets 改過根目錄、或 git grep 逾時)。
- 第 1 次:`partial` 為真,量基準一路量到剩下 850 秒才收手,量到的全進 scratch。
- 分析之後,幾乎每個壞法行都至少有一支測試「時間不夠」,於是整行判不明、改跑全部守的測試。
- 壞法階段只剩約 700 秒。
- 第 2 次:快取裡一個檔也沒有,重來一次。
改前每次只量 2 支,把時間留給壞法。這個專案現在每次都少一半壞法時間,而且不會前進。
收手訊息會印「已量的留在續跑快取…再跑一次會接著量」,跟事實相反。
〈實務隱患〉只寫了「個別測試所在檔算不出來時那幾支存不進快取」,沒涵蓋「全部都存不進」。
修法:傳 `partial` 的條件改成「todo 裡至少有一支 `_cache_path` 非 None」,或「全部存不進」就當沒快取。S8 補一案:`self.cache` 有、`blob_of` 全 unknown,`partial` 應為 None。

2.
severity: minor
blocking: 否。只是一行訊息跟事實不符,不影響結果。
範圍 4 最後一條的「覆蓋分析這次沒做」訊息無條件寫「已量的在續跑快取」。前一條已為「快取拿不到」另分支,這一條漏了。
引句:「已量的在續跑快取,把 --max-seconds 調大再跑」
file: `scripts/lumos:31555-31556` 「時間不夠」出口在 `_analyze` 裡,這時 `self.cache` 可能是 None(`_choice_cov_dir` 失敗),`_cache_path` 也可能全是 None。這兩種情況下量到的都不會留到下次。
另外 X、Y 取整:`remaining()` 在 hang 超時之後可能是負數,字面「無條件進位」會印出「只剩 -37 秒」。
修法:這一行同樣依 `partial` 是否為 None 分兩句,Y 取 `max(0, …)`。

3.
severity: minor
blocking: 否。這是既有行為在新機制下的後果,〈回退〉的觀察欄位抓得到。
「一半」門檻只在每支開跑前判,下一支掛住時照舊可以用掉 2 × 600 秒。不能存進快取的測試每次都排在 todo 最前面。
引句:「一支測試掛住時照舊會跑到它自己的上限」
file: `scripts/lumos:32411-32425` 與 `scripts/lumos:32447-32470` 掛覆蓋逾時(rc 非 0 或 `res[3]`)走 `red_rerun`。`cap == full` 時不掛覆蓋再重跑一次,上限同樣是 600 秒。結果只進 `c.baselines`,不呼叫 `store`,所以不進續跑快取。
時序:守的 378 支裡第 40 支一定逾時(掛覆蓋與不掛都是 600 秒)。
- 第 1 次:前 39 支約 600 秒進快取,第 40 支掛 600 加 600 秒,在 1800 秒總時限用盡時被截斷,一個壞法都沒跑。
- 第 2 次:前 39 支命中快取,第 40 支排在 todo 最前面,再吃掉約 1200 秒;量到 1 支時 `remaining` 只剩約 500,低於一半門檻,收手。這次新量 0 支。
- 之後每次都一樣,第 41 支以後永遠量不到。
這時訊息說「這次新量 0 支…調大 --max-seconds」,方向其實不對。
修法:todo 排序把本次已知紅或逾時的測試放最後,或這類測試掛住時整次收手並訊息點名。至少在〈實務隱患〉寫明:不可快取的測試會卡住進度,觀察欄位是連續兩次 `cov_cached` 相同。

4.
severity: minor
blocking: 否。逾時只會退回既有行為,多花約 40 秒,不會做錯。
範圍 1 說兩個提交都用 `_choice_tree_oids`「帶時限」,實際上完整提交編號那條路完全不吃 `deadline`。
引句:「兩個提交的物件編號都用覆蓋指紋讀端既有的 `_choice_tree_oids` 讀、帶時限(`deadline`,沿用這條路既有的 `_CHOICE_CLI_SCAN_TIMEOUT`)」
file: `scripts/lumos:90488-90490` `_LENS_SHA_RE.fullmatch` 成立就走 `_drift_list` / `_drift_oids`,這兩個沒有 timeout 參數。
file: `scripts/lumos:68337-68348` `_drift_list` 呼叫 `_nodehome_list` 時用預設的 20 秒。
〈用詞〉第 ③ 項要求 `head_sha` 是完整編號,被讀的提交 `head` 也是完整編號,所以實作時 `deadline` 完全失效。實際上限是兩次 ls-tree 各 20 秒;逾時就回 None,依〈用詞〉算「變了」,退回指去 `--reach-only`,也不會寫壞。
另外,`_situation_rule_cands_reach` 只收三個選用參數,沒有 `point_seg` 裡那個區域變數 `deadline`(`scripts/lumos:94547`)。字面做法只能在函式內另建一個 +300 秒,等於 point_pick 在 `point_seg` 已用掉最多 300 秒之外再給 300 秒。spec 沒寫 deadline 從哪來,也沒寫完整編號路徑忽略它。
修法:spec 寫明「完整編號路徑實際上限是每次 git 20 秒,逾時回 None 算變了」,不要寫「帶時限」。或者讓 `_choice_tree_oids` 的完整編號路徑也吃 `deadline`。
後面的事(插入條款、殺傷力那一步)有各自的逾時,這個預算不會被吃光。這部分已查過,無 finding。

5.
severity: minor
blocking: 否。只影響訊息裡的數字與一句話。
範圍 4 的支數算法沒定義清楚,字面實作有三個歧義。
引句:「支數從它自己手上的覆蓋資料數(這次要量的清單裡現在有覆蓋資料的、沒有的),不改 `_kill_measure_singles`」
- 「連同續跑快取共 B 支」若用 `prep.cached_n` 反推,會出錯。`scripts/lumos:32385` 的 `cached_n` 跨平台累計,多平台時第二個平台的 A 會被前一個平台的快取數扣錯。應明定 B = `len(cb.got)`,A = 呼叫前後 `got` 的差。
- 「還差 C 支」若定義成「沒有覆蓋資料的」,會把「名稱檢查沒過」(`scripts/lumos:32376-32377`)與已量但紅、沒產出的測試也算進去。這些永遠補不齊,卻被說成「再跑一次會接著量」。
- 「一支都沒新量成」若用 A = 0 判,第一支已量完但掛覆蓋紅(沒進 `got`)時也成立,會說「連一支都量不完」,其實是這一支沒有覆蓋資料。
修法:A、B、C 的取法在範圍 4 裡逐一寫明,C 只算 todo 裡「沒進 baselines 的」。

實務隱患(依鏡頭逐類):

- 時間預算:有隱患,見 1、3。一半門檻只在每支開跑前判。總時限被一支掛住的測試吃光時,分析與壞法階段都做不成。
- 暫存與快取:有隱患,見 1、2。「資料夾拿得到」不等於「存得進去」。寫入順序(先 `.exec` 後 base)被中斷時會留下只有 `.exec` 的半套。這點已查過:`cached()` 兩個都要,缺一就把兩份刪掉重量,不會誤用,無 finding。
- 子程序:無。這份不新開子程序。`partial` 只在 `_kill_measure_singles` 內決定要不要多呼叫 `_kill_run`,中斷收尾走原本的 `after`、`_KillHalt`。平行分片各自量同一批測試,寫的是同名檔且用原子寫入,內容相同,spec 已在〈實務隱患〉誠實列出。

各節:〈白話〉〈為什麼〉〈實測〉〈用詞〉〈範圍〉1、2、3、5、6〈不做〉〈驗收條款〉〈預期值表〉〈回退〉〈審計修正紀錄〉已讀,無獨立 finding。其中 S7 假時鐘預期值我手算了五案,全部符合字面規則,例如案 ① 得 3 支回 False、案 ③ 得 3 支回 True。

最嚴重 severity:major;blocking 共 1 條。
