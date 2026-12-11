---
type: project
status: doing
created: 2026-12-11
updated: 2026-12-11
tags:
  - type/project
  - status/doing
  - scope/loop-engineering
lands_in:
  - Systems/loop-convergence-recording
  - Systems/pitfalls-code-loop
related:
  - "[[Issues/審查快照層層包進前幾輪卷證會超過推送單檔上限]]"
  - "[[Projects/改制回測_計劃]]"
---
# 卷證壓縮存放與凍結排除卷證_計劃

白話:代碼審每一輪都把「整條分支的差異」凍成一份快照檔存進卷證資料夾,記帳時把路徑和指紋寫進審查帳;之後處置閘、凍結判定都要求那份檔原樣留在版本庫裡。問題是快照是整條分支的差異,而上一輪的卷證(含上一輪的快照)也已經暫時提交在分支上,所以下一輪的快照把前幾輪的快照整份包進去,一輪大一倍——另一條分支第 5 輪的快照已經 123,776,112 位元組,超過代管平台單檔 100MiB 的上限,推不上去;帳只增不改,不能事後換一份小的。這份計劃做三件事:①從源頭止血——技能文件的凍結指令與修補差異指令不再把卷證資料夾包進去;②給已經長大的存量一條路——加一支小指令,只收「帳上記成快照、而且不是那個迴圈最新一輪」的檔,壓成 .xz、解回來指紋一致才刪原檔;讀的那一端只在「讀帳列的快照」與凍結、回放這幾處認得「原檔不在、旁邊有同名 .xz」,解壓後照舊用帳上的指紋驗(帳的格式一個字都不改);③記帳時檔太大就提醒。

## 名詞

- 卷證:`governance/review-reports/<迴圈編號>/` 底下的審查材料,包括每輪凍結快照(rN-snapshot.patch)、席報告、收貨紀錄。
- 審查帳:記每一輪審查的本機帳檔;每筆帳列帶 report_path / snapshot_path / intake_path(代碼審另帶 spec_path,值就是那一輪的快照)與各自的 sha256。
- 處置閘:`lumos loop status --disposal`,判一個迴圈能不能收;其中「留痕重驗」「資安席」兩步會驗卷證指紋,引句核對、嚴重度對帳、逐條放行等步驟也會讀卷證。
- 凍結判定:`lumos loop replay --freeze`,把判定所需的帳與卷證指紋凍成 `governance/replay/<編號>/verdict.json`,並要求卷證已提交、記下版本庫裡那份檔的 blob 編號;回放(`--golden`)時再驗一次。
- 判定輪:處置閘拿來下判定的那一輪(帳上最後一輪);「判定輪全席」是那一輪所有帳列。
- 最新一輪:執行壓縮指令那一刻,某個迴圈帳上最後出現的那一輪(讀帳用 `_canary_ledger_scan` 的 by_loop,篩法跟凍結端 `_loop_review_row` 相同、篩掉規格閘留痕與結局帳,分輪照處置閘同一支 `_disposal_round_groups`;算法見〈做法〉「壓縮指令」)。
- 舊輪快照:帳上記成 snapshot_path、引用它的帳列全都不在最新一輪、而且不是那個迴圈現行判定檔(`governance/replay/<編號>/verdict.json`)判定輪引用的那份檔。
- 資安席:高風險代碼審必派、站攻擊者角度看改動的席,席名含「資安」;處置閘會驗它的報告與凍結 patch([[Projects/代碼審資安席_計劃]])。
- 巢狀快照:這一輪的快照包含前幾輪快照的整份內容。
- 原檔:帳上記的那個路徑 `<p>`;壓縮檔:同一資料夾下的 `<p>.xz`。
- 共用解壓:新增的一支函式,把一個 xz 串流解成位元組,有輸出上限與解碼記憶體上限、只收 xz 容器;快照純讀與壓縮指令的驗證都只用它。
- 快照純讀:新增的一支函式,只吃「路徑」與「帳上指紋」,原檔優先、原檔不存在才解 `<p>.xz`;`_prov_read` 的快照鍵與回放的完整性檢查都叫它。
- 判定檔讀法:從 `_codeloop_pass_read_verdict` 抽出的純讀取輔助,只管「讀並驗形狀、回判定或原因」;`code-loop pass` 與壓縮指令各包自己的訊息。

## 現況(以程式碼為準)

- 讀卷證的地方(r1、r2 各六席與編排者讀程式合起來的清單):
  - 經 `_prov_read` 的:`_prov_check`(處置閘留痕重驗判定輪全席、全輪 intake、資安席一步每筆資安席帳列)、`_report_reader`(逐條放行讀報告)、`_nogo_snapshot_rows`(輕量審的計劃副本;它傳給 `_prov_read` 的是 resolve 過的路徑)。
  - 直接讀檔的:`_disposal_security_step` 讀判定輪快照取檔名、對每筆過關的資安席帳列再讀一次它的快照取檔名(兩處都是 `read_text(encoding="utf-8", errors="replace")`);處置閘第四步引句核對讀判定輪載體的報告與快照;`_hash_chain_check` 對 `--spec` 算指紋(代碼審慣例 `--spec` 就是判定輪快照);`_severity_check_row` 讀報告;`_retro_has_dossier` 與 `_cap_retro_check` 看報告是不是檔;`_intake_dir_status` 用檔名樣式找收貨紀錄;`seat-check` 讀報告,另讀派工單 materials 列的材料(代碼審派工單通常把 `rN-snapshot.patch` 列為材料),材料讀不到時只印「讀不到的材料」、跳過出界判定、rc0 只觀測不擋;`report-normalize` 讀報告;`_codeloop_pass_spec_arg` 與 `loop next` 的「在審材料」看最後記的 `--spec` 在不在;`cmd_quote_check` 讀使用者給的路徑;`canary record` 寫側對 --report / --snapshot / --intake 算指紋。
  - 凍結與回放:`cmd_loop_replay` 凍結端把判定輪全席與 `_gated_seat_rows`(每一輪的資安席帳列)的報告與快照(只收這兩鍵,不收 intake)收進閉包,`_replay_git_blob` 要求 `HEAD:<p>` 存在且等於工作樹、不然擋下要你先提交;回放端 ② 逐檔 `_sha256_file` 重算閉包每份檔,③ 才逐行解析 golden 的 rows、用它重跑一次處置閘(解析失敗判紅「golden 檔內帳列解析失敗」;② 有壞檔時 ③ 不跑)。
  - 已有判定檔時重凍要帶 `--note`,舊判定檔歸檔成 `verdict-<時間>.json`;每週回放(`governance/autonomous_loop/replay_weekly.py`)只掃 `*/verdict.json`,不掃歸檔檔。
- 資安席一步的判法:判定輪快照的檔名減去資安席快照看過的檔名(聯集),剩下的判「資安席沒看過」;兩邊都有的檔再比每支檔的新版 blob(diff 的 index 行),不同判「之後又改過」。
- 會讀到「舊輪快照」的只有三處:資安席一步(每一輪的資安席帳列,`_prov_check` 一次、取檔名再直接讀一次)、凍結閉包與回放(同樣來自 `_gated_seat_rows`)、`seat-check` 讀派工單材料(只是降級提示)。回放用 golden 帳列重跑處置閘時,golden 的判定輪在凍結之後可能已經不是最新一輪;但現行判定檔判定輪的快照已由壓縮指令拒絕(見〈做法〉「壓縮指令」),所以對現行判定檔回放時這一處讀到的永遠是原檔;歸檔判定檔不在這個保證裡(見〈做法〉「凍結判定」)。其他地方讀的都是判定輪(最新一輪)的檔、報告或收貨紀錄。
- 讀帳:`_canary_ledger_scan` 是審查帳審查輪那一族的共用讀法,回 by_loop(編號 → 該編號的列,已濾掉規格閘留痕與結局帳)與 bad_by_loop(某列有 round 鍵、值卻不是字串,含 null);缺 round 鍵的列不算壞。`_disposal_round_groups` 對 round 缺鍵或為 null 的列一律每筆自成一組。
- 判定檔:`_codeloop_pass_read_verdict` 照 `_repo_path_unsafe` → `os.path.lexists` → `_retro_read_bytes(path, limit=None)` → UTF-8 解碼與 `json.loads` → 驗 verdict.rc、verdict.fails、round、all_row_shas 的形狀;`_retro_read_bytes` 不帶 limit 時預設上限是 `_RETRO_MAX_BYTES`(256 KB)。
- 寫的那一端:`cmd_canary` 記帳時對 --report / --snapshot / --intake 算 sha256、擋空檔,沒有大小提醒;同一支裡範圍行數超過 `_CANARY_SCOPE_SOFT_CAP_LINES` 的提醒走標準錯誤、多行。
- 技能文件(lumos-code-loop 的 SKILL.md 與 reference.md)教的凍結指令(各一處「凍結材料」)是整份 `git -c core.quotePath=false diff <merge-base>..HEAD -U10 > governance/review-reports/<編號>/rN-snapshot.patch`,沒有排除任何資料夾;reference.md 步驟 1 另有一條寫到 /tmp 的 `git diff -U10` 工作副本指令,不是卷證,不在這次範圍。lumos-design-loop 的 templates.md §3.1 第 2 步產 `rN-repair.patch` 的指令也是兩個提交之間的完整差異、不帶路徑規格,存進同一個卷證資料夾。`_disposal_security_step` 抓不到檔名時印的擋下訊息寫「代碼審的凍結材料應該是整條分支的 diff(git diff <merge-base>..HEAD)」。
- 既有原子寫入 `_write_bytes_atomic`:暫存檔名 `<檔名>.<行程編號>-<8 位亂數>.tmp-wlf`、獨佔建、寫完直接 `os.replace`,沒有 fsync,任何 Python 例外都刪暫存檔;`.gitignore` 目前沒有這個樣式(只有 `governance/replay/*/.verdict*.tmp`)。
- 指令登記:`loop` 底下的子指令要登記三處(add_parser、分派、一行說明表);`loop compress` 已經存在,指的是審查上下文的規則式壓縮,跟這次的卷證壓縮無關。
- 秘密掃描:scripts/lumos、scripts/hooks 與 CI 設定裡都沒有內建的秘密掃描排除設定;掃不掃卷證資料夾由各專案自己的掃描設定決定。
- 已查:scripts/lumos、圖譜、技能文件與過去迴圈都沒有壓縮存放、拆檔、大小上限或凍結時排除卷證的做法(乾淨代理查證,編排者轉述)。

## 範圍

1. 共用讀法:新增共用解壓(輸出上限 `_EVIDENCE_XZ_OUT_MAX` 512 MiB、解碼記憶體上限 `_EVIDENCE_XZ_MEMLIMIT` 64 MiB、只收 xz 容器、串流後不准有多餘資料、函式內才匯入 lzma)與快照純讀;`_prov_read` 只在 key 是 snapshot_path 時改叫快照純讀,原檔不存在、`<p>.xz` 在時才讀壓縮檔,照舊用帳上 sha256 驗;回傳形狀不變。report_path、intake_path 不後援。[[Systems/loop-convergence-recording]]
2. 讀舊輪快照的入口:`_disposal_security_step` 對每筆過關的資安席帳列取檔名時,改用 `_prov_read` 已經讀到的那份位元組、當場解碼取完檔名就丟,不再直接讀檔;其餘入口逐個寫明不改的理由(見〈做法〉「讀側入口」)。[[Systems/loop-convergence-recording]]
3. 凍結判定與回放:凍結時閉包裡記成快照的檔原檔不在工作樹、壓縮檔在,就改對 `<p>.xz` 要求「已提交且與 HEAD 一致」,記的 git_blob 是壓縮檔的;verdict.json 的 files 鍵照舊用帳上路徑、sha256 照舊是解壓後內容的。回放重算閉包裡快照的指紋改叫快照純讀。歸檔判定檔不保證可回放,寫明、不加機制。[[Systems/loop-convergence-recording]]
4. 壓縮指令 `lumos loop evidence-xz <檔> [<檔>…] [--repo <根>]`:只收舊輪快照(不在最新一輪、也不是現行判定檔判定輪引用的快照);逐項規則見〈做法〉「壓縮指令」。判定檔讀法從 `_codeloop_pass_read_verdict` 抽成共用輔助、`code-loop pass` 改叫它。`.gitignore` 補 `*.tmp-wlf` 與 `*.restore-tmp`。[[Systems/loop-convergence-recording]] [[Systems/pitfalls-code-loop]]
5. 記帳提醒:`canary record` 的 --report / --snapshot / --intake 檔大於 `_CANARY_EVIDENCE_SOFT_CAP_BYTES`(50 MiB)時照記帳,另印一段提醒。[[Systems/loop-convergence-recording]]
6. 技能文件與一句程式訊息:lumos-code-loop 的 SKILL.md 與 reference.md 兩處凍結指令、lumos-design-loop templates.md §3.1 第 2 步的修補差異指令,都改成排除整個 `governance/review-reports/`(寫法 `-- ':/' ':(top,exclude)governance/review-reports/'`),並寫明為什麼;凍結前的人工檢查改寫(見〈做法〉技能文件第二點);SKILL.md 另寫一段「已經長大的舊輪快照怎麼壓、壓在收尾順序哪一步」。`_disposal_security_step` 那句「代碼審的凍結材料應該是整條分支的 diff」的擋下訊息改成新的排除寫法。lumos-project-notes 的 commands/06 補新指令一行。[[Systems/pitfalls-code-loop]]

