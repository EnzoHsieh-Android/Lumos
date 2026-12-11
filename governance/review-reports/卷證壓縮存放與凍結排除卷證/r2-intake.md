# 卷證壓縮存放與凍結排除卷證 設計審第 2 輪收貨(2026-12-11,high)

## 機械收貨

- 6 席(正確性、邊界、資安、合約、通才、架構對齊,都是 sonnet)同時派、全部交回後才一次存檔;六份都已是正規化格式,檔級都是 major。
- 引句核對(對 r2-snapshot.md):正確性、資安、合約、架構對齊四席全數錨定。邊界 9 句有 1 句沒過(b7 引「兩次都過才刪原檔」,短於 10 字下限);通才 11 句有 2 句沒過(g5 同一句短引、g11 引的是 scripts/lumos 裡的程式訊息,不在快照)。三條都在下面重現表各有一列,編排者 grep 找到原文、HIT。
- 外家席沒派:單家族視角。
- 固定席:各席回報派工附到計劃連結的兩篇 Systems 節點,沒有 ★INVARIANT★ 類合約行;合約席指出 `Systems/loop-convergence-recording` 的「record 完刪檔照樣擋」措辭落地時要補例外(實作時一併改,不影響本輪處置)。
- 本輪代裁依據:編排者依使用者「無人值守,你代簽」「無人值守,你幫我做最佳判斷」「你決定就好，或是你以專業角度來重新決策？」「啟動無人值守」授權代裁,待使用者複核。

## 重現表

發現編號:正確性 c1–c6、邊界 b1–b9、資安 s1–s7、合約 k1–k10、通才 g1–g11、架構對齊 a1–a6(照各席報告條序)。

