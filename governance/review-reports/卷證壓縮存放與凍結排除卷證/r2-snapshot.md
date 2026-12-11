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
- 最新一輪:執行壓縮指令那一刻,某個迴圈帳上最後出現的那一輪(讀帳用凍結端同一個篩法 `_loop_review_row`、篩掉規格閘留痕與結局帳,分輪照處置閘同一支 `_disposal_round_groups`;算法見〈做法〉「壓縮指令」)。
- 舊輪快照:帳上記成 snapshot_path、引用它的帳列全都不在最新一輪、而且不是那個迴圈現行判定檔(`governance/replay/<編號>/verdict.json`)判定輪引用的那份檔。
- 資安席:高風險代碼審必派、站攻擊者角度看改動的席,席名含「資安」;處置閘會驗它的報告與凍結 patch([[Projects/代碼審資安席_計劃]])。
- 巢狀快照:這一輪的快照包含前幾輪快照的整份內容。
- 原檔:帳上記的那個路徑 `<p>`;壓縮檔:同一資料夾下的 `<p>.xz`。
- 共用解壓:新增的一支函式,把一個 xz 串流解成位元組,有上限、只收 xz 容器;讀側後援與壓縮指令的驗證都只用它。

## 現況(以程式碼為準)

- 讀卷證的地方(r1 六席與編排者讀程式合起來的清單):
  - 經 `_prov_read` 的:`_prov_check`(處置閘留痕重驗判定輪全席、全輪 intake、資安席一步每筆資安席帳列)、`_report_reader`(逐條放行讀報告)、`_nogo_snapshot_rows`(輕量審的計劃副本)。
  - 直接讀檔的:`_disposal_security_step` 讀判定輪快照取檔名、對每筆過關的資安席帳列再讀一次它的快照取檔名;處置閘第四步引句核對讀判定輪載體的報告與快照;`_hash_chain_check` 對 `--spec` 算指紋(代碼審慣例 `--spec` 就是判定輪快照);`_severity_check_row` 讀報告;`_retro_has_dossier` 與 `_cap_retro_check` 看報告是不是檔;`_intake_dir_status` 用檔名樣式找收貨紀錄;`seat-check`、`report-normalize` 讀報告;`_codeloop_pass_spec_arg` 與 `loop next` 的「在審材料」看最後記的 `--spec` 在不在;`cmd_quote_check` 讀使用者給的路徑;`canary record` 寫側對 --report / --snapshot / --intake 算指紋。
  - 凍結與回放:`cmd_loop_replay` 凍結端把判定輪全席與 `_gated_seat_rows`(每一輪的資安席帳列)的報告與快照收進閉包,`_replay_git_blob` 要求 `HEAD:<p>` 存在且等於工作樹;回放端 `_sha256_file` 重算閉包每份檔,再用 golden 裡的帳列重跑一次處置閘。
- 會讀到「舊輪快照」的只有兩處:資安席一步(每一輪的資安席帳列,`_prov_check` 一次、取檔名再直接讀一次)、凍結閉包與回放(同樣來自 `_gated_seat_rows`)。回放用 golden 帳列重跑處置閘時,golden 的判定輪在凍結之後可能已經不是最新一輪;但判定輪的快照已由壓縮指令拒絕(見〈做法〉「壓縮指令」),所以這一處讀到的永遠是原檔,不需要後援。其他地方讀的都是判定輪(最新一輪)的檔、報告或收貨紀錄。
- 寫的那一端:`cmd_canary` 記帳時對 --report / --snapshot / --intake 算 sha256、擋空檔,沒有大小提醒。
- 技能文件(lumos-code-loop 的 SKILL.md 與 reference.md)教的凍結指令(各一處「凍結材料」)是整份 `git -c core.quotePath=false diff <merge-base>..HEAD -U10 > governance/review-reports/<編號>/rN-snapshot.patch`,沒有排除任何資料夾;reference.md 步驟 1 另有一條寫到 /tmp 的 `git diff -U10` 工作副本指令,不是卷證,不在這次範圍。lumos-design-loop 的 templates.md §3.1 第 2 步產 `rN-repair.patch` 的指令也是兩個提交之間的完整差異、不帶路徑規格,存進同一個卷證資料夾。
- 既有原子寫入 `_write_bytes_atomic`:暫存檔名 `<檔名>.<行程編號>-<8 位亂數>.tmp-wlf`、獨佔建、寫完直接 `os.replace`,任何 Python 例外都刪暫存檔;`.gitignore` 目前沒有這個樣式(只有 `governance/replay/*/.verdict*.tmp`)。
- 已查:scripts/lumos、圖譜、技能文件與過去迴圈都沒有壓縮存放、拆檔、大小上限或凍結時排除卷證的做法(乾淨代理查證,編排者轉述)。

## 範圍

1. 共用讀法:新增共用解壓(上限 512 MiB、只收 xz 容器、串流後不准有多餘資料、函式內才匯入 lzma);`_prov_read` 只在 key 是 snapshot_path、原檔不存在、`<p>.xz` 在時改讀共用解壓的結果,照舊用帳上 sha256 驗;回傳形狀不變。report_path、intake_path 不後援。[[Systems/loop-convergence-recording]]
2. 讀舊輪快照的入口:`_disposal_security_step` 對每筆過關的資安席帳列取檔名時,改用 `_prov_read` 已經讀到的那份位元組,不再直接讀檔;其餘入口逐個寫明不改的理由(見〈做法〉「讀側入口」)。[[Systems/loop-convergence-recording]]
3. 凍結判定與回放:凍結時閉包裡記成快照的檔原檔不在工作樹、壓縮檔在,就改對 `<p>.xz` 要求「已提交且與 HEAD 一致」,記的 git_blob 是壓縮檔的;verdict.json 的 files 鍵照舊用帳上路徑、sha256 照舊是解壓後內容的。回放重算閉包裡快照的指紋走同一條共用讀法。[[Systems/loop-convergence-recording]]
4. 壓縮指令 `lumos loop evidence-xz <檔> [<檔>…] [--repo <根>]`:只收舊輪快照(不在最新一輪、也不是現行判定檔判定輪引用的快照);逐項規則見〈做法〉「壓縮指令」。`.gitignore` 補 `*.tmp-wlf`。[[Systems/loop-convergence-recording]]
5. 記帳提醒:`canary record` 的 --report / --snapshot / --intake 檔大於 50 MiB 時照記帳,另印一段提醒。[[Systems/loop-convergence-recording]]
6. 技能文件:lumos-code-loop 的 SKILL.md 與 reference.md 兩處凍結指令、lumos-design-loop templates.md §3.1 第 2 步的修補差異指令,都改成排除整個 `governance/review-reports/`(寫法 `-- ':/' ':(top,exclude)governance/review-reports/'`),並寫明為什麼;SKILL.md 另寫一段「已經長大的舊輪快照怎麼壓、壓在收尾順序哪一步」。lumos-project-notes 的 commands/06 補新指令一行。[[Systems/pitfalls-code-loop]]

## 不做