## 不做

- 不引入 Git LFS、不拆檔、不改審查帳格式(路徑照舊記原檔、指紋照舊是原內容的)。
- 不壓報告、收貨紀錄、最新一輪的快照、沒被帳記成快照的檔(理由見〈做法〉「範圍取捨」)。
- 不給 `_hash_chain_check` 的 `--spec`、`canary record` 寫側、引句核對、`cmd_quote_check`、`seat-check`、`report-normalize`、`_cap_retro_check`、`_retro_has_dossier`、`_intake_dir_status`、`_codeloop_pass_spec_arg`、`loop next` 加後援(各自理由見〈做法〉「讀側入口」)。
- 不讓壓縮指令也掃歸檔判定檔 `verdict-<時間>.json` 的判定輪(理由見〈做法〉「凍結判定」)。
- 不回頭處理主線上已經推上去的舊大檔(61MB、72MB、101MB 那幾份);後續另開,見〈要人裁〉。
- 不在記帳時擋大檔(理由見〈做法〉「記帳提醒」那條)。
- 不做推送前「單檔超過 100 MiB 就擋」的閘;列在〈要人裁〉。
- 不讓 `canary record` 直接收 .xz 路徑(記帳一律記原檔)。
- 不另寫第二套原子寫入、不改 `_write_bytes_atomic`(落盤由壓縮指令自己那一步做)、不另寫解壓還原指令(回退用幾行標準庫程式,見〈回退〉)。
- 不替消費專案的忽略行補 `*.tmp-wlf`(理由見〈做法〉「中斷殘檔」)。
- 不改 `spec-freeze`(設計審的凍結是單篇計劃,不會巢狀)。

## 做法