| id | 指令 | 輸出摘要 | 結果 |
|---|---|---|---|
| c1 | 編排者重現:preset 6 壓 64 MiB 全零、輸出上限 4 MiB、照計劃讀法(每次 1 MiB、輸入 64 KiB、單一 bytearray),`tracemalloc.get_traced_memory()` 取尖峰 | 尖峰 14.04 MiB,舊門檻 4+2+1=7 MiB 不可能過;多出的是 preset 6 的 8 MiB 字典 | HIT |
| b1 | 編排者重現:同 c1 的量法;另造 64 位元組、LZMA2 dict_size 宣告 256 MiB 的 `.xz` 照計劃讀法解 | 前者尖峰 14.04 MiB;後者尖峰 256.07 MiB,輸出上限管不到 | HIT |
| s1 | 編排者重現:宣告 256 MiB 字典的 64 位元組檔;同一檔改用 `LZMADecompressor(format=FORMAT_XZ, memlimit=64 MiB)` | 無上限時尖峰 256.07 MiB;memlimit 64 MiB 時丟 `LZMAError: Memory usage limit exceeded` | HIT |
| s2 | 編排者重現:同 c1;另驗 preset 6 與 preset 9 在 memlimit 64 MiB 下 | preset 6 尖峰 14.04 MiB(舊門檻 7 MiB);preset 6 可正常解、preset 9 被拒(編排者另以 `python3.14` 跑 `lzma.compress(..., preset=9)` 再 `LZMADecompressor(memlimit=64<<20)`,輸出 `9 err Memory usage limit exceeded`) | HIT |
| k1 | `grep -n "_RETRO_MAX_BYTES = \|def _retro_read_bytes\|_retro_read_bytes(path, limit=None)" scripts/lumos` | `_RETRO_MAX_BYTES = 256 * 1024`;`def _retro_read_bytes(p, limit=_RETRO_MAX_BYTES):`;`_codeloop_pass_read_verdict` 裡 `raw, err = _retro_read_bytes(path, limit=None)` | HIT |
| g3 | 同 k1 的 grep | 同上:預設 256 KB,範本那支明確帶 `limit=None` | HIT |
| k2 | `git -C <工作樹> ls-files governance/review-reports` 取副檔名統計;`git -C <工作樹> ls-files -s governance/review-reports` 取模式統計 | 副檔名:.json 1849、.md 1336、.txt 690、.patch 542、.log 521、.jsonl 95、.bundle 20、.diff 4;模式:100644 19689、100755 5(全是 `.sh.txt`)。席報告列的 .stdout、.trx、.tsv 在這個工作樹沒有(工作樹版本較舊或席位看的是別的樹),但 .bundle、.diff 不在舊白名單、100755 的 `.sh.txt` 在白名單內卻有執行位元,核心主張成立 | HIT |
| g1 | 讀 scripts/lumos 的 `_replay_git_blob` 與 `cmd_loop_replay` 凍結端閉包迴圈 | `_replay_git_blob` 先 `git rev-parse HEAD:<p>`,失敗回「還沒 commit 進版控」;凍結端對閉包每份報告與快照呼叫它,有錯就印「擋下:凍結前置檢查沒過——…;先把卷證 commit 進版控再凍」、rc2。閉包含判定輪全席與 `_gated_seat_rows`,新一輪卷證與舊輪大原檔都要先在 HEAD | HIT |
| a1 | 讀 scripts/lumos 的 `_codeloop_pass_read_verdict` | 步驟 `_repo_path_unsafe` → `os.path.lexists` → `_retro_read_bytes(path, limit=None)` → `json.loads` → 驗 verdict.rc 為整數、fails 為清單、round 非空字串、all_row_shas 為字串清單;不驗 rows。計劃原文另寫一套、要求 rows,兩套定義會分岔 | HIT |
| b7 | `grep -n "兩次都過才刪原檔" governance/review-reports/卷證壓縮存放與凍結排除卷證/r2-snapshot.md` | 1 筆,在〈做法〉壓縮指令「寫入順序」那一行(引句只是短於 10 字下限,原文在快照) | HIT |
| g5 | 同 b7 的 grep | 同上 1 筆 | HIT |
| g11 | `grep -n "代碼審的凍結材料應該是整條分支的 diff(git diff <merge-base>..HEAD)" scripts/lumos` | 1 筆,在 `_disposal_security_step` 抓不到檔名時印的「在意的原因」那一行(引的是程式訊息,不在快照) | HIT |
| k10 | 讀計劃快照〈範圍取捨〉與 SKILL.md〈收尾順序〉、「只認機械閘和上限(high 上限 3 輪)」那條 | 事故檔是最新一輪的快照,要多開一輪才能壓;多一輪可能撞 high 3 輪上限,快照沒寫怎麼走 | HIT |
| b3 | `grep -n "verdict" governance/autonomous_loop/replay_weekly.py` | 每週回放用 `rdir.glob("*/verdict.json")`,只掃現行判定檔;scripts/lumos 的 `_replay_write_verdict` 重凍時把舊檔改名成 `verdict-<時間>.json` | HIT |
| a2 | 讀 scripts/lumos 的 `_canary_ledger_scan` 與 `_disposal_round_groups` | 前者回 by_loop(篩掉規格閘留痕與結局帳)與 bad_by_loop(有 round 鍵但不是字串,含 null),缺鍵不算壞;後者對缺鍵與 null 一律每筆自成一組。兩者對 null 判法不同,本輪定為「缺鍵與 null 都拒絕」 | HIT |
| 其餘 | 多席獨立一致或附了程式位置;編排者讀程式時順帶核對 `_prov_read` 的 try 範圍、`_write_bytes_atomic` 沒有 fsync、`cmd_seat_check` 讀 materials、`_disposal_security_step` 判法、`loop compress` 已存在 | 與席報告一致 | 採信 |

## 發現與處置(49 條:48 折入、1 放行)