- 不引入 Git LFS、不拆檔、不改審查帳格式(路徑照舊記原檔、指紋照舊是原內容的)。
- 不壓報告、收貨紀錄、最新一輪的快照、沒被帳記成快照的檔(理由見〈做法〉「範圍取捨」)。
- 不給 `_hash_chain_check` 的 `--spec`、`canary record` 寫側、引句核對、`cmd_quote_check`、`seat-check`、`report-normalize`、`_cap_retro_check`、`_retro_has_dossier`、`_intake_dir_status`、`_codeloop_pass_spec_arg`、`loop next` 加後援(各自理由見〈做法〉「讀側入口」)。
- 不回頭處理主線上已經推上去的舊大檔(61MB、72MB、101MB 那幾份);後續另開,見〈要人裁〉。
- 不在記帳時擋大檔(理由見〈做法〉「記帳提醒」那條)。
- 不做推送前「單檔超過 100 MiB 就擋」的閘;列在〈要人裁〉。
- 不讓 `canary record` 直接收 .xz 路徑(記帳一律記原檔)。
- 不另寫第二套原子寫入、不另寫解壓還原指令(回退用幾行標準庫程式,見〈回退〉)。
- 不改 `spec-freeze`(設計審的凍結是單篇計劃,不會巢狀)。

## 做法