PRIOR-ART:①「存壓縮檔、驗的是解壓後內容的指紋」是既有形狀:Debian 套件庫索引壓縮時也必須列出未壓縮內容的指紋,即使伺服器上沒有未壓縮的那份(https://wiki.debian.org/DebianRepository/Format);git 自己的物件庫也是內容先算雜湊、再用 zlib 壓縮存放,壓縮只是存放形式(https://git-scm.com/book/en/v2/Git-Internals-Git-Objects)。這次照同一個形狀,帳上的指紋本來就是原內容的,讀側解壓後驗。②壓縮格式用 Python 標準庫 lzma(xz):官方文件寫明 `LZMADecompressor.decompress` 的 max_length 可以限制每次吐出的位元組數、memlimit 可以限制解碼器用的記憶體(超過丟 LZMAError)、`format=FORMAT_XZ` 只收 xz 容器、串流結束後多出來的資料在 `unused_data`;xz 格式預設自帶 CRC64 檢查碼(https://docs.python.org/3/library/lzma.html)。xz 手冊:解碼記憶體由壓縮時的字典大小決定、略大於字典,preset 6 字典 8 MiB、解碼約 9 MiB,preset 9 字典 64 MiB、解碼約 65 MiB;解壓記憶體上限預設關閉,要自己開(https://manpages.debian.org/unstable/xz-utils/xz.1.en.html)。所以解壓炸彈要兩道防:輸出上限擋「小檔解成大量輸出」,記憶體上限擋「檔頭宣告大字典」。工具鏈零依賴,不採 zstd、brotli 這兩種要另裝套件的格式。③單檔上限的依據是代管平台官方文件:超過 50 MiB 警告、超過 100 MiB 擋(https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github);同一頁建議的 Git LFS 會讓卷證不在版本庫物件裡,凍結判定的「HEAD 裡那份 blob」整套前提就不成立,所以不選。④凍結時排除卷證資料夾:本 repo 已經把 `governance/review-reports/` 列在「紀錄不是碼」的簿記資料夾(scripts/lumos 的 _BOOKKEEPING_DIRS,代碼審留痕豁免與 `pitfalls --diff` 都用它),排除它跟既有分類一致;凍結前的人工檢查用 git 的檔案模式判「是不是一般檔」——git 的檔案只有 100644(一般檔)、100755(可執行)、120000(符號連結)三種模式,子模組是另一種 gitlink 項目(https://git-scm.com/book/en/v2/Git-Internals-Git-Objects ;https://git-scm.com/docs/gitsubmodules)。⑤刪原檔前先落盤:寫完檔要對檔與所在資料夾 fsync,名字與內容才保證撐過斷電(https://lwn.net/Articles/667807/ ;https://docs.python.org/3/library/os.html#os.fsync)。⑥「讀者列不完就縮小會被壓的東西」沒有外部做法可查,是範圍裁量;依據是 r1 四席各自列出不同的漏網入口。借用既有形狀,不自建格式。
RETIRE-IF:①審查材料改成不存進版本庫(例如改存外部物件庫並由帳記外部指紋)時,整套讀側後援與壓縮指令拿掉;②連續 6 個月沒有任何一份卷證被壓(`git log --since=6.months --diff-filter=A --name-only --format= -- 'governance/review-reports/**/*.xz'` 沒有輸出)、而且主線上沒有超過 50 MiB 的卷證,就拿掉記帳提醒;③凍結指令排除卷證之後,若有任何處置閘或資安席判定因為快照少了卷證而誤擋或漏擋(逃逸帳出現一筆),就回頭重議排除範圍。
REVISIT:2027-06-11 用 RETIRE-IF ② 那條 `git log` 指令查這 6 個月有沒有卷證被壓;有就挑一個壓過的迴圈,壓縮前後各跑一次處置閘與凍結判定、確認判定逐字相同,量一次解壓與整支處置閘的秒數寫回本篇〈實務隱患〉資源一條;沒有就照 RETIRE-IF ② 評估要不要拿掉記帳提醒
REVISIT:2027-03-11 查有沒有消費專案把 `*.tmp-wlf` 或 `*.restore-tmp` 提交進版本庫(在各消費專案跑 `git log --diff-filter=A --name-only --format= -- '*.tmp-wlf' '*.restore-tmp'`);有就把這兩個樣式加進 lumos 替消費專案管的忽略行

- 範圍取捨(為什麼要讀側後援、為什麼縮成舊輪快照就夠):
  - 不加讀側後援為什麼不夠:資安席一步與凍結閉包(`_gated_seat_rows`)要求「每一輪」資安席帳列的報告與快照都原樣在 HEAD 裡、指紋對帳上。另一條分支第 5 輪那份 123,776,112 位元組的快照就是資安席帳列記過的,帳只增不改,不能刪、不能換小檔,推又推不上去——除了「換一種存放形式、讀的時候還原」,沒有別的路。r1 通才席提的「開新一輪、用排除卷證的小快照當判定輪」不夠:新一輪只換掉判定輪,第 5 輪那筆資安席帳列照樣在閉包裡、照樣要求原檔。正確的用法是兩件一起做:開新一輪讓第 5 輪變成舊輪,再把第 5 輪的快照壓掉;已經有 verdict.json、而且它的判定輪就是第 5 輪時,中間多兩步——先把新一輪卷證與第 5 輪原檔做本機暫時提交,再用 `lumos loop replay <編號> --freeze --spec <新一輪快照> --repo <根> --note "<為什麼重凍>"` 重凍到新的一輪,壓縮指令才會收第 5 輪的快照(完整順序見技能文件第四點)。
  - 縮成舊輪快照為什麼就夠:讀舊輪快照的只有資安席一步、凍結閉包與回放、`seat-check` 的材料提示(見〈現況〉),後援放在前兩處就蓋得住,`seat-check` 只是降級提示;其他讀卷證的地方讀的都是報告、收貨紀錄或最新一輪的檔,壓縮指令不收這些,它們就永遠讀到原檔。最新一輪不壓,是因為它就是 `--spec`、同輪其他席記帳、引句核對、印給人照貼的 `--spec` 還在讀的那份;而凍結指令排除卷證資料夾之後,新的快照不會再巢狀,最新一輪本來就不需要壓。報告不壓,是因為報告不巢狀、不會大到需要壓。
- 共用讀法(範圍 1):
  - 共用解壓吃一個二進位串流(磁碟檔或包記憶體位元組的 `io.BytesIO`),建 `LZMADecompressor(format=FORMAT_XZ, memlimit=_EVIDENCE_XZ_MEMLIMIT)`,每次最多吐 1 MiB、輸入每次讀 64 KiB;累積到單一個 bytearray,總長一超過 `_EVIDENCE_XZ_OUT_MAX` 就停、丟掉已累積的、回讀不到;剛好等於上限照常讀完。結束時要求解壓器走到串流結尾、`unused_data` 是空的、輸入也沒有剩;任何多餘資料(含 xz 規格允許的四位元組補零、第二個串流)、檔尾截斷、不是 xz 容器(例如舊式 .lzma 改名)、解壓器丟的錯誤(含檔頭宣告的字典超過記憶體上限時的 LZMAError「Memory usage limit exceeded」),一律回讀不到、不丟例外。不收 xz 規格的補零與多串流,是因為壓縮指令自己產的檔一定是單一串流、沒有補零,更寬只多出不必要的情形。回傳 bytearray 本身(雜湊與解碼都收它),不轉 bytes,省一份拷貝。
  - 兩道上限各擋一種炸彈:解碼器照檔頭宣告的字典大小配置記憶體,跟輸出多少無關——64 位元組、宣告 256 MiB 字典的檔,沒有記憶體上限時配置尖峰就是 256 MiB(編排者重現),輸出上限管不到;記憶體上限在配置前就拒絕。壓縮指令固定用 preset 6(字典 8 MiB、解碼約 9 MiB),遠低於 64 MiB;preset 9(解碼約 65 MiB)會被拒——所以壓縮檔一律由壓縮指令產,別人用更高等級手壓的檔讀側讀不到,要先解回原檔再用壓縮指令重壓。
  - lzma 在共用解壓函式裡才匯入;匯入失敗(少數自編的 Python 沒帶 liblzma)回讀不到,並在標準錯誤印一行「這個 Python 沒有 lzma 模組,讀不了壓縮卷證」。檔頭不匯入,所以缺 lzma 的環境裡其他指令照常跑。
  - 快照純讀 `_snapshot_read(路徑, 帳上指紋)` 回 (狀態, 是否讀了壓縮檔, 位元組或 None),狀態是 ok、mismatch、unreadable 三種。判斷順序固定,`os.path.lexists`、開檔、讀取、解壓整段放在同一個 try 裡,OSError 與 ValueError(例如路徑含 NUL)都算讀不到、不丟例外:先看原檔「存不存在」(`os.path.lexists`,不存在才算;權限不足、是資料夾、斷掉的符號連結這類「在但讀不了」照舊回讀不到,不退到壓縮檔);原檔在就只讀原檔、壓縮檔一律不看;原檔不在時看 `路徑.xz` 存不存在,不在就回讀不到、「沒讀壓縮檔」;在就用 with 開檔交給共用解壓,解不開回讀不到、「讀了壓縮檔」;讀得到就算 sha256 跟帳上指紋比。這樣現有所有沒壓過的卷證行為一個位元組都不變,同時存在時也不必判「兩份不一致怎麼算」。
  - `_prov_read` 的判斷順序:key 不是 snapshot_path 就跟現在一模一樣;是 snapshot_path 時,把 `prov_path(帳上路徑)` 的回傳值與帳上 snapshot_sha256 交給快照純讀——壓縮檔的位置一律由這個回傳值加 `.xz` 衍生,不另從帳上字串組。回傳形狀不變(既有測試整組比對 `("ok", 路徑, 位元組)`):ok 與 mismatch 時第二欄照舊是帳上路徑;讀不到時,只有「原檔不在而且 `<p>.xz` 存在但讀不到或解不開」第二欄放帳上路徑加 `.xz`,原檔與 `<p>.xz` 都不在時維持帳上路徑——沒壓過的卷證遺失時訊息一個字不變,壓縮檔壞掉時各入口印「讀不到(路徑)」自然講得出是壓縮檔;不加欄、不改簽名。
  - 會 resolve 的呼叫端:`_nogo_snapshot_rows` 傳的是 resolve 過的路徑,帳上路徑是斷掉的符號連結時,快照純讀看的是連結目標與「目標加 `.xz`」;輕量審的帳列壓縮指令不收,目標旁不會有壓縮檔,結果照舊讀不到。S4 的斷鏈情形以處置閘那條不 resolve 的 prov_path 驗。
- 讀側入口(範圍 2)逐個:
  - 改:`_disposal_security_step` 對每筆資安席帳列,原本 `_prov_check` 讀一次驗指紋、過關後再直接讀一次取檔名;改成快照那一鍵用 `_prov_read`、拿到位元組就當場解碼取出「檔名 → 新版 blob」的對照,位元組與解出的文字不跨列保留(不放進 `good` 清單),同一時間只有一份快照在記憶體。解碼跟現行 `read_text(encoding="utf-8", errors="replace")` 同義:`errors="replace"`(非 UTF-8 位元組不丟例外)、換行照 `read_text` 預設的通用換行轉換(兩種讀法對同一份快照必須取到同一組檔名與 blob)。這是唯一一處會讀到舊輪快照、又沒經過 `_prov_read` 的地方;改了之後每筆少讀一次。
  - 不改,但自動有後援:`_prov_check` 的快照鍵(資安席一步的驗指紋、留痕重驗)與 `_nogo_snapshot_rows` 都經 `_prov_read`。輕量審的帳列不帶輪次,壓縮指令不收(見「壓縮指令」),所以 `_nogo_snapshot_rows` 實際上不會遇到壓縮檔。
  - 不改,因為讀的是判定輪(最新一輪)的快照、壓縮指令不收:資安席一步讀判定輪快照取檔名、處置閘第四步引句核對、`_hash_chain_check` 對 `--spec` 算指紋、`_codeloop_pass_spec_arg` 印給人照貼的 `--spec`、`canary record` 同輪其他席記帳。回放用 golden 帳列重跑時,golden 的判定輪可能已經不是最新一輪——壓縮指令另外拒絕「現行 verdict.json 的判定輪」用到的快照(見「壓縮指令」),所以對現行判定檔回放時這幾處也讀不到壓縮檔。
  - 不改,因為讀的是報告或收貨紀錄、壓縮指令不收:`_severity_check_row`、`_report_reader`、`_retro_has_dossier`、`_cap_retro_check`、`_intake_dir_status`、`report-normalize`、`_prov_check` 的報告與 intake 鍵。
  - 不改,讀到已壓快照只是降級提示:`seat-check` 讀報告之外也讀派工單的材料;對已壓的舊輪快照跑時,那份材料列在「讀不到的材料」、這次不判出界,rc0、只觀測不擋,不影響任何閘。
  - `--spec` 指到舊輪快照(有人對舊輪問閘,或把舊輪快照當 `--spec` 給凍結):不後援,照舊印「--spec 指的文件讀不到」、rc2。這本來就是給錯檔——沒壓之前同一條指令也會因為指紋不是最新一輪的而判「spec 於審計後被改動」擋下;擋的方向不變,只是訊息不同。以不擴大入口為優先。
  - `loop next` 的「在審材料」:取帳上最後一筆有 spec_path 的帳列;最新一輪的帳列都帶 `--spec` 時它就是最新一輪的快照、不會被壓。只有最新一輪的帳列全沒帶 `--spec`、而前一輪帶了的少見情形,會對已壓的舊輪快照印「這個檔案現在不在了」;這只是顯示、不擋任何東西,不改。
  - 手動 `lumos quote-check` 指到已壓的舊輪快照:照舊讀不到;要比對舊輪就先照〈回退〉的指令解回一份。補記舊輪帳列(例如資安席名寫錯、處置閘訊息要你用正確席名「補記一筆」)時,`canary record` 寫側同樣讀不到已壓的快照,要先解回、記完再壓。
- 凍結判定(範圍 3):`_replay_git_blob` 多一層——呼叫端告訴它這個路徑是不是帳上的快照;是快照、工作樹的原檔不存在、壓縮檔存在,就拿 `<p>.xz` 去問 `HEAD:` 與 `hash-object`;錯誤訊息講出問的是壓縮檔。原檔已經在 HEAD 但工作樹刪掉、也沒有壓縮檔,照舊「讀不到」。
  - 回放的完整性檢查(② 那一步):先把 golden 的 rows 逐行 `json.loads`,能解析成物件的列取出 snapshot_path 集合;files 裡在這個集合的路徑叫快照純讀(帶 files 記的 sha256;狀態 unreadable 報「佚失」、mismatch 報「內容被動」),其餘路徑(報告,以及不在任何列 snapshot_path 的路徑)一律照舊 `_sha256_file`。rows 在這一步解不出來的列直接略過、不另判紅:現行 ③ 對解析失敗本來就判紅;若因少了那幾列而把已壓的快照判成佚失,② 先紅、③ 不跑——兩種情形都紅,不會變綠。
  - 凍結之後才壓縮的迴圈:解壓內容指紋對得上就不紅;這種情形被壓的只可能是凍結當時不是判定輪的那些輪(壓縮指令拒絕現行判定檔判定輪的快照);golden 裡記的 git_blob 是當時原檔的,只供回復參考、不參與判定(現在的回放本來就只用它印訊息)。
  - 歸檔判定檔不保證可回放:重凍會把舊判定檔歸檔成 `verdict-<時間>.json`,它的判定輪可能正是之後被壓的那一輪;手動對歸檔檔 `--golden` 時,資安席一步直接讀判定輪快照會讀不到、報邏輯漂移。每週回放只掃現行 `verdict.json`,不受影響;歸檔檔只是歷史紀錄,不加機制。
- 壓縮指令(範圍 4),逐項:
  - 指令形狀:子指令不收迴圈編號(跟同組 replay、rewrite、escape 第一個位置參數是編號不同),因為一份快照可能被多個迴圈的帳列引用,要從帳反查全部引用它的迴圈才判得準,讓人給編號反而會漏判別的迴圈。名稱用 `evidence-xz`,不用 `compress`:`loop compress` 已經是審查上下文的規則式壓縮,語意不同。登記三處:add_parser、分派、一行說明表。
  - 位置與連結:路徑照字面接上執行目錄,用 `spec-freeze --out` 同一支 `_spec_freeze_out_path` 判位置——找出解析後等於 repo 根的那一段,它底下要以 `governance/review-reports/` 開頭、不准有 `.git` 段,repo 根以下每一段用 `_repo_walk_lstat` 逐段 lstat、不准是符號連結;repo 根以上的段(例如 macOS 暫存目錄本身是連結)不查。輸入路徑本身以 `.xz` 結尾的一律拒絕。
  - 兩種路徑檢查的理由:卷證檔是使用者給的路徑,要照字面接、對 repo 根以上的連結寬容、還要切出片段去比帳,所以走 `_spec_freeze_out_path` 那一支(它只查到上一層,檔本身交給 `_write_refusal_reason` 判一般檔與硬連結);判定檔的路徑是工具自己用根加固定相對路徑組的,走 `code-loop pass` 同一支 `_repo_path_unsafe`(連檔本身一起逐層查),兩個指令對同一份判定檔才答得一樣。
  - 相對 repo 根的路徑片段怎麼取:不對 resolve 過的根做 `relative_to`(macOS 上 `/var` 與 `/private/var` 字面不同,照字面接的路徑對解析過的根會算不出來)。照 `_spec_freeze_out_path` 內部同一段邏輯取片段:照字面接成絕對路徑、`os.path.normpath` 後按分隔字元切開,找出第一個「`os.path.realpath` 等於 `os.path.realpath(根)`」的前綴,它之後的那幾段就是片段。最小改法:把 `_spec_freeze_out_path` 開頭這段抽成一支小輔助(吃根、執行目錄、路徑,回切開的各段與根那段的位置),`_spec_freeze_out_path` 改呼叫它、自己的參數與回傳一個字都不動,既有呼叫端不用改;壓縮指令也呼叫這支輔助取片段,再自己判卷證資料夾開頭、`.git` 段與逐段 lstat(判法跟 `_spec_freeze_out_path` 同一組常數與 `_repo_walk_lstat`)。
  - 讀帳:呼叫 `_canary_ledger_scan(env)`,用它的 by_loop(每個編號的審查列,已篩掉規格閘留痕與結局帳,跟凍結端每列過 `_loop_review_row` 是同一個篩法)與 bad_by_loop;帳檔就是凍結判定讀的那一份。帳讀不到(OSError)或整本不是 UTF-8 一律拒絕、rc2。以下「引用它的帳列」一律指 by_loop 裡、四個路徑欄(report_path、snapshot_path、intake_path、spec_path)任一等於這條路徑的列;規格閘留痕與結局帳不算引用、不參與判斷。
  - 帳上比對:片段用 `/` 接成相對路徑,跟帳上字串直接比(帳上路徑由 `_ledger_rel_path` 寫成 repo 根底下的相對路徑;帳上存成絕對路徑的,代表卷證在 repo 外,本來就不在收的範圍,一律判「沒被帳記成快照」)。根用 `--repo` 給的,沒給就 `_vault_repo_root`。
  - 只收舊輪快照:這條路徑要被至少一筆帳列記成 snapshot_path;任何一筆帳列把它記成 report_path 或 intake_path 就拒絕;每個引用它的迴圈:在 bad_by_loop 裡(某列有 round 鍵、值卻不是字串,含 null)就拒絕,任何一列缺 round 鍵也拒絕(`_disposal_round_groups` 會讓這種列每筆自成一輪,判不準哪一輪最新;兩種都講「帳的輪次有問題」);最新一輪裡任何一筆帳列引用它就拒絕;那個迴圈現行判定檔的判定輪引用這條路徑,也拒絕(回放會直接讀判定輪的快照;要壓先重凍)。拒絕訊息講明是哪一條、為什麼。
  - 怎麼算最新一輪:每個引用它的迴圈,把 by_loop 那一組丟給 `_disposal_round_groups`;它照帳上第一次出現的順序分輪,最後一組就是最新一輪。不先篩的話,帳尾一筆不帶輪次的規格閘留痕會自成一組、變成「最新一輪」,真正的最新一輪就被誤當成舊輪壓掉——by_loop 已經篩掉了。`_disposal_round_groups` 回錯誤(輪次用了工具保留的 `__` 字首、同一輪被別的輪隔開後又出現)時,整條路徑拒絕、rc2。
  - 怎麼認判定輪:迴圈編號含 `_LOOP_ID_PATH_CHARS` 的任何一個(`/`、`\`、`..`)就拒絕、rc2(判定檔目錄以編號命名,凍結端同一條規則)。判定檔用判定檔讀法讀:從 `_codeloop_pass_read_verdict` 抽一支純讀取輔助,吃 repo 根與編號,步驟照現行——`_repo_path_unsafe(根, governance/replay/<編號>/verdict.json)`(它丟 OSError 或 ValueError 也當不安全)、`os.path.lexists`、`_retro_read_bytes(path, limit=None)`(不設 256 KB 上限:判定檔含全部帳列原文,大迴圈會超過)、UTF-8 解碼與 `json.loads`、驗形狀;回 (判定檔物件, None) 或 (None, (種類, 原因)),種類是「不安全」「不存在」「形狀不對」三種,不印任何字。「判定檔合法」只有這一個定義:verdict.rc 是整數、verdict.fails 是清單、round 是非空字串、all_row_shas 是字串清單、rows 是字串清單。`code-loop pass` 改呼叫它、自己包原本的擋下訊息;壓縮指令也呼叫它、包自己的訊息。判定輪是頂層 `round`;判定輪的帳列是頂層 `rows`(凍結當下這個迴圈審查列的原文字串清單)逐一 `json.loads` 後 `round` 等於判定輪的那幾列,四個路徑欄任一等於這條路徑就算引用。結果:判定檔不存在——照常,只靠「不在最新一輪」那條;不安全、形狀不對、rows 任一列解析不出物件——一律拒絕、rc2、不壓(判不出判定輪就不冒險);讀得懂——照上面規則判。
  - 指紋與上限:原檔大小超過 `_EVIDENCE_XZ_OUT_MAX` 就拒絕(壓了也讀不回);每筆把它記成 snapshot_path 的帳列,snapshot_sha256 都要等於原檔現在的 sha256,不然拒絕、講「指紋不符」(壓一份已被改過的檔沒有意義,也會讓讀側永遠判不符);只用 spec_path 引用它、沒有把它記成 snapshot_path 的帳列沒有可比的快照指紋(spec_path 的指紋欄 result_sha256 記的是審查時的 spec),拒絕、訊息講「這列沒記快照指紋」。這兩項只在原檔存在時做(見下一條的順序)。
  - 檢查順序:前面幾條(`.xz` 結尾、位置與片段、讀帳與帳上比對、只收舊輪快照、判定輪、lzma 匯入)跟原檔在不在無關,先做完;接著用 `os.path.lexists` 分別判原檔 `<p>` 與 `<p>.xz` 在不在(斷掉的符號連結算「在」,交給下一步擋),再走三條路之一。不存在的檔不算指紋、不量大小、不過 `_write_refusal_reason`。`_write_refusal_reason` 丟 WriteBlocked(lstat 本身出錯)時拒絕、rc2。
    - 原檔在:原檔過 `_write_refusal_reason`(不是符號連結、是一般檔、沒有多重硬連結),不過就拒絕;`<p>.xz` 也在的話它也過一次。量原檔大小、超過上限拒絕;讀原檔算 sha256、跟帳上不等拒絕。`<p>.xz` 不在:走「寫入順序」。`<p>.xz` 已在:用共用解壓讀它,讀得到而且指紋等於帳上,就跳過寫入、對 `<p>.xz` 與資料夾做一次 fsync 後只刪原檔(上一次在刪原檔前中斷);讀不到或不等,拒絕、兩份都不動。
    - 原檔不在、只剩 `<p>.xz`:`<p>.xz` 過 `_write_refusal_reason`,不過就拒絕;用共用解壓讀,讀得到而且指紋等於帳上,rc0、印「已壓過」、不動任何檔;讀不到或不等,拒絕、不動任何檔。
    - 兩個都不在:拒絕。
  - 寫入順序:在記憶體用 lzma 壓好(xz 容器、preset 6、CRC64)→ 用共用解壓把記憶體裡的壓縮位元組解回、指紋要等於帳上,不符就停、什麼都沒寫、rc1 → 呼叫既有的 `_write_bytes_atomic` 寫 `<p>.xz`,丟 OSError 就停(暫存檔由它自己刪)、原檔不動、rc1 → 開 `<p>.xz` 做 `os.fsync`、再開所在資料夾做 `os.fsync`(新檔的內容與名字都落盤;`_write_bytes_atomic` 本身不改),失敗就刪掉剛寫的 `<p>.xz`、原檔不動、rc1 → 從磁碟用共用解壓再讀一次 `<p>.xz`、指紋要等於帳上,不符就刪掉剛寫的 `<p>.xz`、原檔不動、rc1 → 落盤與讀回都過才刪原檔;刪原檔丟 OSError 時 rc1,這時原檔與正確的 `<p>.xz` 兩份都在,重跑會走「`<p>.xz` 已在、只刪原檔」那條。刪原檔之後不再 fsync 資料夾:刪除沒落盤時斷電,原檔回來、兩份都在,同樣可重跑。不另寫第二套原子寫入。
  - 離開碼(每一種情形只有一個值):全部成功或已壓過 rc0;規則判定不收的一律 rc2——上面各條的拒絕、判定檔判不出、帳讀不到或不是 UTF-8、`_write_refusal_reason` 丟 WriteBlocked、lzma 匯入失敗(印同一句缺 lzma 的提示)、用法錯;照規則該收、處理時出錯的一律 rc1——讀原檔丟 OSError、壓縮時丟例外(含 MemoryError)、記憶體內驗證失敗、寫檔時 OSError、fsync 失敗、寫完從磁碟讀回驗不過、刪原檔丟 OSError。多個檔逐個處理、彼此不影響;總離開碼:有任何一個 rc1 就回 1,否則有任何一個 rc2 就回 2,否則 0(出錯比拒絕要緊,不讓「已動手但失敗」被拒絕蓋掉)。訊息裡的檔名與帳上字串一律過 `_out_clean`。
  - 中斷殘檔:`_write_bytes_atomic` 只管得到 Python 例外;被強制中斷(SIGKILL、斷電)時會留下 `<p>.xz.<行程編號>-<8 位亂數>.tmp-wlf`。`.gitignore` 補 `*.tmp-wlf`(這個副檔名只有 `_write_bytes_atomic` 會產,筆記寫入中斷留下的也一併忽略)與 `*.restore-tmp`(〈回退〉腳本的暫存檔),不會被 `git add governance` 帶進提交;認得出來的方式就是這個檔名樣式,確認沒有程序開著它(`lsof`)之後用字面絕對路徑刪。指令不自動刪(分不出是不是別的程序正在寫)。消費專案的忽略行由 lumos 安裝流程管,這次不補:只有被強制砍掉才會留下暫存檔、`git status` 看得到、記帳時大檔提醒會唸,替消費專案寫忽略行要動安裝流程,不在這個小改動範圍;回頭條件見上面的 REVISIT。
- 記帳提醒(範圍 5):門檻是大於 `_CANARY_EVIDENCE_SOFT_CAP_BYTES`(`50 * 1024 * 1024`,名字照鄰居 `_CANARY_SCOPE_SOFT_CAP_LINES`),跟代管平台「超過 50 MiB 警告」同一條線;剛好 50 MiB 不印。只提醒、不擋。取捨:記帳記的是原檔指紋,壓縮一定在記帳之後才做,所以記帳時擋等於「這份合法的檔永遠記不進帳」;真正會出事的是推送,而推送那一刻平台自己會擋,工具多擋一次只是提早告訴你,不防任何新的錯。印法照鄰居:標準錯誤、多行(「提醒:…」/「不擋你記錄…」/「接下來…」),不改離開碼、不在帳上加欄位(帳格式不動);位置在記帳成功之後(提醒的是「已記進帳的這份檔」,寫帳失敗時不該印)。內容:這份檔多大、代管平台 100 MiB 擋推送;是 --snapshot 的,說明「這一輪的快照現在不能壓,下一輪改用排除卷證資料夾的凍結指令,開出下一輪之後才能用 `lumos loop evidence-xz <路徑>` 壓,壓的時機照技能文件〈收尾順序〉那段」;是 --report 或 --intake 的,說明「報告與收貨紀錄不收壓縮,這麼大多半是貼錯檔」。
- 技能文件與程式訊息(範圍 6):
  - 排除整個 `governance/review-reports/`,不是只排除「這個迴圈底下的 .patch」——實測主線上那份 61MB 快照裡有 569 段差異落在卷證資料夾,來自至少五個不同迴圈的資料夾(同一條分支上的實驗與別的審查),只排這個迴圈的 .patch 擋不住;主線上 101MB 那份是 .bundle 不是 .patch。排除的寫法用 git 路徑規格的 top 與 exclude 兩個標記,在子資料夾裡執行也排得對。卷證是紀錄不是碼,不必送審。`_disposal_security_step` 抓不到檔名時的擋下訊息改成「代碼審的凍結材料是整條分支排除卷證資料夾的 diff(`git diff <merge-base>..HEAD -- ':/' ':(top,exclude)governance/review-reports/'`)」,不然照訊息重凍會被帶回舊指令。
  - 凍結前多一步(取代原本的「紀錄類副檔名」清單):先跑 `git -c core.quotePath=false diff --name-only --diff-filter=d <merge-base>..HEAD -- ':(top)governance/review-reports/'` 與 `git -c core.quotePath=false diff --summary <merge-base>..HEAD -- ':(top)governance/review-reports/'`,看卷證資料夾裡這次新增或改了模式的檔;其中副檔名在既有程式檔清單 `_NODEHOME_CODE_EXTS`(scripts/lumos 裡「改程式要動圖譜」那道閘用的清單)裡、或 `--summary` 印的模式不是 100644(100755 可執行、120000 符號連結、160000 子模組)的,它就不是單純的紀錄——停下,把它搬出卷證資料夾再凍。不另立紀錄類白名單:卷證裡合法的副檔名很多(.bundle、.diff 等都在版本庫裡),白名單會擋掉正常卷證。
  - 修補差異 `rN-repair.patch`(templates.md §3.1 第 2 步):同樣在 `--` 後面加排除;第 5 步「純歷史卷證可歸檔不重讀,但要在 binding 逐檔列 archive_only 及理由;不能只按目錄前綴排除,更不能把卷證目錄中的可執行檔當紀錄」這句照舊成立,兩者的關係寫明:這次排除的是「審材差異裡的歷史卷證」,目的是不讓差異把前幾輪卷證整份包進去,不是把東西歸類成紀錄而免審;所以被排除的每支檔仍照第 5 步逐檔列進 binding 的 archive_only(清單用上面那條 `--name-only` 指令取),卷證資料夾裡出現上一條會叫停的檔(程式副檔名或模式不是 100644)時,那支檔不排除、照第 5 步列進必讀材料(用第二條只指那支檔的 diff 補進材料)。代碼審的凍結快照沒有 binding,靠上一條「凍結前多一步」把關;要不要做成機械檢查列在〈要人裁〉。
  - 壓縮那一段寫在 SKILL.md〈收尾順序〉旁:只有已經長大的進行中迴圈才需要。順序:①最後一輪記完帳——這一輪照常派席、審排除卷證之後的快照,是實質審查;不允許只為搬檔開一輪沒有實質審查的空轉輪;多開這一輪會超過分級上限時,先照跑滿上限的流程過人裁(`cap-decision` 與跑滿回顧)才能開。②已有 verdict.json、而且它的判定輪就是要壓的那一輪時(壓縮指令會 rc2 拒絕、講要先重凍):新一輪的卷證與要壓的那份舊輪原檔若還沒進 HEAD,先做本機暫時提交(不推,第 3 步壓掉;代碼審現行做法)——重凍要求閉包裡每份檔已提交且與 HEAD 一致;再 `lumos loop replay <編號> --freeze --spec <最後一輪快照> --repo <根> --note "<為什麼重凍>"` 重凍到最後一輪。沒有判定檔、或判定輪不是要壓的那一輪就跳過這步。③`lumos loop evidence-xz` 壓舊輪快照。④收尾順序第 3 步壓提交(把含原檔的本機暫時提交壓掉,不然歷史裡那個大 blob 照樣會被推)。⑤第 4 步表態。⑥第 6 步凍結判定與 code-loop pass——這時判定檔已經存在,凍結要帶 `--note`,舊判定檔會再歸檔一份。大檔已經進過本機暫時提交時一定要先壓縮、再壓提交、再表態與留痕。已經留痕之後才壓的,照〈收尾順序〉節尾「只要再壓提交、沒改檔,回第 3 步」的既有規則重跑表態與留痕(把本機提交壓成一個,原本記的提交就不再是祖先,留痕必定失效)。
- 估計改動:scripts/lumos 約 385 行(共用解壓約 50、快照純讀與 `_prov_read` 約 30、資安席一步約 15、凍結與回放約 35、判定檔讀法抽輔助約 25、壓縮指令約 180(含落盤與離開碼彙總)、從 `_spec_freeze_out_path` 抽出取片段的小輔助約 10、記帳提醒約 20、指令登記三處約 20),測試約 700 行(19 條條款),技能文件約 50 行,`.gitignore` 2 行。

## 條款

- [S1] 當帳上快照的原檔不存在、而同資料夾有內容正確的 `<p>.xz` 時,`_prov_read` 對快照鍵應判對得上,而且解壓後內容被改一個位元組時應判指紋不符;原檔與 `<p>.xz` 都不在時應判讀不到、第二欄照舊是帳上路徑 [test:t_evidence_xz_fallback_verifies_decompressed_sha] [scope:1]
- [S2] 當原檔與 `<p>.xz` 同時存在時,讀卷證應只讀原檔,壓縮檔內容壞掉或不同也不影響判定 [test:t_evidence_xz_raw_wins_when_both_exist] [scope:1]
- [S3] 當壓縮檔是輸出炸彈、檔頭宣告超過記憶體上限的字典、檔尾被截斷、串流後面多接了資料(含四位元組補零與第二個串流)、或不是 xz 容器時,讀卷證應回讀不到而不丟例外,讀不到時第二欄是 `<p>.xz` 的路徑,而且把輸出上限調成 4 MiB 時用 tracemalloc 量的配置尖峰應低於記憶體上限加輸出上限加兩塊再加 1 MiB [test:t_evidence_xz_rejects_bomb_truncated_trailing] [scope:1]
- [S4] 當原檔存在但讀不了(是資料夾、沒有讀權限或是斷掉的符號連結)時,讀卷證應回讀不到,不應改讀壓縮檔;原檔不在而 `<p>.xz` 是資料夾、或帳上路徑含 NUL 時,應回讀不到而不丟例外 [test:t_evidence_xz_no_fallback_when_raw_unreadable] [scope:1]
- [S5] 當一個有資安席的兩輪代碼審迴圈把第一輪的快照(含一個非 UTF-8 位元組)壓成只剩 `.xz` 時,處置閘的輸出與離開碼應跟壓縮前逐字相同 [test:t_evidence_xz_disposal_same_verdict_as_raw] [scope:2]
- [S6] 當報告或收貨紀錄的原檔不存在、只剩 `<p>.xz` 時,讀卷證應照舊回讀不到,後援只認快照鍵 [test:t_evidence_xz_report_intake_no_fallback] [scope:1]
- [S7] 當凍結判定時閉包裡的舊輪快照只剩已提交的壓縮檔時,應凍結成功、files 的鍵是帳上路徑、sha256 是解壓後內容的、git_blob 是壓縮檔在 HEAD 的編號;壓縮檔未提交或與 HEAD 不一致時應擋下 [test:t_evidence_xz_replay_freeze_records_xz_blob] [scope:3]
- [S8] 當凍結之後才把舊輪快照壓縮時,回放應不報卷證被動,解壓內容被改時應報被動;golden 的 rows 有一列解不出來時回放應判紅,files 裡不在任何列 snapshot_path 的路徑應照舊直接算指紋 [test:t_evidence_xz_replay_golden_after_compress] [scope:3]
- [S9] 當壓縮一份舊輪快照時,應產生 `<p>.xz`、解回指紋等於帳上、原檔被刪;原檔已不在時重跑應 rc0 並印已壓過而且不動任何檔;原檔還在而 `.xz` 已正確時重跑應只刪原檔 [test:t_evidence_xz_cmd_roundtrip_and_idempotent] [scope:4]
- [S10] 當指定的檔不在卷證資料夾、repo 根以下有符號連結、有多重硬連結、以 `.xz` 結尾、沒被記成快照、被記成報告或收貨紀錄、被最新一輪引用、引用它的迴圈有不帶輪次的列、是現行判定檔的判定輪快照、判定檔判不出判定輪(是符號連結、解析失敗、缺 all_row_shas)、迴圈編號含路徑字元、超過解壓上限、指紋跟帳上不同、有帳列只用 spec_path 引用它而沒記快照指紋、原檔在而已有的 `.xz` 解回指紋不等、原檔不在而 `.xz` 解回指紋不等、或原檔與 `.xz` 都不在時,壓縮指令應 rc2 而且不新增、不刪也不改任何檔 [test:t_evidence_xz_cmd_rejects_out_of_scope] [scope:4]
- [S11] 當讀原檔丟 OSError、壓縮時丟 MemoryError、記憶體裡的驗證不過、寫入丟 OSError、fsync 失敗、或寫完從磁碟讀回的指紋對不上時,壓縮指令應保留原檔、不留壓縮檔、不留暫存檔而且離開碼是 1;刪原檔丟 OSError 時應離開碼 1、原檔與正確的壓縮檔都在;一次給兩個檔、一個 rc1 一個 rc2 時總離開碼應是 1 [test:t_evidence_xz_cmd_keeps_raw_on_failure] [scope:4]
- [S12] 當記帳的報告、快照或收貨紀錄大於 50 MiB 時,記帳應照常寫入而且離開碼不變,並在標準錯誤印出提醒;剛好 50 MiB 時不印 [test:t_canary_record_warns_large_evidence] [scope:5]
- [S13] 當讀技能文件的兩處代碼審凍結指令與修補差異指令時,三處都應帶排除 `governance/review-reports/` 的路徑規格,凍結前檢查的兩條指令都應帶 `<merge-base>..HEAD` 與 `-- ':(top)governance/review-reports/'`,資安席一步抓不到檔名的擋下訊息應帶同一組排除;而且照凍結指令在含卷證提交的測試 repo 產出的快照不含卷證資料夾的檔 [test:t_code_loop_freeze_cmd_excludes_evidence_dir] [scope:6]
- [S14] 當壓縮檔解壓後剛好等於上限時,讀卷證應讀得到;比上限多一個位元組時應回讀不到 [test:t_evidence_xz_limit_boundary] [scope:1]
- [S15] 當執行環境匯入不了 lzma 時,讀側遇到只剩壓縮檔的快照應回讀不到並提示缺 lzma,壓縮指令應 rc2,其他指令照常執行 [test:t_evidence_xz_lzma_missing_unreadable] [scope:1]
- [S16] 當卷證資料夾裡留有原子寫入的暫存檔或回退腳本的暫存檔時,版控應忽略它 [test:t_evidence_xz_tmp_ignored_by_git] [scope:4]
- [S17] 當帳尾有一筆不帶輪次的規格閘留痕、或結局帳列時,壓縮指令算最新一輪應先篩掉它們,最新一輪的快照仍應被拒絕壓縮(rc2、不動任何檔);帳上輪次用了 `__` 字首、同一輪被隔開、或輪次是 null 時應整條拒絕 rc2 [test:t_evidence_xz_cmd_latest_round_ignores_spec_gate_rows] [scope:4]
- [S18] 當現行判定檔大於 256 KB 而內容合法時,壓縮指令應照常判出判定輪,判定輪不引用的舊輪快照應壓縮成功 [test:t_evidence_xz_cmd_big_verdict_file_ok] [scope:4]
- [S19] 當判定檔的判定輪就是要壓的那一輪時,壓縮指令應先 rc2 拒絕;照技能文件把新一輪卷證與原檔暫時提交、帶 --note 重凍到新一輪之後,壓縮應成功,而且對新判定檔回放應不報紅 [test:t_evidence_xz_refreeze_then_compress_judge_round] [scope:4]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 假 repo 一筆帳列,快照原檔刪掉、旁邊放用 lzma 壓的正確 `.xz`;另一份把解壓後內容改一個位元組再壓;第三份原檔與 `.xz` 都不在 | 第一份判 ok;第二份判 mismatch;第三份判 unreadable、第二欄是帳上路徑(不帶 `.xz`) | Debian 套件庫格式:壓縮索引也要列未壓縮內容的指紋,驗的是解壓後內容(https://wiki.debian.org/DebianRepository/Format);設計:沒壓過的卷證遺失時訊息不變 |
| S2 | 原檔內容正確、`.xz` 是隨便的位元組 | 判 ok,壓縮檔沒被開 | 設計:原檔在就只讀原檔,現有卷證行為零變化 |
| S3 | 輸出上限常數調成 4 MiB 跑這一組(不用真的 512 MiB):1 GiB 全零用 preset 6 壓成的 `.xz`(用 LZMACompressor 分塊餵,不一次配置 1 GiB);64 位元組、檔頭宣告 256 MiB 字典的 `.xz`;正確 `.xz` 砍掉最後 100 位元組;正確 `.xz` 後接垃圾;後接四個零位元組;兩個串流串接;舊式 .lzma 改名 `.xz`。前兩份另用 tracemalloc 量(量的是 `tracemalloc.get_traced_memory()` 的尖峰,不量行程記憶體) | 七份都判 unreadable、不丟例外、第二欄是 `.xz` 路徑;前兩份尖峰都低於門檻 64 + 4 + 2 + 1 = 71 MiB(記憶體上限 + 輸出上限 + 兩塊 + 1 MiB);沒有上限保護時前者尖峰超過 1 GiB、後者約 256 MiB,都至少是門檻的兩倍,測試才量得出上限有沒有作用 | 編排者重現 2026-12-11:preset 6 的 64 MiB 全零、輸出上限 4 MiB、照計劃讀法尖峰 14.04 MiB(字典 8 MiB 在內);64 位元組、宣告 256 MiB 字典的檔尖峰 256.07 MiB,memlimit 64 MiB 時丟「Memory usage limit exceeded」;lzma preset 6 壓 1 GiB 全零得 156,316 位元組;r1 邊界席實測補零、雙串流、.lzma 的行為;Python 官方文件 max_length、memlimit、FORMAT_XZ、unused_data(https://docs.python.org/3/library/lzma.html) |
| S4 | 原檔路徑是資料夾/無讀權限/斷掉的符號連結,旁邊各放正確 `.xz`;原檔不在、`<p>.xz` 是資料夾;帳上路徑含 NUL | 五種都判 unreadable、不丟例外 | 設計:只有「不存在」才退到壓縮檔;開檔與解壓同一個 try |
| S5 | 兩輪、定錨 high、第一輪有資安席的假代碼審迴圈(第二輪是判定輪),第一輪快照裡有一行含 `\xff` 位元組;先跑處置閘存輸出;把第一輪快照壓成 `.xz`、刪原檔,重跑 | 兩次 `[disposal]` 各行與離開碼逐字相同、不丟例外 | 設計:讀法換了、判定不變;解碼與現行 `read_text(errors="replace")` 同義 |
| S6 | 報告原檔刪掉、旁邊放正確 `.xz`;收貨紀錄同樣做 | 兩者都判 unreadable | 設計:後援只放在快照鍵,報告與收貨紀錄的讀者太多,壓縮指令不收 |
| S7 | 同 S5 的迴圈,第一輪快照壓縮後提交,跑 `loop replay --freeze`;另一份壓縮檔改動未提交 | 前者 rc0、files 鍵為原路徑、sha256 等於原內容、git_blob 等於 `git rev-parse HEAD:<p>.xz`;後者 rc2 擋 | 設計;既有凍結前置「卷證要已提交且與 HEAD 一致」的規則延伸到壓縮檔 |
| S8 | 兩輪的迴圈先凍結(原檔都在,判定輪是第二輪),再壓第一輪快照、刪原檔,跑回放;另把解壓內容改一字再壓;再一份把 golden 的 rows 改壞一列;再一份在 golden 的 files 加一條不在任何列 snapshot_path 的報告路徑 | 第一份不報「凍結檔被動」;第二份報;第三份回放 rc1;第四份那條路徑照舊直接算指紋(不去找 `.xz`) | 設計:回放驗的是內容指紋,存放形式換了不算被動;改壞內容照舊要紅;rows 壞照現行判紅 |
| S9 | 兩輪迴圈第一輪記過的 3 MB 文字快照;壓完再跑一次;另一份先放好正確 `.xz` 再跑 | 產生 `.xz`、解回指紋等於帳上、原檔消失;第二次 rc0、印已壓過、`.xz` 位元組不變;第三份只刪原檔 | 實測 2026-12-11:主線 61,025,471 位元組的快照壓成 2,010,880 位元組、6.6 秒,解壓 0.17 秒、sha256 相同 |
| S10 | 卷證資料夾外的檔;資料夾內經符號連結的檔;`x.patch.xz`;沒被帳記過的檔;被記成報告的檔;被記成收貨紀錄的檔;最新一輪引用的快照;引用它的迴圈有一列缺 round 鍵;現行 verdict.json 判定輪的快照;verdict.json 是符號連結;verdict.json 內容不是合法 JSON;verdict.json 缺 all_row_shas;迴圈編號含 `/` 的帳列引用的快照;上限常數調小後超過上限的檔;帳上記過但內容已改的檔;另有一筆帳列只用 spec_path 引用它;有第二個硬連結的舊輪快照;原檔在、旁邊已有解回指紋不等的 `.xz`;原檔不在、`.xz` 解回指紋不等;原檔與 `.xz` 都不在(帳上記過的路徑) | 每一種都 rc2、資料夾內沒有新增或刪除任何檔、原檔與已有的 `.xz` 位元組不變;只用 spec_path 引用那一種訊息講「這列沒記快照指紋」 | 設計:只收讀側會後援、而且壓了讀得回來的檔;判不出判定輪、硬連結這類情形保守拒絕;判定檔合法只有一個定義 |
| S11 | 注入讀原檔丟 OSError;注入壓縮丟 MemoryError;注入記憶體驗證失敗;注入 `_write_bytes_atomic` 丟 OSError;注入 `os.fsync` 丟 OSError;注入「寫完從磁碟讀回」的指紋不符;另注入刪原檔丟 OSError;另一次給兩個檔,一個注入寫入 OSError、一個沒被帳記過 | 前六種都原檔在、沒有 `.xz`、沒有 `*.tmp-wlf`、rc1;刪原檔失敗那種 rc1、原檔與 `.xz` 都在、`.xz` 解回指紋等於帳上;兩個檔那次總離開碼 1 | 設計;沿用既有原子寫入的「失敗刪暫存檔」,其餘由指令自己刪剛寫的 `.xz`;落盤做法見 https://lwn.net/Articles/667807/ |
| S12 | 50 MiB 整與 50 MiB 加 1 位元組的報告各記一次 | 前者不印、後者在標準錯誤印提醒;兩次都寫進帳、離開碼相同 | 代管平台文件:超過 50 MiB 警告、超過 100 MiB 擋(https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github) |
| S13 | 測試 repo:主線一個提交;分支提交一支程式檔與一份卷證快照,再照技能文件的凍結指令(從子資料夾執行)產快照;另讀 templates.md §3.1 第 2 步那行、SKILL.md 凍結前檢查那兩條指令、`_disposal_security_step` 抓不到檔名時的擋下訊息 | 新快照只有那支程式檔的差異段;修補差異那行與擋下訊息帶同一組排除;凍結前檢查兩條都帶範圍與卷證資料夾路徑規格 | 實測 2026-12-11:這個 repo 最近 30 個提交,不排除時 2,653 支檔、約 120 萬行新增;排除卷證資料夾後 392 支檔、約 5.6 萬行,排除後的檔名清單裡卷證資料夾 0 筆;r2 合約席實測不帶範圍的 `git diff --summary` 只看得到工作樹變動 |
| S14 | 上限常數調成 1 MiB;內容剛好 1 MiB 與 1 MiB 加 1 位元組的兩份 `.xz` | 前者 ok、後者 unreadable | r1 邊界席縮小版實測:剛好等於上限能讀完、加一判超限 |
| S15 | 讓 `import lzma` 失敗(把 sys.modules 裡的 lzma 設成 None),對只剩 `.xz` 的快照跑留痕;跑壓縮指令;跑 `lumos --help` | 第一個 unreadable 且標準錯誤有缺 lzma 提示;第二個 rc2;第三個 rc0 | Python 官方文件:lzma 依賴編譯時的 liblzma;設計:只在函式內匯入 |
| S16 | 在卷證資料夾放一支 `r1-snapshot.patch.xz.123-abcd1234.tmp-wlf` 與一支 `r1-snapshot.patch.restore-tmp`,跑 `git check-ignore` | 兩支都判被忽略 | 既有先例:`.gitignore` 已忽略凍結判定的 `.verdict*.tmp` |
| S17 | 兩輪迴圈(第二輪是最新一輪),帳尾再補一筆同編號、不帶輪次的規格閘留痕(kind 是 spec-gate)與一筆結局帳列,對第二輪快照跑壓縮;另一份帳把某一輪的輪次改成 `__x`;再一份讓第一輪的列在第二輪之後又出現一筆;再一份把一列的輪次改成 null | 第一份 rc2、訊息講「最新一輪引用」、不動任何檔;後三份 rc2、訊息講帳的輪次有問題 | 設計:讀帳照 `_canary_ledger_scan`(篩法同凍結端 `_loop_review_row`,輪次 null 判壞列),分輪錯誤照 `_disposal_round_groups` 的擋下 |
| S18 | 三輪迴圈,現行 verdict.json 判定輪是第三輪,rows 裡塞足帳列原文讓整份大於 256 KB;對第一輪快照跑壓縮 | rc0、產生 `.xz`、原檔被刪 | 編排者核對:`_codeloop_pass_read_verdict` 用 `_retro_read_bytes(path, limit=None)`,預設 `_RETRO_MAX_BYTES` 是 256 KB;r2 合約席量到現有最大的判定檔 108,098 位元組 |
| S19 | 兩輪迴圈、第一輪有資安席;只有第一輪時凍結(判定輪是第一輪)並提交;再記第二輪帳(快照用排除卷證的指令產)、不提交,對第一輪快照跑壓縮;把第二輪卷證提交後帶 `--note` 重凍;再跑壓縮;再跑回放 | 第一次壓縮 rc2、訊息講判定輪要先重凍;重凍 rc0、判定輪是第二輪;第二次壓縮 rc0;回放 rc0 | r2 通才席:重凍要求閉包每份檔已提交;既有重凍要帶 `--note` 的規則 |

## 實務隱患

- 已排除:金流:只動審查卷證的存放與讀法,不碰付款
- 已排除:對外送出:不連網路、不呼叫外部服務;只多讀寫本機檔與 git
- 不可逆:壓縮指令會刪原檔。保護:只收舊輪快照;原檔超過解壓上限就不壓(壓了讀不回);記憶體驗一次、寫完對 `<p>.xz` 與所在資料夾 fsync、再從磁碟驗一次,全部過了才刪(斷電時不會只剩一份空的壓縮檔);刪之後原內容可由壓縮檔無損解回(〈回退〉那幾行),原檔若已提交過也能從版控歷史取回。
- 守衛面:處置閘與凍結判定是會擋人的閘,這次換了它們讀舊輪快照的方式。風險是後援讓「該判讀不到的」變成判得過——對策是只有快照鍵後援(S6)、原檔存在時完全不後援(S2、S4),壓縮檔解壓後照樣用帳上指紋驗(S1),截斷、炸彈、多接資料、非 xz 容器一律判讀不到(S3),整個迴圈壓縮前後判定逐字相同(S5)。誤擋的逃生口:讀側判壓縮檔讀不到時,照〈回退〉把 `.xz` 解回原檔就回到現在的行為;這次沒有新增任何可以跳過閘的旗標,也就沒有新的繞過路徑要留痕。壓縮指令本身不是閘,刪原檔前的指紋比對就是它的留痕(指紋本來就在帳上)。`code-loop pass` 讀判定檔改叫共用輔助,合法定義多驗 rows 是字串清單,只會更嚴。
- 資安:①解壓炸彈有兩種:輸出炸彈(156 KB 的 `.xz` 可以解成 1 GiB)靠 512 MiB 輸出上限與串流判斷擋;字典炸彈(幾十位元組的檔在檔頭宣告 GiB 級字典,解碼器一開始就照宣告配置)靠 64 MiB 解碼記憶體上限擋,超過時解壓器丟錯、判讀不到(S3、S14)。②壓縮檔是二進位,逐字掃描的秘密掃描看不到內容。主線目前沒有內建的秘密掃描排除設定,掃不掃卷證資料夾由各專案的掃描設定決定;舊輪快照可能含後來已從程式碼拿掉的內容,壓縮後只剩壓縮檔裡有。依工具鏈威脅模型(單人、不防 AI 刻意偽造)不另加掃描,代價列在〈要人裁〉。③壓縮指令只收 repo 內卷證資料夾、repo 根以下不跟符號連結(S10)。④`.xz` 本身是符號連結時讀側照讀,內容仍要過帳上指紋,沒有新的洩漏面。⑤凍結排除卷證之後,卷證資料夾裡夾帶的程式檔、可執行檔、符號連結、子模組不會出現在快照裡,靠技能文件「凍結前多一步」的人工檢查(模式不是 100644 就停)把關,要不要機械化列在〈要人裁〉。
- 併發(不適用):壓縮指令一次一個行程處理指定檔;暫存檔名帶行程編號與亂數、獨佔建,兩個行程同時壓同一檔時後到的那個看到 `.xz` 已在會走「指紋一樣就只刪原檔」那條路
- 資源:讀側一次解壓的配置尖峰約為「解碼記憶體上限 + 輸出上限 + 兩塊」:記憶體上限 64 MiB 管解碼器的字典,輸出上限 512 MiB 管累積的 bytearray(單一 bytearray、不轉 bytes,超過立刻停並丟棄)。S3 把輸出上限調成 4 MiB,以 tracemalloc 的配置尖峰驗「低於記憶體上限 + 輸出上限 + 兩塊 + 1 MiB」(不量行程記憶體);實測 preset 6 尖峰 14.04 MiB,其中 8 MiB 是字典。合法的大快照之後還要解碼成文字取檔名,Python 字串只要含一個基本平面以外的字元就每字四位元組,最壞是位元組數的四倍:124 MB 那份位元組加文字最壞約 620 MB;資安席一步改成每筆取完檔名就丟位元組與文字、不跨列保留,同一時間只有一份,跟現在逐筆讀原檔一樣,不是新增的。壓縮指令一次讀進整份原檔、壓縮結果與解回驗證的那份,最壞約原檔兩倍多(上限內最大約 1.1 GiB),加上 preset 6 壓縮器約 94 MiB,是一次性的手動指令;配置失敗(MemoryError)回 rc1、原檔不動。秒數:縮範圍後只有舊輪快照會被解壓,處置閘裡只有資安席一步會讀它——每筆引用壓縮快照的資安席帳列解壓一次(改成重用位元組後不再讀第二次;同一份快照被多筆資安席帳列引用時每筆各解一次,不快取);124 MB 那份單次約 0.3 到 0.4 秒(由 61 MB 實測 0.17 秒推估),一般迴圈只有一兩筆,處置閘多約 1 秒內;凍結跑兩趟處置閘、回放跑完整性檢查加一趟處置閘,各約兩倍。量級小,不做快取(快取要多一份失效規則,換來的不到一秒)。壓縮 124 MB 約 18 秒(編排者實測)。測試造大檔(S3 的 1 GiB 全零)用 LZMACompressor 分塊餵,不一次配置。檔案釋放:解壓與壓縮都用 with 開檔,例外時關檔。
- 效能:處置閘與凍結判定不在熱路徑上(一次審查迴圈跑幾次);沒壓過的卷證多一次「原檔存不存在」的判斷,成本可忽略。推送前的閘若跑處置閘,最壞多約 1 秒(見資源)。
- 相容:①技能文件改了凍結指令後,進行中的迴圈前幾輪用舊指令、後幾輪用新指令。資安席一步判的是「判定輪快照的檔名減去資安席快照看過的檔名」,另比每支檔的新版 blob。資安席用舊指令(含卷證)、判定輪用新指令(不含):判定輪的檔更少,只會讓「沒看過」更少。反過來,判定輪用舊指令、資安席用新指令(例如另一台機器的技能文件還沒更新):判定輪快照裡卷證資料夾那幾支檔會被判「資安席沒看過」、資安席一步擋下;擋下訊息列出的檔全在 `governance/review-reports/` 底下就是這種情形,處理是更新技能文件、下一輪改用新指令凍結判定輪快照。引句核對若有席位引用快照裡的卷證文字,新快照找不到那句會判不錨定——卷證是紀錄不是碼,正常不該引;遇到時那一席不當載體。②舊版 lumos 讀新卷證:安裝版的 lumos 停在本機 main 不會自己更新,舊版只讀原檔,遇到只剩 `.xz` 的舊輪快照會判讀不到、處置閘擋下。升級順序:先把含這次實作的版本合進主線、各機器跑安裝(或在工作樹用 `python3.14 scripts/lumos`),再壓任何卷證;CI 與推送前的閘用 repo 內那支 scripts/lumos,不受安裝版影響。③新版讀舊卷證:沒有 `.xz` 時行為一個位元組不變。④`code-loop pass` 改叫共用的判定檔讀法後,合法定義多一條「rows 是字串清單」;凍結端寫的判定檔一律帶 rows,只有手改或殘缺的判定檔會多被擋,方向是更嚴。
- 推送:壓縮之前的本機提交裡如果已經有大原檔,只壓工作樹不夠,歷史裡那個 blob 照樣會被推;技能文件寫明壓縮排在〈收尾順序〉第 3 步壓提交之前(見〈做法〉技能文件第四點)。

## 回退

還原實作提交即回到只讀原檔;帳格式沒變,沒有資料要搬。已經被壓縮的卷證在回退後會被讀側判「讀不到」,回退前要先把它們逐檔解回原檔。解回不另做工具入口,用下面幾行標準庫程式:先刪掉自己上次中斷留下的暫存檔(可重跑),解到暫存檔、驗指紋等於帳上、原檔不存在才換上位;任何一步不符就停、不動原位置。解壓同樣帶 64 MiB 記憶體上限與 512 MiB 輸出上限。

```
python3 - '<p>.xz' '<帳上 snapshot_sha256>' <<'EOF'
import hashlib, lzma, os, sys
src, want = sys.argv[1], sys.argv[2]
dst = src[:-3]
tmp = dst + ".restore-tmp"
assert src.endswith(".xz") and not os.path.lexists(dst), "原檔位置已有東西,先確認"
if os.path.lexists(tmp):
    os.unlink(tmp)   # 上一次中斷留下的(只會是這段程式自己產的),先刪再來,可重跑
d = lzma.LZMADecompressor(format=lzma.FORMAT_XZ, memlimit=64 * 1024 * 1024)
data = bytearray()
with open(src, "rb") as f:
    while not d.eof:
        chunk = f.read(64 * 1024) if d.needs_input else b""
        if d.needs_input and not chunk:
            break
        data += d.decompress(chunk, max_length=1024 * 1024)
        assert len(data) <= 512 * 1024 * 1024, "解出來超過上限"
    rest = f.read(1)
assert d.eof and not d.unused_data and not rest, "壓縮檔不完整或後面多接資料"
assert hashlib.sha256(data).hexdigest() == want, "解回內容的指紋跟帳上不同"
with open(tmp, "xb") as f:
    f.write(data)
os.replace(tmp, dst)
EOF
```

這段跟讀側用同一種判法(只收 xz 容器、有記憶體與輸出上限、要走到串流結尾、不准多餘資料),不用 `lzma.open(...).read()`——那個寫法對檔尾垃圾靜默忽略、會把多個串流接起來,比讀側寬。確認原檔回來、指紋對上之後,再用字面絕對路徑刪 `.xz`。`.gitignore` 已忽略 `*.restore-tmp`,中斷殘檔不會被帶進提交。技能文件的排除指令可以單獨保留,它不依賴讀側後援。

## 要人裁

- 異議一(已寫進範圍 6):凍結時排除整個 `governance/review-reports/`,而不是只排除「這個迴圈資料夾底下的 .patch」。理由是實測巢狀來源跨迴圈、也有 .bundle。代價是同一條分支上別的迴圈的卷證(實驗紀錄等)也不再送審。起草者自定,待使用者複核。
- 跟設計審範本的關係:templates.md §3.1 第 5 步說「不能只按目錄前綴排除,更不能把卷證目錄中的可執行檔當紀錄」。修補差異那邊照舊逐檔列 archive_only,碰到程式副檔名或模式不是 100644 的檔就不排除;代碼審的凍結快照沒有 binding,只靠技能文件裡「凍結前先列卷證資料夾這次新增或改了模式的檔、有程式副檔名或模式不是 100644 就停」那一步,是人工步驟。要不要做成機械檢查(例如 `pitfalls --diff` 對卷證資料夾裡這兩種檔示警),待使用者裁。
- 壓縮範圍(r1 收貨定案,編排者方向):只收舊輪快照,而且現行判定檔判定輪引用的快照也不收(要壓先重凍到新的一輪)。代價是主線上那幾份沒記帳的大檔(materials 資料夾裡的整條分支差異、.bundle)、報告、最新一輪的快照,這支指令都不收;補記舊輪帳列或手動 quote-check 舊輪快照時要先解回;歸檔判定檔不保證可回放。
- 為了壓檔得多開一輪(r2 收貨補):事故那種「最大的快照就是最新一輪」,要先多審一整輪才能壓它;已有判定檔還要暫時提交、重凍,收尾時再凍一次(多一份歸檔判定檔)。多開這一輪會超過分級上限(high 3 輪)時,要先照跑滿上限的流程過人裁(`cap-decision` 與跑滿回顧)才能開。不允許只為搬檔開一輪沒有實質審查的空轉輪——新的一輪要照常派席審排除卷證之後的快照。編排者代裁,待使用者複核。
- 解壓上限:輸出上限 512 MiB(現在最大的真實卷證約 124 MB,取約四倍;再大的檔本來就不該存進版本庫;也可以用 256 MiB 或 1 GiB);解碼記憶體上限 64 MiB(壓縮指令產的 preset 6 解碼約 9 MiB;代價是 preset 9 手壓的檔讀不到)。
- 記帳提醒門檻大於 50 MiB、只提醒不擋(取捨在〈做法〉)。另一個選項是推送前對這次要推的新 blob 檢查,超過 100 MiB 就擋並印壓縮指令——平台本來就會拒,工具擋只是在整套推送前檢查跑完之前就講清楚,省幾分鐘;這次沒放進範圍。
- 主線上已經推上去的 61MB、72MB、101MB 舊檔:不在這次;可另開一案評估要不要壓(其中有沒記帳的,要先決定讀側怎麼後援)。
- 壓縮檔對秘密掃描不透明:主線沒有內建的秘密掃描排除設定,各專案的掃描若涵蓋卷證資料夾,壓縮後就看不到舊輪快照的內容(其中可能有已從程式碼拿掉、只留在快照裡的東西)。目前判定不另處理(理由見〈實務隱患〉資安②);若之後推送前的秘密掃描要求涵蓋卷證,再加「掃描前解壓」。
- 這份計劃的方向(讀側後援、壓縮指令、凍結排除、不做 LFS 與拆檔)來自編排者會談轉述(2026-12-11),r1 收貨的縮範圍與 r2 收貨的 48 條折入、1 條放行也是編排者定的,待使用者複核。

## 審計修正紀錄

- r1(2026-12-11,6 席):44 條/blocking 10/全折、0 放行;一句結論:讀卷證的入口列不完,改成只壓舊輪快照、後援只放在讀快照與凍結回放那幾處。
- 卷證:`governance/review-reports/卷證壓縮存放與凍結排除卷證/`(六份席報告與 r1-intake.md)。
- 甲組(讀側入口列不完,四席各自找到不同漏網入口:`--spec` 的指紋、跑滿回顧的報告檢查、收貨紀錄的檔名樣式、記帳寫側):不逐個補入口,縮範圍——壓縮指令只收舊輪快照,後援只放在 `_prov_read` 的快照鍵與凍結、回放;資安席一步改成重用 `_prov_read` 的位元組;〈做法〉逐個寫明各入口改不改與理由,補「不加後援為什麼不夠、縮成這樣為什麼就夠」;REVISIT 不再綁另一條分支的檔名。
- 乙組(壓縮指令行為沒定清楚):冪等三種情形、輸入以 .xz 結尾拒絕、超過解壓上限拒絕、記憶體驗→`_write_bytes_atomic` 寫→磁碟再驗→才刪原檔、`.gitignore` 補 `*.tmp-wlf`、重用 `_spec_freeze_out_path` 與 `_write_refusal_reason`、帳上路徑相對比對、指定 xz 容器與不准多餘資料、lzma 函式內匯入、`_prov_read` 回傳形狀不變、帶 `--repo` 與 `_out_clean`。
- 丙組(數字):提醒門檻改大於 50 MiB;記憶體改成可驗的行為(單一 bytearray、超限即停,S3 用調小的上限驗),寫明上限只擋炸彈;解壓次數照縮範圍後的實際讀法重估。
- 丁組(流程與文件):壓縮排在收尾順序壓提交之前、已留痕後才壓要重跑;修補差異指令同樣排除並寫明跟範本第 5 步的關係;相容補舊版安裝讀新卷證與升級順序;回退改成先解到暫存、驗指紋、再換上位。
- 條款由 13 條改成 16 條:S6 改成「報告與收貨紀錄不後援」(原手動 quote-check 後援刪掉),新增 S14 上限邊界、S15 缺 lzma、S16 暫存檔被忽略;S3、S9、S10、S11、S12、S13 改寫。新增的拒絕條件「現行判定檔的判定輪快照」是縮範圍的一部分,不是新機制:不加它的話,回放用舊 golden 重跑處置閘會直接讀到已壓的判定輪快照而誤報邏輯漂移,要擋住就得再給引句核對與資安席判定輪讀法加後援,入口反而變多。
- r1 折入後一致性核對(2026-12-11):唯讀核對員找出 10 條前後不一致,其中 4 條照字面實作會做錯,全部已補;條款由 16 條改成 17 條(新增 S17)。逐條:
- 1:S8 原寫「凍結後再加一輪、再壓第一輪」,但凍結時第一輪就是判定輪、壓縮指令會拒;改成兩輪時凍結(判定輪是第二輪)再壓第一輪,〈做法〉凍結判定補「凍結後才壓的只可能是凍結當時不是判定輪的那些輪」。
- 2:S3 條款與預期值表的記憶體門檻不同;統一成預期值表那個較寬的式子,寫明量 tracemalloc 的配置尖峰、不量行程記憶體。
- 3:「拒壓現行判定檔判定輪快照」同步到〈名詞〉舊輪快照、〈範圍〉第 4 項、〈要人裁〉壓縮範圍、〈依據來源〉;〈現況〉把 golden 判定輪改寫成「已由拒壓擋掉、不需要後援」。
- 4:〈範圍取捨〉與技能文件收尾順序補一步:判定輪就是要壓的那一輪時先 `loop replay --freeze --note` 重凍到新的一輪再壓。
- 5:寫明怎麼認判定輪:verdict.json 頂層 `round` 配頂層 `rows`(原文字串清單、逐行解析);判定檔路徑不安全、讀不到、解析失敗或編號含路徑字元一律拒絕 rc2,不存在才照常。
- 6:寫明最新一輪先過 `_loop_review_row` 再丟 `_disposal_round_groups`,分輪錯誤整條拒絕 rc2;新增 S17 與預期值列。
- 7:〈做法〉檢查順序改成明列:先判原檔在不在,再分三條路;不存在的檔不算指紋、不量大小;`_write_refusal_reason` 丟 WriteBlocked 時拒絕 rc2。
- 8:S10 條款與預期值補四種情形:原檔在而 `.xz` 解回不等、原檔不在而 `.xz` 解回不等、兩個都不在、多重硬連結。
- 9:離開碼定成單一值:動手後出錯 rc1、拒絕沒動手 rc2;S11 預期值與〈做法〉離開碼那條一起改。
- 10:相對 repo 根的片段不對解析過的根做 relative_to,改從 `_spec_freeze_out_path` 抽出的小輔助取,既有呼叫端簽名不動。
- r2(2026-12-11,6 席):49 條/blocking 8/48 折入、1 放行;一句結論:解壓上限只管輸出、管不到檔頭宣告的字典,補解碼記憶體上限並把 S3 改成量得到的門檻,其餘照「重用既有函式、不加新機制」收斂。
- 卷證:`governance/review-reports/卷證壓縮存放與凍結排除卷證/`(六份 r2 席報告與 r2-intake.md)。
- 甲組(解壓記憶體,c1、b1、s1、s2、k4):共用解壓加 `memlimit=_EVIDENCE_XZ_MEMLIMIT`(64 MiB),字典炸彈落進「解壓器丟錯→讀不到」;壓縮指令固定 preset 6;資安①補字典炸彈;S3 門檻改成「記憶體上限 + 輸出上限 + 兩塊 + 1 MiB」、測試輸入要大到沒有上限時尖峰至少是門檻兩倍,加宣告 256 MiB 字典的小檔一列;大測試檔分塊造。
- 乙組(判定檔讀法,a1、k1、g3):從 `_codeloop_pass_read_verdict` 抽純讀取輔助(`limit=None`),「判定檔合法」只有一個定義;新增 S18(大於 256 KB 的判定檔照常判)。
- 丙組(讀帳,a2、b9):讀帳點名 `_canary_ledger_scan` 的 by_loop 與 bad_by_loop;缺 round 鍵與 round 為 null 都拒絕;「引用它的帳列」指篩過之後的列;只用 spec_path 引用的列訊息講「這列沒記快照指紋」。
- 丁組(收尾流程,g1、k9、g2、k10):重凍前先把新一輪卷證與要壓的原檔本機暫時提交;重凍與第 6 步凍結都帶 `--note`;新增 S19 走完整條路;多開一輪的代價、跑滿上限先過人裁、不准空轉輪寫進〈要人裁〉。
- 戊組(凍結前人工檢查,k2、g9、s4、k3):拿掉紀錄類副檔名白名單,改成「程式副檔名(`_NODEHOME_CODE_EXTS`)或模式不是 100644 就停」,兩條指令補範圍與路徑規格。
- 己組(耐久與離開碼,b7、s6、g5、c3、g4、k5):刪原檔前對 `<p>.xz` 與資料夾 fsync;補齊 rc1 情形(讀原檔、壓縮例外、fsync、刪原檔);多檔總碼改成有 rc1 就回 1。
- 庚組(讀側細節,c2、g7、b4、b5、b2、s5、g6、c6、a6、g8):抽快照純讀,`_prov_read` 與回放都叫它;第二欄只在壓縮檔存在但讀不到時放 `.xz`;lexists 與壓縮檔讀取同一個 try;資安席一步當場解碼、不跨列保留;回放 rows 解不出與非快照路徑的走法寫明。
- 辛組(歸檔判定檔,b3、a6 後半):寫明歸檔判定檔不保證可回放、每週回放只掃現行判定檔,不加機制。
- 壬組(文件與措辭,c5、b8、s3、k8、b6、s7、g10、g11、k6、k7、a3、a4、a5):秘密掃描那句改成照實;回退腳本可重入並帶兩道上限、`.gitignore` 補 `*.restore-tmp`;RETIRE-IF ② 改用 `git log --diff-filter=A`、REVISIT 改 2027-06-11;資安席一步擋下訊息列進範圍 6;seat-check 補進現況;相容段照實際判法補反向情形;指令形狀與登記三處、具名常數與提醒印法、兩種路徑檢查的理由各補一句。
- 放行 c4(消費專案的忽略行沒有 `*.tmp-wlf`):只有被強制砍掉才會留下、`git status` 看得到、記帳大檔提醒會唸;改安裝流程不在這次範圍;補一行 REVISIT。
- 條款由 17 條改成 19 條:新增 S18、S19;S1、S3、S4、S5、S8、S10、S11、S12、S13、S16、S17 改寫。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 存壓縮檔、驗解壓後內容的指紋(帳格式不變) | Debian 套件庫格式:索引壓縮時,未壓縮內容的指紋也必須列出;git 物件庫同樣先算內容雜湊再壓縮存放 | https://wiki.debian.org/DebianRepository/Format ;https://git-scm.com/book/en/v2/Git-Internals-Git-Objects |
| 用 xz(標準庫 lzma)、固定 preset 6 | 工具鏈零依賴、lzma 是標準庫;實測壓縮比遠勝 gzip;preset 6 解碼約 9 MiB,落在記憶體上限內 | 實測 2026-12-11:主線 61,025,471 位元組快照用 lzma preset 6 壓成 2,010,880 位元組、6.6 秒,解壓 0.17 秒、sha256 相同;另一條分支 124 MB 那份 preset 6 剩 2.17 MB、gzip 剩 38 MB(編排者轉述);xz 手冊預設等級表(https://manpages.debian.org/unstable/xz-utils/xz.1.en.html) |
| 解壓串流、輸出上限 512 MiB、只收 xz 容器、不准多餘資料 | 官方文件:max_length 限制每次輸出、FORMAT_XZ 只收 xz 容器、多餘資料在 unused_data;實測炸彈比例約 6,900 倍 | https://docs.python.org/3/library/lzma.html ;實測 2026-12-11:1 GiB 全零用 lzma preset 6 壓成 156,316 位元組;r1 邊界席實測補零、雙串流、.lzma 改名 |
| 解碼記憶體上限 64 MiB(memlimit) | 解碼器照檔頭宣告的字典配置記憶體、輸出上限管不到;xz 手冊:解碼記憶體由字典大小決定、記憶體上限預設關閉;官方文件:memlimit 超過丟 LZMAError | https://docs.python.org/3/library/lzma.html ;https://manpages.debian.org/unstable/xz-utils/xz.1.en.html ;編排者重現 2026-12-11:宣告 256 MiB 字典的 64 位元組檔尖峰 256.07 MiB,memlimit 64 MiB 時丟「Memory usage limit exceeded」;preset 9 在 64 MiB 下被拒;r2 甲組 |
| lzma 函式內才匯入 | 標準庫 lzma 依賴編譯時的 liblzma,自編 Python 可能沒有 | https://docs.python.org/3/library/lzma.html |
| 只有快照鍵後援、原檔存在就只讀原檔;快照純讀給 `_prov_read` 與回放共用 | 現有未壓縮卷證行為零變化;報告與收貨紀錄的讀者太多,r1 四席各找到不同漏網入口;回放的 files 只有路徑與指紋、沒有帳列,共用讀法要只吃路徑與指紋 | [[Systems/loop-convergence-recording]](留痕重驗與處置閘的家);r1 收貨〈發現與處置〉甲組;r2 收貨庚組 |
| 壓縮指令只收舊輪快照(另拒現行判定檔判定輪的快照) | 讀舊輪快照的只有資安席一步、凍結閉包與回放(seat-check 只降級提示);最新一輪還有 `--spec` 與同輪記帳在讀;回放用 golden 帳列重跑處置閘時會直接讀 golden 判定輪的快照,拒壓它就不必給那幾處加後援 | [[Systems/loop-convergence-recording]];r1 收貨〈先查世界〉甲組 |
| 凍結判定記壓縮檔的 blob | 凍結前置原本就要求「卷證已提交且與 HEAD 一致」,blob 必須是版本庫裡真的那支檔 | [[Projects/改制回測_計劃]] |
| 記憶體驗過再用既有原子寫入、fsync 檔與資料夾、寫完從磁碟再驗 | 本 repo 既有的位元組原子寫入沒有「寫暫存後、換上位前」的插入點、也沒有 fsync;不另寫第二套,落盤寫在壓縮指令自己這一步;刪原檔前內容與名字都要落盤 | [[Systems/loop-convergence-recording]];做法單源是 scripts/lumos 的 _write_bytes_atomic;https://lwn.net/Articles/667807/ ;https://docs.python.org/3/library/os.html#os.fsync |
| 位置與符號連結判法重用 spec-freeze --out 那支;片段從它抽出的小輔助取,不對解析過的根做 relative_to | 既有「repo 根以下逐段 lstat、只收卷證資料夾」的判法,避免 macOS 暫存目錄這類 repo 外的連結誤擋;照字面接的路徑對解析過的根(`/var` 對 `/private/var`)算不出相對路徑 | [[Systems/loop-convergence-recording]];做法單源是 scripts/lumos 的 _spec_freeze_out_path、_repo_walk_lstat 與 _write_refusal_reason |
| 讀帳用 `_canary_ledger_scan`、分輪用 `_disposal_round_groups`、分輪錯誤與壞輪次整條拒絕 | 審查輪那一族讀帳已有共用讀法,篩法跟凍結端 `_loop_review_row` 相同,另回「輪次不是字串」的壞列;不另寫第四份讀帳迴圈 | [[Systems/loop-convergence-recording]];做法單源是 scripts/lumos 的 _canary_ledger_scan、_loop_review_row 與 _disposal_round_groups;r2 收貨丙組 |
| 判定檔讀法抽共用輔助、判不出判定輪就拒壓(fail-closed) | code-loop pass 讀判定檔已是同一組步驟(含 `limit=None`);「判定檔合法」只留一個定義,兩個指令才不會對同一份檔答不同;壓縮會刪原檔,判不出就不冒險 | [[Systems/pitfalls-code-loop]];做法單源是 scripts/lumos 的 _codeloop_pass_read_verdict、_repo_path_unsafe、_retro_read_bytes 與 _LOOP_ID_PATH_CHARS;r2 收貨乙組 |
| `.gitignore` 忽略 `*.tmp-wlf` 與 `*.restore-tmp` | 強制中斷時 Python 的清理管不到,殘檔不能被一般的 `git add` 帶進提交 | 既有先例:`.gitignore` 的 `governance/replay/*/.verdict*.tmp` |
| 記帳提醒門檻大於 50 MiB、只提醒、具名常數與印法照鄰居 | 代管平台超過 50 MiB 警告、超過 100 MiB 擋;記帳時壓縮尚不可能;同一支記帳的範圍行數提醒已有具名常數與 stderr 多行的印法 | https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github ;做法單源是 scripts/lumos 的 _CANARY_SCOPE_SOFT_CAP_LINES |
| 不用 Git LFS | LFS 的檔不在版本庫物件裡,凍結判定記 HEAD blob 的前提不成立 | https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github |
| 凍結指令與修補差異指令排除整個卷證資料夾 | 巢狀來源跨迴圈;卷證已被歸類為紀錄不是碼;修補差異照範本第 5 步逐檔列 archive_only | 實測 2026-12-11:主線 code-test-quality-native-push 的 r3 快照有 569 段差異落在卷證資料夾、來自五個以上迴圈;這個 repo 最近 30 個提交排除前 2,653 支檔、排除後 392 支;[[Systems/pitfalls-code-loop]];lumos-design-loop templates.md §3.1 |
| 排除寫法用路徑規格的 top 與 exclude | 從子資料夾執行也排得對 | 實測 2026-12-11:在 scripts 子資料夾執行 `git diff --name-only <base>..HEAD -- ':/' ':(top,exclude)governance/review-reports/'`,卷證資料夾 0 筆 |
| 凍結前人工檢查用程式副檔名清單加檔案模式,不用紀錄類白名單 | 卷證裡合法副檔名很多(.bundle、.diff 等),白名單會擋正常卷證;既有程式檔判法是 `_NODEHOME_CODE_EXTS`;git 的檔案只有 100644、100755、120000 三種模式,子模組是 gitlink | 編排者核對 2026-12-11:這個工作樹已追蹤的卷證有 .bundle 20 支、.diff 4 支,另有 5 支 100755 的 `.sh.txt`;做法單源是 scripts/lumos 的 _NODEHOME_CODE_EXTS;https://git-scm.com/book/en/v2/Git-Internals-Git-Objects ;https://git-scm.com/docs/gitsubmodules |
| 壓縮排在收尾順序壓提交之前;重凍前先暫時提交、凍結都帶 `--note` | 壓提交或 rebase 會讓原本記的提交不再是祖先、留痕失效;凍結前置要求閉包每份檔已提交;已有判定檔時重凍沒帶 `--note` 會被擋 | lumos-code-loop SKILL.md〈收尾順序〉;[[Projects/代碼審收尾順序_計劃]];[[Projects/改制回測_計劃]] |
| 不准為搬檔開空轉輪、超過上限先過人裁 | 審過的紀錄要代表真的審過;跑滿上限的既有流程是 `cap-decision` 加跑滿回顧 | [[Projects/審查跑滿回顧_計劃]];r2 收貨丁組 |