| id | 席 | 原報等級 | 一句內容 | 處置 |
|---|---|---|---|---|
| c1 | 正確性 | major | S3 記憶體門檻用 preset 6 壓的檔做不到(實測 14 MiB 對 7 MiB) | 折入甲組 |
| c2 | 正確性 | minor | `_prov_read` 原檔與 `.xz` 都不在時第二欄放誰兩處寫法不同;NUL 路徑會被誤導去試 `.xz` | 折入庚組 |
| c3 | 正確性 | minor | 沒有 fsync、刪原檔失敗沒有離開碼、取最大會把 rc1 蓋成 rc2 | 折入己組 |
| c4 | 正確性 | minor | 消費專案的 `.gitignore` 沒有 `*.tmp-wlf` | 放行:只有被強制砍掉才會留下暫存檔、`git status` 看得到、記帳時大檔提醒會唸;替消費專案寫忽略行要動安裝流程,不在這個小改動範圍;計劃補一行 REVISIT(2027-03-11 查消費專案有沒有提交這類殘檔) |
| c5 | 正確性 | minor | 「秘密掃描本來就排除卷證資料夾」查無出處 | 折入壬組 |
| c6 | 正確性 | minor | 資安席一步留住位元組會多份同時駐留;共用快照重複解壓;1 GiB 測試檔要分塊造 | 折入庚組 |
| b1 | 邊界 | major | S3 門檻測不過,而且上限管不到檔頭宣告的字典 | 折入甲組 |
| b2 | 邊界 | minor | 資安席一步改用位元組沒寫解碼寬容度與保留方式 | 折入庚組 |
| b3 | 邊界 | minor | 歸檔判定檔 `verdict-<時間>.json` 回放會誤報漂移 | 折入辛組 |
| b4 | 邊界 | minor | 會 resolve 的呼叫端遇斷鏈符號連結時 `.xz` 從哪個路徑衍生沒寫 | 折入庚組 |
| b5 | 邊界 | minor | NUL 路徑、`.xz` 是資料夾時讀側例外沒包進同一個 try | 折入庚組 |
| b6 | 邊界 | minor | 回退腳本 `.restore-tmp` 殘檔會卡死重跑、不在 `.gitignore` | 折入壬組 |
| b7 | 邊界 | minor | 寫完 `.xz` 到刪原檔之間沒有 fsync | 折入己組 |
| b8 | 邊界 | minor | 秘密掃描那句查不到出處 | 折入壬組 |
| b9 | 邊界 | minor | 「引用它的帳列」先篩不先篩沒寫;只用 spec_path 引用時訊息會講成指紋不符 | 折入丙組 |
| s1 | 資安 | major | 字典炸彈:幾十位元組的檔就能要出數百 MiB 到 GiB 記憶體 | 折入甲組 |
| s2 | 資安 | major | S3 tracemalloc 門檻在 preset 6 下做不到 | 折入甲組 |
| s3 | 資安 | minor | 秘密掃描前提沒依據,舊輪快照可能有只留在快照裡的內容 | 折入壬組 |
| s4 | 資安 | minor | 凍結前停下規則漏了符號連結與子模組 | 折入戊組 |
| s5 | 資安 | minor | 資安席一步把每筆位元組都留住,尖峰變加總 | 折入庚組 |
| s6 | 資安 | minor | 沒有 fsync,斷電時 `.xz` 可能是空的而原檔已刪 | 折入己組 |
| s7 | 資安 | minor | 回退腳本 `.restore-tmp` 不在 `.gitignore`,解壓也沒上限 | 折入壬組 |
| k1 | 合約 | major | 判定檔讀取沒寫 `limit=None`,大迴圈永遠壓不了 | 折入乙組 |
| k2 | 合約 | major | 紀錄類副檔名白名單太窄,會擋正常卷證 | 折入戊組 |
| k3 | 合約 | minor | 凍結前第二條指令 `git diff --summary` 沒給範圍與路徑規格 | 折入戊組 |
| k4 | 合約 | minor | 解壓記憶體宣稱沒涵蓋字典記憶體;1 GiB 測試輸入要調小常數並串流造 | 折入甲組 |
| k5 | 合約 | minor | 刪原檔失敗沒定義離開碼,取最大會蓋掉 rc1 | 折入己組 |
| k6 | 合約 | minor | seat-check 也讀派工單材料,歸類錯 | 折入壬組 |
| k7 | 合約 | minor | 資安席一步實際判法不是交集,相容只分析單向 | 折入壬組 |
| k8 | 合約 | minor | 秘密掃描那句查無出處 | 折入壬組 |
| k9 | 合約 | minor | 中途重凍後第 6 步凍結沒寫要帶 `--note` | 折入丁組 |
| k10 | 合約 | minor | 事故檔是最新一輪,必須多開一輪才能壓,跑滿上限時怎麼走沒寫 | 折入丁組 |
| g1 | 通才 | major | 重凍那一步照字面做會被凍結前置擋下(閉包檔還沒提交) | 折入丁組 |
| g2 | 通才 | minor | 為壓檔多開的那一輪是什麼沒說,可能出現空轉輪 | 折入丁組 |
| g3 | 通才 | minor | 判定檔讀取沒寫 `limit=None` | 折入乙組 |
| g4 | 通才 | minor | 離開碼漏列讀原檔、壓縮例外、刪原檔失敗 | 折入己組 |
| g5 | 通才 | minor | 刪原檔前沒有落盤保證 | 折入己組 |
| g6 | 通才 | minor | 資安席一步何時取出檔名沒規定,資源章說成不新增 | 折入庚組 |
| g7 | 通才 | minor | `_prov_read` 第二欄條件前後說法不同 | 折入庚組 |
| g8 | 通才 | minor | 回放 ② 時還沒解析 golden rows,解不出來與非快照路徑怎麼走沒寫 | 折入庚組 |
| g9 | 通才 | minor | 凍結前指令沒範圍、副檔名白名單與現況對不上 | 折入戊組 |
| g10 | 通才 | minor | RETIRE-IF ② 用 `git ls-files` 看不出新增,REVISIT 日期對不上 | 折入壬組 |
| g11 | 通才 | minor | 資安席一步擋下訊息會變過時說法,範圍沒列 | 折入壬組 |
| a1 | 架構對齊 | major | 判定檔讀法另寫一份,合法定義跟既有那份不同 | 折入乙組 |
| a2 | 架構對齊 | minor | 讀帳沒指到現成的 `_canary_ledger_scan`;null 與缺鍵怎麼算沒寫 | 折入丙組 |
| a3 | 架構對齊 | minor | 子指令形狀跟鄰居不同、登記漏一行說明表、跟 `loop compress` 易混 | 折入壬組 |
| a4 | 架構對齊 | minor | 提醒門檻與上限沒有具名常數,提醒印法跟鄰居不同 | 折入壬組 |
| a5 | 架構對齊 | minor | 同一指令混用兩套路徑檢查沒寫理由 | 折入壬組 |
| a6 | 架構對齊 | minor | 回放端怎麼走共用讀法沒定;判定輪不壓只蓋現行判定檔 | 前半折入庚組(抽快照純讀,`_prov_read` 與回放都叫它),後半折入辛組 |