PRIOR-ART:①「存壓縮檔、驗的是解壓後內容的指紋」是既有形狀:Debian 套件庫索引壓縮時也必須列出未壓縮內容的指紋,即使伺服器上沒有未壓縮的那份(https://wiki.debian.org/DebianRepository/Format);git 自己的物件庫也是內容先算雜湊、再用 zlib 壓縮存放,壓縮只是存放形式(https://git-scm.com/book/en/v2/Git-Internals-Git-Objects)。這次照同一個形狀,帳上的指紋本來就是原內容的,讀側解壓後驗。②壓縮格式用 Python 標準庫 lzma(xz):官方文件寫明 `LZMADecompressor.decompress` 的 max_length 可以限制每次吐出的位元組數(防解壓炸彈的寫法)、`format=FORMAT_XZ` 只收 xz 容器、串流結束後多出來的資料在 `unused_data`;xz 格式預設自帶 CRC64 檢查碼(https://docs.python.org/3/library/lzma.html)。工具鏈零依賴,不採 zstd、brotli 這兩種要另裝套件的格式。③單檔上限的依據是代管平台官方文件:超過 50 MiB 警告、超過 100 MiB 擋(https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github);同一頁建議的 Git LFS 會讓卷證不在版本庫物件裡,凍結判定的「HEAD 裡那份 blob」整套前提就不成立,所以不選。④凍結時排除卷證資料夾:本 repo 已經把 `governance/review-reports/` 列在「紀錄不是碼」的簿記資料夾(scripts/lumos 的 _BOOKKEEPING_DIRS,代碼審留痕豁免與 `pitfalls --diff` 都用它),排除它跟既有分類一致。⑤「讀者列不完就縮小會被壓的東西」沒有外部做法可查,是範圍裁量;依據是 r1 四席各自列出不同的漏網入口。借用既有形狀,不自建格式。
RETIRE-IF:①審查材料改成不存進版本庫(例如改存外部物件庫並由帳記外部指紋)時,整套讀側後援與壓縮指令拿掉;②連續 6 個月沒有任何一份卷證被壓(`git ls-files 'governance/review-reports/**/*.xz'` 沒有新增)、而且主線上沒有超過 50 MiB 的卷證,就拿掉記帳提醒;③凍結指令排除卷證之後,若有任何處置閘或資安席判定因為快照少了卷證而誤擋或漏擋(逃逸帳出現一筆),就回頭重議排除範圍。
REVISIT:2027-01-31 找一個真的壓過舊輪快照的迴圈,壓縮前後各跑一次處置閘與凍結判定,確認判定逐字相同,量一次解壓與整支處置閘的秒數寫回本篇〈實務隱患〉資源一條;到期還沒有任何迴圈壓過,就照 RETIRE-IF ② 評估整套要不要留

- 範圍取捨(為什麼要讀側後援、為什麼縮成舊輪快照就夠):
  - 不加讀側後援為什麼不夠:資安席一步與凍結閉包(`_gated_seat_rows`)要求「每一輪」資安席帳列的報告與快照都原樣在 HEAD 裡、指紋對帳上。另一條分支第 5 輪那份 123,776,112 位元組的快照就是資安席帳列記過的,帳只增不改,不能刪、不能換小檔,推又推不上去——除了「換一種存放形式、讀的時候還原」,沒有別的路。r1 通才席提的「開新一輪、用排除卷證的小快照當判定輪」不夠:新一輪只換掉判定輪,第 5 輪那筆資安席帳列照樣在閉包裡、照樣要求原檔。正確的用法是兩件一起做:開新一輪讓第 5 輪變成舊輪,再把第 5 輪的快照壓掉;已經有 verdict.json、而且它的判定輪就是第 5 輪時,中間多一步——先用 `lumos loop replay <編號> --freeze --spec <新一輪快照> --repo <根> --note "<為什麼重凍>"` 重凍到新的一輪,壓縮指令才會收第 5 輪的快照。
  - 縮成舊輪快照為什麼就夠:讀舊輪快照的只有資安席一步、凍結閉包與回放(見〈現況〉),後援放在這幾處就蓋得住;其他讀卷證的地方讀的都是報告、收貨紀錄或最新一輪的檔,壓縮指令不收這些,它們就永遠讀到原檔。最新一輪不壓,是因為它就是 `--spec`、同輪其他席記帳、引句核對、印給人照貼的 `--spec` 還在讀的那份;而凍結指令排除卷證資料夾之後,新的快照不會再巢狀,最新一輪本來就不需要壓。報告不壓,是因為報告不巢狀、不會大到需要壓。
- 共用讀法(範圍 1):
  - 共用解壓吃一個二進位串流(磁碟檔或包記憶體位元組的 `io.BytesIO`),以 `LZMADecompressor(format=FORMAT_XZ)` 每次最多吐 1 MiB、輸入每次讀 64 KiB;累積到單一個 bytearray,總長一超過上限常數(512 MiB)就停、丟掉已累積的、回讀不到;剛好等於上限照常讀完。結束時要求解壓器走到串流結尾、`unused_data` 是空的、輸入也沒有剩;任何多餘資料(含 xz 規格允許的四位元組補零、第二個串流)、檔尾截斷、不是 xz 容器(例如舊式 .lzma 改名)、解壓器丟的錯誤,一律回讀不到、不丟例外。不收 xz 規格的補零與多串流,是因為壓縮指令自己產的檔一定是單一串流、沒有補零,更寬只多出不必要的情形。回傳 bytearray 本身(雜湊與解碼都收它),不轉 bytes,省一份拷貝。
  - lzma 在共用解壓函式裡才匯入;匯入失敗(少數自編的 Python 沒帶 liblzma)回讀不到,並在標準錯誤印一行「這個 Python 沒有 lzma 模組,讀不了壓縮卷證」。檔頭不匯入,所以缺 lzma 的環境裡其他指令照常跑。
  - `_prov_read` 的判斷順序固定:key 不是 snapshot_path 就跟現在一模一樣;是 snapshot_path 時先看原檔「存不存在」(`os.path.lexists`,不存在才算;權限不足、是資料夾、斷掉的符號連結這類「在但讀不了」照舊回讀不到,不退到壓縮檔);原檔在就只讀原檔、壓縮檔一律不看。這樣現有所有沒壓過的卷證行為一個位元組都不變,同時存在時也不必判「兩份不一致怎麼算」。
  - 回傳形狀不變(既有測試整組比對 `("ok", 路徑, 位元組)`):ok 與 mismatch 時第二欄照舊是帳上路徑;只有「原檔不在、壓縮檔讀不到」那種讀不到,第二欄改放 `<p>.xz` 的路徑——各入口印「讀不到(路徑)」時就自然講得出是壓縮檔讀不到,不加欄、不改簽名。
- 讀側入口(範圍 2)逐個:
  - 改:`_disposal_security_step` 對每筆資安席帳列,原本 `_prov_check` 讀一次驗指紋、過關後再直接讀一次取檔名;改成快照那一鍵用 `_prov_read`、留下位元組,取檔名用這一份,不再直接讀檔。這是唯一一處會讀到舊輪快照、又沒經過 `_prov_read` 的地方;改了之後每筆少讀一次。
  - 不改,但自動有後援:`_prov_check` 的快照鍵(資安席一步的驗指紋、留痕重驗)與 `_nogo_snapshot_rows` 都經 `_prov_read`。輕量審的帳列不帶輪次,壓縮指令不收(見「壓縮指令」),所以 `_nogo_snapshot_rows` 實際上不會遇到壓縮檔。
  - 不改,因為讀的是判定輪(最新一輪)的快照、壓縮指令不收:資安席一步讀判定輪快照取檔名、處置閘第四步引句核對、`_hash_chain_check` 對 `--spec` 算指紋、`_codeloop_pass_spec_arg` 印給人照貼的 `--spec`、`canary record` 同輪其他席記帳。回放用 golden 帳列重跑時,golden 的判定輪可能已經不是最新一輪——壓縮指令另外拒絕「現行 verdict.json 的判定輪」用到的快照(見「壓縮指令」),所以這幾處在回放時也讀不到壓縮檔。
  - 不改,因為讀的是報告或收貨紀錄、壓縮指令不收:`_severity_check_row`、`_report_reader`、`_retro_has_dossier`、`_cap_retro_check`、`_intake_dir_status`、`seat-check`、`report-normalize`、`_prov_check` 的報告與 intake 鍵。
  - `--spec` 指到舊輪快照(有人對舊輪問閘,或把舊輪快照當 `--spec` 給凍結):不後援,照舊印「--spec 指的文件讀不到」、rc2。這本來就是給錯檔——沒壓之前同一條指令也會因為指紋不是最新一輪的而判「spec 於審計後被改動」擋下;擋的方向不變,只是訊息不同。以不擴大入口為優先。
  - `loop next` 的「在審材料」:取帳上最後一筆有 spec_path 的帳列;最新一輪的帳列都帶 `--spec` 時它就是最新一輪的快照、不會被壓。只有最新一輪的帳列全沒帶 `--spec`、而前一輪帶了的少見情形,會對已壓的舊輪快照印「這個檔案現在不在了」;這只是顯示、不擋任何東西,不改。
  - 手動 `lumos quote-check` 指到已壓的舊輪快照:照舊讀不到;要比對舊輪就先照〈回退〉的指令解回一份。補記舊輪帳列(例如資安席名寫錯、處置閘訊息要你用正確席名「補記一筆」)時,`canary record` 寫側同樣讀不到已壓的快照,要先解回、記完再壓。
- 凍結判定(範圍 3):`_replay_git_blob` 多一層——呼叫端告訴它這個路徑是不是帳上的快照;是快照、工作樹的原檔不存在、壓縮檔存在,就拿 `<p>.xz` 去問 `HEAD:` 與 `hash-object`;錯誤訊息講出問的是壓縮檔。原檔已經在 HEAD 但工作樹刪掉、也沒有壓縮檔,照舊「讀不到」。回放的完整性檢查從 golden 帳列取出哪些路徑是快照,只對它們走 `_prov_read` 的同一條讀法(原檔優先、不存在才解壓);報告照舊 `_sha256_file`。凍結之後才壓縮的迴圈:解壓內容指紋對得上就不紅;這種情形被壓的只可能是凍結當時不是判定輪的那些輪(壓縮指令拒絕現行判定檔判定輪的快照);golden 裡記的 git_blob 是當時原檔的,只供回復參考、不參與判定(現在的回放本來就只用它印訊息)。
- 壓縮指令(範圍 4),逐項:
  - 位置與連結:路徑照字面接上執行目錄,用 `spec-freeze --out` 同一支 `_spec_freeze_out_path` 判位置——找出解析後等於 repo 根的那一段,它底下要以 `governance/review-reports/` 開頭、不准有 `.git` 段,repo 根以下每一段用 `_repo_walk_lstat` 逐段 lstat、不准是符號連結;repo 根以上的段(例如 macOS 暫存目錄本身是連結)不查。輸入路徑本身以 `.xz` 結尾的一律拒絕。
  - 相對 repo 根的路徑片段怎麼取:不對 resolve 過的根做 `relative_to`(macOS 上 `/var` 與 `/private/var` 字面不同,照字面接的路徑對解析過的根會算不出來)。照 `_spec_freeze_out_path` 內部同一段邏輯取片段:照字面接成絕對路徑、`os.path.normpath` 後按分隔字元切開,找出第一個「`os.path.realpath` 等於 `os.path.realpath(根)`」的前綴,它之後的那幾段就是片段。最小改法:把 `_spec_freeze_out_path` 開頭這段抽成一支小輔助(吃根、執行目錄、路徑,回切開的各段與根那段的位置),`_spec_freeze_out_path` 改呼叫它、自己的參數與回傳一個字都不動,既有呼叫端不用改;壓縮指令也呼叫這支輔助取片段,再自己判卷證資料夾開頭、`.git` 段與逐段 lstat(判法跟 `_spec_freeze_out_path` 同一組常數與 `_repo_walk_lstat`)。
  - 帳上比對:上一條取到的片段用 `/` 接成相對路徑,跟帳上字串直接比(帳上路徑由 `_ledger_rel_path` 寫成 repo 根底下的相對路徑;帳上存成絕對路徑的,代表卷證在 repo 外,本來就不在收的範圍,一律判「沒被帳記成快照」)。根用 `--repo` 給的,沒給就 `_vault_repo_root`;帳檔照凍結判定同一份。
  - 只收舊輪快照:這條路徑要被至少一筆帳列記成 snapshot_path;任何一筆帳列把它記成 report_path 或 intake_path 就拒絕;引用它的帳列(四個路徑欄任一)全部要帶輪次,有不帶輪次的舊式帳列就拒絕(判不出哪一輪是最新的,保守拒絕);每個引用它的迴圈,最新一輪裡任何一筆帳列引用它就拒絕;那個迴圈現行判定檔的判定輪引用這條路徑,也拒絕(回放會直接讀判定輪的快照;要壓先重凍)。拒絕訊息講明是哪一條、為什麼。
  - 怎麼算最新一輪:讀帳照凍結端 `cmd_loop_replay` 的讀法,每一列先過 `_loop_review_row(列, 編號)`(這個迴圈的列、而且不是規格閘留痕、不是結局帳)才留下,再丟給 `_disposal_round_groups`;它照帳上第一次出現的順序分輪,最後一組就是最新一輪。不先篩的話,帳尾一筆不帶輪次的規格閘留痕會自成一組、變成「最新一輪」,真正的最新一輪就被誤當成舊輪壓掉。`_disposal_round_groups` 回錯誤(輪次用了工具保留的 `__` 字首、同一輪被別的輪隔開後又出現)時,整條路徑拒絕、rc2。帳上輪次欄不是字串的列(帳的格式允許整數,而 `_disposal_round_groups` 對它呼叫字串方法會丟例外)也在分輪前拒絕、rc2。
  - 怎麼認判定輪:迴圈編號含 `_LOOP_ID_PATH_CHARS` 的任何一個(`/`、`\`、`..`)就拒絕、rc2(判定檔目錄以編號命名,凍結端同一條規則)。判定檔是 repo 根下的 `governance/replay/<編號>/verdict.json`,讀法照 `_codeloop_pass_read_verdict` 的 fail-closed 步驟:先用 `_repo_path_unsafe(根, 那條相對路徑)` 判(從 repo 根往下逐層不准是符號連結、含判定檔本身,解析後要在 repo 內;它丟 OSError 或 ValueError 也當不安全);再用 `os.path.lexists` 判存不存在;存在就用 `_retro_read_bytes` 讀、UTF-8 解碼後 `json.loads`。不直接呼叫 `_codeloop_pass_read_verdict`,因為它的擋下訊息是給 code-loop pass 印的、不檢查 rows。判定輪是頂層 `round`(凍結端寫的是判定輪編號,非空字串);判定輪的帳列是頂層 `rows`(凍結當下這個迴圈審查列的原文字串清單,每一個元素是一行 JSON 文字)逐一 `json.loads` 後 `round` 等於判定輪的那幾列,四個路徑欄任一等於這條路徑就算引用。結果分三種:判定檔不存在——照常,只靠「不在最新一輪」那條;路徑不安全、讀不到、解碼或解析失敗、頂層不是物件、`round` 不是非空字串、`rows` 不是字串清單、任一列解析不出物件——一律拒絕、rc2、不壓(判不出判定輪就不冒險);讀得懂——照上面規則判。
  - 指紋與上限:原檔大小超過 512 MiB 就拒絕(壓了也讀不回);原檔現在的 sha256 要等於每筆引用它的帳列記的 snapshot_sha256,不然拒絕(壓一份已被改過的檔沒有意義,也會讓讀側永遠判不符)。這兩項只在原檔存在時做(見下一條的順序)。
  - 檢查順序:前面幾條(`.xz` 結尾、位置與片段、帳上比對、只收舊輪快照、判定輪、lzma 匯入)跟原檔在不在無關,先做完;接著用 `os.path.lexists` 分別判原檔 `<p>` 與 `<p>.xz` 在不在(斷掉的符號連結算「在」,交給下一步擋),再走三條路之一。不存在的檔不算指紋、不量大小、不過 `_write_refusal_reason`。`_write_refusal_reason` 丟 WriteBlocked(lstat 本身出錯)時拒絕、rc2。
    - 原檔在:原檔過 `_write_refusal_reason`(不是符號連結、是一般檔、沒有多重硬連結),不過就拒絕;`<p>.xz` 也在的話它也過一次。量原檔大小、超過上限拒絕;算原檔 sha256、跟帳上不等拒絕。`<p>.xz` 不在:走「寫入順序」。`<p>.xz` 已在:用共用解壓讀它,讀得到而且指紋等於帳上,就跳過寫入、只刪原檔(上一次在刪原檔前中斷);讀不到或不等,拒絕、兩份都不動。
    - 原檔不在、只剩 `<p>.xz`:`<p>.xz` 過 `_write_refusal_reason`,不過就拒絕;用共用解壓讀,讀得到而且指紋等於帳上,rc0、印「已壓過」、不動任何檔;讀不到或不等,拒絕、不動任何檔。
    - 兩個都不在:拒絕。
  - 寫入順序:在記憶體用 lzma 壓好(xz 容器、等級 6、CRC64)→ 用共用解壓把記憶體裡的壓縮位元組解回、指紋要等於帳上,不符就停、什麼都沒寫、rc1 → 呼叫既有的 `_write_bytes_atomic` 寫 `<p>.xz`,丟 OSError 就停(暫存檔由它自己刪)、原檔不動、rc1 → 從磁碟用共用解壓再讀一次 `<p>.xz`、指紋要等於帳上,不符就刪掉剛寫的 `<p>.xz`、原檔不動、rc1 → 兩次都過才刪原檔。不另寫第二套原子寫入。
  - 離開碼(每一種情形只有一個值):全部成功或已壓過 rc0;動手之後出錯的一律 rc1——記憶體內驗證失敗、寫檔時 OSError、寫完從磁碟讀回驗不過;所有「拒絕、沒動手」的一律 rc2——上面各條的拒絕、判定檔判不出、`_write_refusal_reason` 丟 WriteBlocked、lzma 匯入失敗(印同一句缺 lzma 的提示)、用法錯。多個檔逐個處理、彼此不影響,總離開碼取最大。訊息裡的檔名與帳上字串一律過 `_out_clean`。
  - 中斷殘檔:`_write_bytes_atomic` 只管得到 Python 例外;被強制中斷(SIGKILL、斷電)時會留下 `<p>.xz.<行程編號>-<8 位亂數>.tmp-wlf`。`.gitignore` 補 `*.tmp-wlf`(這個副檔名只有 `_write_bytes_atomic` 會產,筆記寫入中斷留下的也一併忽略),不會被 `git add governance` 帶進提交;認得出來的方式就是這個檔名樣式,確認沒有程序開著它(`lsof`)之後用字面絕對路徑刪。指令不自動刪(分不出是不是別的程序正在寫)。
- 記帳提醒(範圍 5):門檻是大於 50 MiB(`> 50 * 1024 * 1024`),跟代管平台「超過 50 MiB 警告」同一條線;剛好 50 MiB 不印。只提醒、不擋。取捨:記帳記的是原檔指紋,壓縮一定在記帳之後才做,所以記帳時擋等於「這份合法的檔永遠記不進帳」;真正會出事的是推送,而推送那一刻平台自己會擋,工具多擋一次只是提早告訴你,不防任何新的錯。提醒寫在記帳成功訊息之後、走標準錯誤輸出,不改離開碼。內容:這份檔多大、代管平台 100 MiB 擋推送;是 --snapshot 的,說明「這一輪的快照現在不能壓,下一輪改用排除卷證資料夾的凍結指令,開出下一輪之後才能用 `lumos loop evidence-xz <路徑>` 壓,壓的時機照技能文件〈收尾順序〉那段」;是 --report 或 --intake 的,說明「報告與收貨紀錄不收壓縮,這麼大多半是貼錯檔」。
- 技能文件(範圍 6):
  - 排除整個 `governance/review-reports/`,不是只排除「這個迴圈底下的 .patch」——實測主線上那份 61MB 快照裡有 569 段差異落在卷證資料夾,來自至少五個不同迴圈的資料夾(同一條分支上的實驗與別的審查),只排這個迴圈的 .patch 擋不住;主線上 101MB 那份是 .bundle 不是 .patch。排除的寫法用 git 路徑規格的 top 與 exclude 兩個標記,在子資料夾裡執行也排得對。卷證是紀錄不是碼,不必送審;資安席一步拿的是「判定輪快照」與「資安席快照」的檔名交集,兩邊用同一條指令產生,排除是一致的。
  - 凍結前多一步:先跑 `git diff --name-only --diff-filter=d <merge-base>..HEAD -- ':(top)governance/review-reports/'` 與 `git diff --summary` 看卷證資料夾裡這次多了什麼;有帶執行位元的檔、或副檔名不是紀錄類(.md、.json、.jsonl、.patch、.xz、.txt、.log)的檔,它就是碼不是紀錄——停下,把它搬出卷證資料夾再凍。
  - 修補差異 `rN-repair.patch`(templates.md §3.1 第 2 步):同樣在 `--` 後面加排除;第 5 步「純歷史卷證可歸檔不重讀,但要在 binding 逐檔列 archive_only 及理由;不能只按目錄前綴排除,更不能把卷證目錄中的可執行檔當紀錄」這句照舊成立,兩者的關係寫明:這次排除的是「審材差異裡的歷史卷證」,目的是不讓差異把前幾輪卷證整份包進去,不是把東西歸類成紀錄而免審;所以被排除的每支檔仍照第 5 步逐檔列進 binding 的 archive_only(清單用上面那條 `--name-only` 指令取),卷證資料夾裡出現可執行檔或非紀錄類的檔時,那支檔不排除、照第 5 步列進必讀材料(用第二條只指那支檔的 diff 補進材料)。代碼審的凍結快照沒有 binding,靠上一條「凍結前多一步」把關;要不要做成機械檢查列在〈要人裁〉。
  - 壓縮那一段寫在 SKILL.md〈收尾順序〉旁:只有已經長大的進行中迴圈才需要;順序是「最後一輪記完帳(之前那幾輪才是舊輪)→ 已有 verdict.json、而且它的判定輪就是要壓的那一輪時,先 `lumos loop replay <編號> --freeze --spec <最後一輪快照> --repo <根> --note "<為什麼重凍>"` 重凍到最後一輪(沒有判定檔、或判定輪不是要壓的那一輪就跳過這步)→ `lumos loop evidence-xz` 壓舊輪快照 → 收尾順序第 3 步壓提交(把含原檔的本機暫時提交壓掉,不然歷史裡那個大 blob 照樣會被推)→ 第 4 步表態 → 第 6 步凍結判定與 code-loop pass」;大檔已經進過本機暫時提交時一定要先壓縮、再壓提交、再表態與留痕。已經留痕之後才壓的,照〈收尾順序〉節尾「只要再壓提交、沒改檔,回第 3 步」的既有規則重跑表態與留痕(把本機提交壓成一個,原本記的提交就不再是祖先,留痕必定失效)。
- 估計改動:scripts/lumos 約 310 行(共用解壓約 45、`_prov_read` 與資安席一步約 20、凍結與回放約 30、壓縮指令約 170、從 `_spec_freeze_out_path` 抽出取片段的小輔助約 10、記帳提醒約 20、指令登記約 15),測試約 580 行(17 條條款),技能文件約 40 行,`.gitignore` 1 行。

## 條款

- [S1] 當帳上快照的原檔不存在、而同資料夾有內容正確的 `<p>.xz` 時,`_prov_read` 對快照鍵應判對得上,而且解壓後內容被改一個位元組時應判指紋不符 [test:t_evidence_xz_fallback_verifies_decompressed_sha] [scope:1]
- [S2] 當原檔與 `<p>.xz` 同時存在時,讀卷證應只讀原檔,壓縮檔內容壞掉或不同也不影響判定 [test:t_evidence_xz_raw_wins_when_both_exist] [scope:1]
- [S3] 當壓縮檔是解壓炸彈、檔尾被截斷、串流後面多接了資料(含四位元組補零與第二個串流)、或不是 xz 容器時,讀卷證應回讀不到而不丟例外,讀不到時第二欄是 `<p>.xz` 的路徑,而且把上限常數調小時用 tracemalloc 量的配置尖峰應低於上限加兩塊再加 1 MiB [test:t_evidence_xz_rejects_bomb_truncated_trailing] [scope:1]
- [S4] 當原檔存在但讀不了(是資料夾、沒有讀權限或是斷掉的符號連結)時,讀卷證應回讀不到,不應改讀壓縮檔 [test:t_evidence_xz_no_fallback_when_raw_unreadable] [scope:1]
- [S5] 當一個有資安席的兩輪代碼審迴圈把第一輪的快照壓成只剩 `.xz` 時,處置閘的輸出與離開碼應跟壓縮前逐字相同 [test:t_evidence_xz_disposal_same_verdict_as_raw] [scope:2]
- [S6] 當報告或收貨紀錄的原檔不存在、只剩 `<p>.xz` 時,讀卷證應照舊回讀不到,後援只認快照鍵 [test:t_evidence_xz_report_intake_no_fallback] [scope:1]
- [S7] 當凍結判定時閉包裡的舊輪快照只剩已提交的壓縮檔時,應凍結成功、files 的鍵是帳上路徑、sha256 是解壓後內容的、git_blob 是壓縮檔在 HEAD 的編號;壓縮檔未提交或與 HEAD 不一致時應擋下 [test:t_evidence_xz_replay_freeze_records_xz_blob] [scope:3]
- [S8] 當凍結之後才把舊輪快照壓縮時,回放應不報卷證被動,解壓內容被改時應報被動 [test:t_evidence_xz_replay_golden_after_compress] [scope:3]
- [S9] 當壓縮一份舊輪快照時,應產生 `<p>.xz`、解回指紋等於帳上、原檔被刪;原檔已不在時重跑應 rc0 並印已壓過而且不動任何檔;原檔還在而 `.xz` 已正確時重跑應只刪原檔 [test:t_evidence_xz_cmd_roundtrip_and_idempotent] [scope:4]
- [S10] 當指定的檔不在卷證資料夾、repo 根以下有符號連結、有多重硬連結、以 `.xz` 結尾、沒被記成快照、被記成報告或收貨紀錄、被最新一輪或不帶輪次的帳列引用、是現行判定檔的判定輪快照、判定檔判不出判定輪(是符號連結、解析失敗)、迴圈編號含路徑字元、超過解壓上限、指紋跟帳上不同、原檔在而已有的 `.xz` 解回指紋不等、原檔不在而 `.xz` 解回指紋不等、或原檔與 `.xz` 都不在時,壓縮指令應 rc2 而且不新增、不刪也不改任何檔 [test:t_evidence_xz_cmd_rejects_out_of_scope] [scope:4]
- [S11] 當記憶體裡的驗證不過、寫入丟 OSError、或寫完從磁碟讀回的指紋對不上時,壓縮指令應保留原檔、不留壓縮檔、不留暫存檔,而且離開碼是 1 [test:t_evidence_xz_cmd_keeps_raw_on_failure] [scope:4]
- [S12] 當記帳的報告、快照或收貨紀錄大於 50 MiB 時,記帳應照常寫入而且離開碼不變,並印出提醒;剛好 50 MiB 時不印 [test:t_canary_record_warns_large_evidence] [scope:5]
- [S13] 當讀技能文件的兩處代碼審凍結指令與修補差異指令時,三處都應帶排除 `governance/review-reports/` 的路徑規格,而且照凍結指令在含卷證提交的測試 repo 產出的快照不含卷證資料夾的檔 [test:t_code_loop_freeze_cmd_excludes_evidence_dir] [scope:6]
- [S14] 當壓縮檔解壓後剛好等於上限時,讀卷證應讀得到;比上限多一個位元組時應回讀不到 [test:t_evidence_xz_limit_boundary] [scope:1]
- [S15] 當執行環境匯入不了 lzma 時,讀側遇到只剩壓縮檔的快照應回讀不到並提示缺 lzma,壓縮指令應 rc2,其他指令照常執行 [test:t_evidence_xz_lzma_missing_unreadable] [scope:1]
- [S16] 當卷證資料夾裡留有原子寫入的暫存檔時,版控應忽略它 [test:t_evidence_xz_tmp_ignored_by_git] [scope:4]
- [S17] 當帳尾有一筆不帶輪次的規格閘留痕、或結局帳列時,壓縮指令算最新一輪應先篩掉它們,最新一輪的快照仍應被拒絕壓縮(rc2、不動任何檔);帳上輪次用了 `__` 字首或同一輪被隔開時應整條拒絕 rc2 [test:t_evidence_xz_cmd_latest_round_ignores_spec_gate_rows] [scope:4]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 假 repo 一筆帳列,快照原檔刪掉、旁邊放用 lzma 壓的正確 `.xz`;另一份把解壓後內容改一個位元組再壓 | 第一份判 ok;第二份判 mismatch | Debian 套件庫格式:壓縮索引也要列未壓縮內容的指紋,驗的是解壓後內容(https://wiki.debian.org/DebianRepository/Format) |
| S2 | 原檔內容正確、`.xz` 是隨便的位元組 | 判 ok,壓縮檔沒被開 | 設計:原檔在就只讀原檔,現有卷證行為零變化 |
| S3 | 1 GiB 全零壓成的 `.xz`;正確 `.xz` 砍掉最後 100 位元組;正確 `.xz` 後接垃圾;後接四個零位元組;兩個串流串接;舊式 .lzma 改名 `.xz`;另把上限常數調成 4 MiB、拿 64 MiB 全零的 `.xz` 用 tracemalloc 量(量的是 `tracemalloc.get_traced_memory()` 的尖峰,不量行程記憶體) | 六份都判 unreadable、不丟例外、第二欄是 `.xz` 路徑;調小上限那次 tracemalloc 尖峰低於 4 MiB 加兩塊(每塊 1 MiB)再加 1 MiB | 實測 2026-12-11:lzma preset 6 壓 1 GiB 全零得 156,316 位元組;r1 邊界席實測補零、雙串流、.lzma 的行為;Python 官方文件 max_length、FORMAT_XZ、unused_data(https://docs.python.org/3/library/lzma.html) |
| S4 | 原檔路徑是資料夾/無讀權限/斷掉的符號連結,旁邊各放正確 `.xz` | 三種都判 unreadable | 設計:只有「不存在」才退到壓縮檔 |
| S5 | 兩輪、定錨 high、第一輪有資安席的假代碼審迴圈(第二輪是判定輪),先跑處置閘存輸出;把第一輪快照壓成 `.xz`、刪原檔,重跑 | 兩次 `[disposal]` 各行與離開碼逐字相同 | 設計:讀法換了、判定不變 |
| S6 | 報告原檔刪掉、旁邊放正確 `.xz`;收貨紀錄同樣做 | 兩者都判 unreadable | 設計:後援只放在快照鍵,報告與收貨紀錄的讀者太多,壓縮指令不收 |
| S7 | 同 S5 的迴圈,第一輪快照壓縮後提交,跑 `loop replay --freeze`;另一份壓縮檔改動未提交 | 前者 rc0、files 鍵為原路徑、sha256 等於原內容、git_blob 等於 `git rev-parse HEAD:<p>.xz`;後者 rc2 擋 | 設計;既有凍結前置「卷證要已提交且與 HEAD 一致」的規則延伸到壓縮檔 |
| S8 | 兩輪的迴圈先凍結(原檔都在,判定輪是第二輪),再壓第一輪快照、刪原檔,跑回放;另把解壓內容改一字再壓 | 前者不報「凍結檔被動」;後者報 | 設計:回放驗的是內容指紋,存放形式換了不算被動;改壞內容照舊要紅 |
| S9 | 兩輪迴圈第一輪記過的 3 MB 文字快照;壓完再跑一次;另一份先放好正確 `.xz` 再跑 | 產生 `.xz`、解回指紋等於帳上、原檔消失;第二次 rc0、印已壓過、`.xz` 位元組不變;第三份只刪原檔 | 實測 2026-12-11:主線 61,025,471 位元組的快照壓成 2,010,880 位元組、6.6 秒,解壓 0.17 秒、sha256 相同 |
| S10 | 卷證資料夾外的檔;資料夾內經符號連結的檔;`x.patch.xz`;沒被帳記過的檔;被記成報告的檔;被記成收貨紀錄的檔;最新一輪引用的快照;不帶輪次帳列的快照;現行 verdict.json 判定輪的快照;verdict.json 是符號連結;verdict.json 內容不是合法 JSON;迴圈編號含 `/` 的帳列引用的快照;上限常數調小後超過上限的檔;帳上記過但內容已改的檔;有第二個硬連結的舊輪快照;原檔在、旁邊已有解回指紋不等的 `.xz`;原檔不在、`.xz` 解回指紋不等;原檔與 `.xz` 都不在(帳上記過的路徑) | 每一種都 rc2、資料夾內沒有新增或刪除任何檔、原檔與已有的 `.xz` 位元組不變 | 設計:只收讀側會後援、而且壓了讀得回來的檔;判不出判定輪、硬連結這類情形保守拒絕 |
| S11 | 注入記憶體驗證失敗;注入 `_write_bytes_atomic` 丟 OSError;注入「寫完從磁碟讀回」的指紋不符 | 三種都原檔在、沒有 `.xz`、沒有 `*.tmp-wlf`;三種都 rc1 | 設計;沿用既有原子寫入的「失敗刪暫存檔」,第三種由指令自己刪剛寫的 `.xz` |
| S12 | 50 MiB 整與 50 MiB 加 1 位元組的報告各記一次 | 前者不印、後者印提醒;兩次都寫進帳、離開碼相同 | 代管平台文件:超過 50 MiB 警告、超過 100 MiB 擋(https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github) |
| S13 | 測試 repo:主線一個提交;分支提交一支程式檔與一份卷證快照,再照技能文件的凍結指令(從子資料夾執行)產快照;另讀 templates.md §3.1 第 2 步那行 | 新快照只有那支程式檔的差異段;修補差異那行帶同一組排除 | 實測 2026-12-11:這個 repo 最近 30 個提交,不排除時 2,653 支檔、約 120 萬行新增;排除卷證資料夾後 392 支檔、約 5.6 萬行,排除後的檔名清單裡卷證資料夾 0 筆 |
| S14 | 上限常數調成 1 MiB;內容剛好 1 MiB 與 1 MiB 加 1 位元組的兩份 `.xz` | 前者 ok、後者 unreadable | r1 邊界席縮小版實測:剛好等於上限能讀完、加一判超限 |
| S15 | 讓 `import lzma` 失敗(把 sys.modules 裡的 lzma 設成 None),對只剩 `.xz` 的快照跑留痕;跑壓縮指令;跑 `lumos --help` | 第一個 unreadable 且標準錯誤有缺 lzma 提示;第二個 rc2;第三個 rc0 | Python 官方文件:lzma 依賴編譯時的 liblzma;設計:只在函式內匯入 |
| S16 | 在卷證資料夾放一支 `r1-snapshot.patch.xz.123-abcd1234.tmp-wlf`,跑 `git check-ignore` | 判被忽略 | 既有先例:`.gitignore` 已忽略凍結判定的 `.verdict*.tmp` |
| S17 | 兩輪迴圈(第二輪是最新一輪),帳尾再補一筆同編號、不帶輪次的規格閘留痕(kind 是 spec-gate)與一筆結局帳列,對第二輪快照跑壓縮;另一份帳把某一輪的輪次改成 `__x`;再一份讓第一輪的列在第二輪之後又出現一筆 | 第一份 rc2、訊息講「最新一輪引用」、不動任何檔;後兩份 rc2、訊息講帳的輪次有問題 | 設計:讀帳篩法照凍結端 `_loop_review_row`,分輪錯誤照 `_disposal_round_groups` 的擋下 |

## 實務隱患

- 已排除:金流:只動審查卷證的存放與讀法,不碰付款
- 已排除:對外送出:不連網路、不呼叫外部服務;只多讀寫本機檔與 git
- 不可逆:壓縮指令會刪原檔。保護:只收舊輪快照;原檔超過解壓上限就不壓(壓了讀不回);記憶體驗一次、寫完從磁碟再驗一次,兩次指紋都等於帳上才刪;刪之後原內容可由壓縮檔無損解回(〈回退〉那幾行),原檔若已提交過也能從版控歷史取回。
- 守衛面:處置閘與凍結判定是會擋人的閘,這次換了它們讀舊輪快照的方式。風險是後援讓「該判讀不到的」變成判得過——對策是只有快照鍵後援(S6)、原檔存在時完全不後援(S2、S4),壓縮檔解壓後照樣用帳上指紋驗(S1),截斷、炸彈、多接資料、非 xz 容器一律判讀不到(S3),整個迴圈壓縮前後判定逐字相同(S5)。誤擋的逃生口:讀側判壓縮檔讀不到時,照〈回退〉把 `.xz` 解回原檔就回到現在的行為;這次沒有新增任何可以跳過閘的旗標,也就沒有新的繞過路徑要留痕。壓縮指令本身不是閘,刪原檔前的指紋比對就是它的留痕(指紋本來就在帳上)。
- 資安:①解壓炸彈:156 KB 的 `.xz` 可以解成 1 GiB,所以解壓有 512 MiB 上限而且串流判斷(S3、S14)。②壓縮檔是二進位,文字型的秘密掃描看不到內容;秘密掃描本來就排除卷證資料夾,卷證快照裡的程式差異也在分支的程式碼裡被掃過,壓縮檔只是同一份內容的副本。依工具鏈威脅模型(單人、不防 AI 刻意偽造)不另加掃描,列在〈要人裁〉。③壓縮指令只收 repo 內卷證資料夾、repo 根以下不跟符號連結(S10)。④`.xz` 本身是符號連結時讀側照讀,內容仍要過帳上指紋,沒有新的洩漏面。
- 併發(不適用):壓縮指令一次一個行程處理指定檔;暫存檔名帶行程編號與亂數、獨佔建,兩個行程同時壓同一檔時後到的那個看到 `.xz` 已在會走「指紋一樣就只刪原檔」那條路
- 資源:解壓上限 512 MiB 只擋炸彈,不是記憶體上限。讀側累積用單一 bytearray、不轉 bytes,超過上限立刻停並丟棄(S3 用調小的上限、以 tracemalloc 的配置尖峰驗「低於上限加兩塊再加 1 MiB」,不量行程記憶體)。合法的大快照之後還要解碼成文字取檔名,Python 字串只要含一個基本平面以外的字元就每字四位元組,最壞是位元組數的四倍:124 MB 那份位元組加文字最壞約 620 MB;這個解碼成本跟現在讀原檔一樣,不是新增的。壓縮指令一次讀進整份原檔、壓縮結果與解回驗證的那份,最壞約原檔兩倍多(上限內最大約 1.1 GiB),是一次性的手動指令。秒數:縮範圍後只有舊輪快照會被解壓,處置閘裡只有資安席一步會讀它——每筆引用壓縮快照的資安席帳列解壓一次(改成重用位元組後不再讀第二次);124 MB 那份單次約 0.3 到 0.4 秒(由 61 MB 實測 0.17 秒推估),一般迴圈只有一兩筆,處置閘多約 1 秒內;凍結跑兩趟處置閘、回放跑完整性檢查加一趟處置閘,各約兩倍。量級小,不做快取(快取要多一份失效規則,換來的不到一秒)。壓縮 124 MB 約 18 秒(編排者實測)。檔案釋放:解壓與壓縮都用 with 開檔,例外時關檔。
- 效能:處置閘與凍結判定不在熱路徑上(一次審查迴圈跑幾次);沒壓過的卷證多一次「原檔存不存在」的判斷,成本可忽略。推送前的閘若跑處置閘,最壞多約 1 秒(見資源)。
- 相容:①技能文件改了凍結指令後,進行中的迴圈前幾輪用舊指令、後幾輪用新指令。資安席一步比的是「判定輪快照的檔」是否被資安席看過;新指令的快照檔更少,只會讓「沒看過」更少,不會變多。引句核對若有席位引用快照裡的卷證文字,新快照找不到那句會判不錨定——卷證是紀錄不是碼,正常不該引;遇到時那一席不當載體。②舊版 lumos 讀新卷證:安裝版的 lumos 停在本機 main 不會自己更新,舊版只讀原檔,遇到只剩 `.xz` 的舊輪快照會判讀不到、處置閘擋下。升級順序:先把含這次實作的版本合進主線、各機器跑安裝(或在工作樹用 `python3.14 scripts/lumos`),再壓任何卷證;CI 與推送前的閘用 repo 內那支 scripts/lumos,不受安裝版影響。③新版讀舊卷證:沒有 `.xz` 時行為一個位元組不變。
- 推送:壓縮之前的本機提交裡如果已經有大原檔,只壓工作樹不夠,歷史裡那個 blob 照樣會被推;技能文件寫明壓縮排在〈收尾順序〉第 3 步壓提交之前(見〈做法〉技能文件第四點)。

## 回退

還原實作提交即回到只讀原檔;帳格式沒變,沒有資料要搬。已經被壓縮的卷證在回退後會被讀側判「讀不到」,回退前要先把它們逐檔解回原檔。解回不另做工具入口,用下面幾行標準庫程式:先解到暫存檔、驗指紋等於帳上、原檔不存在才換上位;任何一步不符就停、不動原位置。

```
python3 - '<p>.xz' '<帳上 snapshot_sha256>' <<'EOF'
import hashlib, lzma, os, sys
src, want = sys.argv[1], sys.argv[2]
dst = src[:-3]
assert src.endswith(".xz") and not os.path.lexists(dst), "原檔位置已有東西,先確認"
d = lzma.LZMADecompressor(format=lzma.FORMAT_XZ)
with open(src, "rb") as f:
    data = d.decompress(f.read())
assert d.eof and not d.unused_data, "壓縮檔不完整或後面多接資料"
assert hashlib.sha256(data).hexdigest() == want, "解回內容的指紋跟帳上不同"
tmp = dst + ".restore-tmp"
with open(tmp, "xb") as f:
    f.write(data)
os.replace(tmp, dst)
EOF
```

這段跟讀側用同一種判法(只收 xz 容器、要走到串流結尾、不准多餘資料),不用 `lzma.open(...).read()`——那個寫法對檔尾垃圾靜默忽略、會把多個串流接起來,比讀側寬。確認原檔回來、指紋對上之後,再用字面絕對路徑刪 `.xz`。技能文件的排除指令可以單獨保留,它不依賴讀側後援。

## 要人裁

- 異議一(已寫進範圍 6):凍結時排除整個 `governance/review-reports/`,而不是只排除「這個迴圈資料夾底下的 .patch」。理由是實測巢狀來源跨迴圈、也有 .bundle。代價是同一條分支上別的迴圈的卷證(實驗紀錄等)也不再送審。起草者自定,待使用者複核。
- 跟設計審範本的關係:templates.md §3.1 第 5 步說「不能只按目錄前綴排除,更不能把卷證目錄中的可執行檔當紀錄」。修補差異那邊照舊逐檔列 archive_only,碰到可執行檔就不排除;代碼審的凍結快照沒有 binding,只靠技能文件裡「凍結前先列卷證資料夾的新檔、有可執行或非紀錄類就停」那一步,是人工步驟。要不要做成機械檢查(例如 `pitfalls --diff` 對卷證資料夾裡的可執行檔示警),待使用者裁。
- 壓縮範圍(r1 收貨定案,編排者方向):只收舊輪快照,而且現行判定檔判定輪引用的快照也不收(要壓先重凍到新的一輪)。代價是主線上那幾份沒記帳的大檔(materials 資料夾裡的整條分支差異、.bundle)、報告、最新一輪的快照,這支指令都不收;補記舊輪帳列或手動 quote-check 舊輪快照時要先解回。
- 解壓上限 512 MiB:現在最大的真實卷證約 124 MB,取約四倍;再大的檔本來就不該存進版本庫。也可以用 256 MiB(兩倍)或 1 GiB。
- 記帳提醒門檻大於 50 MiB、只提醒不擋(取捨在〈做法〉)。另一個選項是推送前對這次要推的新 blob 檢查,超過 100 MiB 就擋並印壓縮指令——平台本來就會拒,工具擋只是在整套推送前檢查跑完之前就講清楚,省幾分鐘;這次沒放進範圍。
- 主線上已經推上去的 61MB、72MB、101MB 舊檔:不在這次;可另開一案評估要不要壓(其中有沒記帳的,要先決定讀側怎麼後援)。
- 壓縮檔對秘密掃描不透明:目前判定不另處理(理由見〈實務隱患〉資安②);若之後推送前的秘密掃描要求涵蓋卷證,再加「掃描前解壓」。
- 這份計劃的方向(讀側後援、壓縮指令、凍結排除、不做 LFS 與拆檔)來自編排者會談轉述(2026-12-11),r1 收貨的縮範圍也是編排者定的,待使用者複核。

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

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 存壓縮檔、驗解壓後內容的指紋(帳格式不變) | Debian 套件庫格式:索引壓縮時,未壓縮內容的指紋也必須列出;git 物件庫同樣先算內容雜湊再壓縮存放 | https://wiki.debian.org/DebianRepository/Format ;https://git-scm.com/book/en/v2/Git-Internals-Git-Objects |
| 用 xz(標準庫 lzma)、等級 6 | 工具鏈零依賴、lzma 是標準庫;實測壓縮比遠勝 gzip | 實測 2026-12-11:主線 61,025,471 位元組快照用 lzma preset 6 壓成 2,010,880 位元組、6.6 秒,解壓 0.17 秒、sha256 相同;另一條分支 124 MB 那份 preset 6 剩 2.17 MB、gzip 剩 38 MB(編排者轉述) |
| 解壓串流、上限 512 MiB、只收 xz 容器、不准多餘資料 | 官方文件:max_length 限制每次輸出、FORMAT_XZ 只收 xz 容器、多餘資料在 unused_data;實測炸彈比例約 6,900 倍 | https://docs.python.org/3/library/lzma.html ;實測 2026-12-11:1 GiB 全零用 lzma preset 6 壓成 156,316 位元組;r1 邊界席實測補零、雙串流、.lzma 改名 |
| lzma 函式內才匯入 | 標準庫 lzma 依賴編譯時的 liblzma,自編 Python 可能沒有 | https://docs.python.org/3/library/lzma.html |
| 只有快照鍵後援、原檔存在就只讀原檔 | 現有未壓縮卷證行為零變化;報告與收貨紀錄的讀者太多,r1 四席各找到不同漏網入口 | [[Systems/loop-convergence-recording]](留痕重驗與處置閘的家);r1 收貨〈發現與處置〉甲組 |
| 壓縮指令只收舊輪快照(另拒現行判定檔判定輪的快照) | 讀舊輪快照的只有資安席一步、凍結閉包與回放;最新一輪還有 `--spec` 與同輪記帳在讀;回放用 golden 帳列重跑處置閘時會直接讀 golden 判定輪的快照,拒壓它就不必給那幾處加後援 | [[Systems/loop-convergence-recording]];r1 收貨〈先查世界〉甲組 |
| 凍結判定記壓縮檔的 blob | 凍結前置原本就要求「卷證已提交且與 HEAD 一致」,blob 必須是版本庫裡真的那支檔 | [[Projects/改制回測_計劃]] |
| 記憶體驗過再用既有原子寫入、寫完從磁碟再驗 | 本 repo 既有的位元組原子寫入沒有「寫暫存後、換上位前」的插入點;不另寫第二套 | [[Systems/loop-convergence-recording]];做法單源是 scripts/lumos 的 _write_bytes_atomic |
| 位置與符號連結判法重用 spec-freeze --out 那支;片段從它抽出的小輔助取,不對解析過的根做 relative_to | 既有「repo 根以下逐段 lstat、只收卷證資料夾」的判法,避免 macOS 暫存目錄這類 repo 外的連結誤擋;照字面接的路徑對解析過的根(`/var` 對 `/private/var`)算不出相對路徑 | [[Systems/loop-convergence-recording]];做法單源是 scripts/lumos 的 _spec_freeze_out_path、_repo_walk_lstat 與 _write_refusal_reason |
| 最新一輪先過 `_loop_review_row` 再分輪、分輪錯誤整條拒絕 | 凍結端讀帳本來就這樣篩(規格閘留痕不是審查輪),兩邊不同篩法會對「哪一輪最新」答出不同答案 | [[Systems/loop-convergence-recording]];做法單源是 scripts/lumos 的 cmd_loop_replay 讀帳、_loop_review_row 與 _disposal_round_groups |
| 判定檔判不出判定輪就拒壓(fail-closed) | code-loop pass 讀判定檔已是同一組步驟:路徑不安全、讀不到、形狀不對一律擋;壓縮會刪原檔,判不出就不冒險 | [[Systems/loop-convergence-recording]];做法單源是 scripts/lumos 的 _codeloop_pass_read_verdict、_repo_path_unsafe 與 _LOOP_ID_PATH_CHARS |
| `.gitignore` 忽略 `*.tmp-wlf` | 強制中斷時 Python 的清理管不到,殘檔不能被一般的 `git add` 帶進提交 | 既有先例:`.gitignore` 的 `governance/replay/*/.verdict*.tmp` |
| 記帳提醒門檻大於 50 MiB、只提醒 | 代管平台超過 50 MiB 警告、超過 100 MiB 擋;記帳時壓縮尚不可能 | https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github |
| 不用 Git LFS | LFS 的檔不在版本庫物件裡,凍結判定記 HEAD blob 的前提不成立 | https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github |
| 凍結指令與修補差異指令排除整個卷證資料夾 | 巢狀來源跨迴圈;卷證已被歸類為紀錄不是碼;修補差異照範本第 5 步逐檔列 archive_only | 實測 2026-12-11:主線 code-test-quality-native-push 的 r3 快照有 569 段差異落在卷證資料夾、來自五個以上迴圈;這個 repo 最近 30 個提交排除前 2,653 支檔、排除後 392 支;[[Systems/pitfalls-code-loop]];lumos-design-loop templates.md §3.1 |
| 排除寫法用路徑規格的 top 與 exclude | 從子資料夾執行也排得對 | 實測 2026-12-11:在 scripts 子資料夾執行 `git diff --name-only <base>..HEAD -- ':/' ':(top,exclude)governance/review-reports/'`,卷證資料夾 0 筆 |
| 壓縮排在收尾順序壓提交之前 | 壓提交或 rebase 會讓原本記的提交不再是祖先、留痕失效 | lumos-code-loop SKILL.md〈收尾順序〉;[[Projects/代碼審收尾順序_計劃]] |