分組與折法:

- 甲組 解壓記憶體(c1、b1、s1、s2、k4):共用解壓建 `LZMADecompressor(format=FORMAT_XZ, memlimit=_EVIDENCE_XZ_MEMLIMIT)`(64 MiB);壓縮指令固定 preset 6;超過記憶體上限的 LZMAError 落進既有「解壓器丟錯→讀不到」;資安①補字典炸彈;S3 門檻 = 記憶體上限 + 輸出上限 + 兩塊 + 1 MiB(條款與預期值表同一個式子),測試輸入改用 1 GiB 全零(沒有上限時尖峰至少是門檻兩倍),加宣告 256 MiB 字典的小檔一列;大測試檔用 LZMACompressor 分塊造。
- 乙組 判定檔讀法(a1、k1、g3):從 `_codeloop_pass_read_verdict` 抽純讀取輔助(`limit=None`),「判定檔合法」只有一個定義(多驗 rows 是字串清單,`code-loop pass` 也跟著更嚴,寫進相容④);新增 S18。
- 丙組 讀帳(a2、b9):讀帳用 `_canary_ledger_scan` 的 by_loop 與 bad_by_loop;編排者讀程式後定:round 為 null 由 bad_by_loop 判壞列、缺 round 鍵在 `_disposal_round_groups` 會每筆自成一輪,兩種都拒絕;「引用它的帳列」一律指 by_loop 裡的列;只用 spec_path 引用的列訊息講「這列沒記快照指紋」。
- 丁組 收尾流程(g1、k9、g2、k10):重凍前新一輪卷證與要壓的原檔先本機暫時提交;重凍與第 6 步凍結都帶 `--note`;新增 S19 走完整條路;〈要人裁〉補多開一輪的代價、跑滿上限先過人裁、不准空轉輪。
- 戊組 凍結前人工檢查(k2、g9、s4、k3):拿掉紀錄類白名單,改成「副檔名在 `_NODEHOME_CODE_EXTS` 或模式不是 100644 就停」;兩條指令都帶 `<merge-base>..HEAD` 與 `-- ':(top)governance/review-reports/'`。注意:現有 5 支 100755 的 `.sh.txt` 若是新增在範圍內也會被叫停,這是刻意的保守方向。
- 己組 耐久與離開碼(b7、s6、g5、c3、g4、k5):寫完對 `<p>.xz` 與資料夾 fsync(寫在壓縮指令自己這一步,`_write_bytes_atomic` 不改);rc1 補讀原檔、壓縮例外(含 MemoryError)、fsync、刪原檔失敗;總碼改成有 rc1 就回 1、否則有 rc2 回 2。
- 庚組 讀側細節(c2、g7、b4、b5、b2、s5、g6、c6、a6 前半、g8):抽快照純讀(只吃路徑與指紋),`_prov_read` 快照鍵與回放 ② 都叫它;第二欄只在「原檔不在、`.xz` 在但讀不到」放 `.xz`;lexists、開檔、讀取同一個 try,OSError 與 ValueError 都算讀不到;壓縮檔位置由 prov_path 回傳值衍生、寫明 resolve 呼叫端的斷鏈行為;資安席一步當場解碼(errors="replace"、換行與 read_text 同義)、不跨列保留,〈資源〉照實改;golden rows 解不出照現行判紅、非快照路徑走舊讀法。
- 辛組 歸檔判定檔(b3、a6 後半):寫明歸檔判定檔不保證可回放、每週回放只掃現行 `verdict.json`;不加機制。
- 壬組 文件與措辭(c5、b8、s3、k8、b6、s7、g10、g11、k6、k7、a3、a4、a5):秘密掃描那句照實改,壓縮後不透明的代價留在〈要人裁〉;回退腳本開跑前刪自己的 `.restore-tmp`、帶兩道上限,`.gitignore` 補 `*.restore-tmp`;RETIRE-IF ② 改 `git log --diff-filter=A`、REVISIT 改 2027-06-11;資安席一步擋下訊息列進範圍 6;seat-check 補進現況入口清單;相容段照實際判法補反向情形;子指令不收編號的理由、一行說明表、跟 `loop compress` 不同;三個具名常數、提醒照鄰居 stderr 多行;兩種路徑檢查各自的理由。

跟裁定的偏離:無。讀程式確認後補一個裁定沒寫明的細節——乙組的單一定義多驗 rows,會讓 `code-loop pass` 對手改或殘缺的判定檔更嚴(凍結端寫的檔都帶 rows),已寫進計劃〈實務隱患〉相容④與守衛面。

## 先查世界

- PRIOR-ART:甲組——查了 Python lzma 官方文件、xz 手冊、解壓炸彈防法。Python 文件:`LZMADecompressor` 的 memlimit 限制解碼器記憶體、超過丟 LZMAError,max_length 限制每次輸出。xz 手冊:解碼記憶體由壓縮時的字典大小決定、略大於字典;preset 6 字典 8 MiB、解碼約 9 MiB,preset 9 字典 64 MiB、解碼約 65 MiB;記憶體上限預設關閉、要自己開。liblzma 的安全說明與 libxml2 的修補(CVE-2017-18258,給 LZMA 解碼器加 100 MB 記憶體上限)都把「記憶體上限」與「輸出上限」當兩道分開的防線。採用:兩道都設(記憶體上限 64 MiB、輸出上限 512 MiB),壓縮指令固定 preset 6。來源:https://docs.python.org/3/library/lzma.html ;https://manpages.debian.org/unstable/xz-utils/xz.1.en.html ;https://goma.googlesource.com/xz/+/refs/tags/v4.999.7beta/doc/liblzma-security.txt ;https://git.centos.org/rpms/libxml2/blob/c7/f/SOURCES/libxml2-2.9.1-CVE-2017-18258.patch
- 方向:要換 — 上一輪只靠輸出上限擋炸彈,形狀不夠;官方文件與手冊都說解碼記憶體跟著檔頭字典走、輸出上限管不到,業界(libxml2)的做法是另加解碼記憶體上限,所以換成「記憶體上限 + 輸出上限」兩道,S3 也改量兩道合起來的門檻。來源:https://manpages.debian.org/unstable/xz-utils/xz.1.en.html ;https://docs.python.org/3/library/lzma.html ;https://git.centos.org/rpms/libxml2/blob/c7/f/SOURCES/libxml2-2.9.1-CVE-2017-18258.patch
- PRIOR-ART:己組——查了寫檔後刪原檔的耐久做法。LWN:要讓新檔撐過斷電,檔本身與所在資料夾都要 fsync(檔 fsync → 換名 → 資料夾 fsync);Python 文件:`os.fsync` 強制把檔案代號的內容寫到磁碟,緩衝檔案物件要先 flush。SQLite 的 rollback journal 也是對 journal 所在資料夾 fdatasync,讓檔名撐過斷電。採用:`_write_bytes_atomic` 換上位後,壓縮指令自己對 `<p>.xz` 與資料夾 fsync,再讀回驗、再刪原檔;刪原檔後不 fsync(沒落盤只會讓兩份都在、可重跑)。來源:https://lwn.net/Articles/667807/ ;https://docs.python.org/3/library/os.html#os.fsync ;https://sqlite.org/lpc2019/doc/trunk/briefing.md
- PRIOR-ART:戊組——查了 git 檔案模式的官方說明。Pro Git〈Git Objects〉:100644 是一般檔、100755 是可執行檔、120000 是符號連結,這三種是檔案唯一合法的模式,資料夾與子模組用別的模式;gitsubmodules 文件:子模組在上層樹裡是一個 gitlink 項目,內容是子模組的提交編號(`git diff --summary` 印成 160000)。採用:凍結前檢查用「模式不是 100644 就停」一條規則同時涵蓋可執行、符號連結、子模組。來源:https://git-scm.com/book/en/v2/Git-Internals-Git-Objects ;https://git-scm.com/docs/gitsubmodules
- 乙、丙、丁、庚、辛、壬組是本專案自己的函式重用、流程與文件,讀程式核對,不另查世界。
