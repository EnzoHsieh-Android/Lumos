# code-部署後驗收 r3 收貨紀錄

## r3 收貨(2026-12-11)

- 七席都是全新代理(sonnet):正確性、邊界、資源、合約圖譜、通才、架構對齊、資安。被審版本 ee42076e(第二輪修補之後),整份快照 r3-snapshot.patch 7012 行,修補差異 r3-repair.patch 1573 行,按檔分包。
- 席報告從各席的逐字稿原樣存檔(不是從完成通知),沒有改字。格式檢查七份都已是正規格式。
- 引句核對:七份共 17 句,15 句錨得到。錨不到兩句:通才席第 3 條(引句多了一層跳脫)、資安席第 1 條(引的那一行整行在凍結快照裡,但引句是從行中截的、結尾停在逗號與空白)。兩條都不直接採信引句,改用機械重現決定(見下表,兩條都重現)。
- 圖譜固定席這一輪派工當下附不上:這個範圍算一次約 100 秒,超過派工鉤子的時限,而且「這次新增的殘留」一段逾時、工具就不寫快取。改成事先算好存檔、在派工詞裡指過去。合約圖譜、通才、資源、邊界、資安五席有逐條答;正確性席沒有讀那個檔,它的報告照實寫了「沒有材料」;架構對齊席不答這題。殘留那一段七席都沒有材料。
- 這一輪的最高等級是 major(邊界席第 1 條),其餘 16 條各席自評 minor。

## 先查世界

- PRIOR-ART:殼層 -c 的程式是哪個參數。bash 手冊〈Invoking Bash〉與 man page 寫「commands are read from the first non-option argument command_string」:-c 不是「帶值的選項」,選項全部處理完之後的第一個非選項參數才是指令字串。採用:不再把「-c 的下一個詞」當程式,改成選項全跳過後的第一個詞。來源:https://www.gnu.org/software/bash/manual/html_node/Invoking-Bash.html 、https://man.archlinux.org/man/bash.1.en.html
- 方向:對 — 這一組(認不出的殼層寫法)連三輪被新寫法打到,所以查了方向。這一輪的做法已經是「選項全部跳過」這種照規格的結構判斷,不再加字表;吃進指令替換的那一種,改成在外面加一道看門(殼層吃進指令替換而裡面印字的指令有部署字樣就記未定),判錯的代價是多擋一次、不是漏記。來源同上兩個網址。
- PRIOR-ART:kubectl 的全域旗標。官方 kubectl options 參考列出 `--cluster`(用哪個 kubeconfig cluster 條目)、`--server`/`-s`(API server 位址),這些旗標換了連到的叢集但不動 context 名稱。採用:看到就記未定,不嘗試反推。來源:https://kubernetes.io/docs/reference/kubectl/generated/kubectl_options/ 、https://man.archlinux.org/man/kubectl-options.1.en
- PRIOR-ART:存指令前遮密碼。查到的同類工具(kintsugi-core 的 redact、gh-aw-mcpg 的 sanitize、electron-builder 的 removePasswordFromArgs)都是照旗標名遮值、位置參數與環境變數不保證;gh-aw-mcpg 的說法是寧可多遮。沒有一個工具宣稱解析殼層引號。採用:維持照旗標名遮,值的樣式補上反斜線跳脫與沒閉合的引號(寧可多遮);環境變數前綴、位置參數、多行輸入本文照舊列為已知限制。排除:自己寫完整的殼層引號解析器(沒有現成依據、會變成第二套斷詞)。來源:https://docs.rs/kintsugi-core/0.1.0/src/kintsugi_core/redact.rs.html 、https://pkg.go.dev/github.com/github/gh-aw-mcpg/internal/sanitize 、https://www.electron.build/docs/api/builder-util.Function.removePasswordFromArgs
- 網頁內容只當資料,沒有照網頁裡的指示做事。

## 機械重現

做法:先寫新案例,對「修補前的程式」(這一輪審的那一版主程式與鉤子,ee42076e)跑一次,紅了就是重現,輸出存在 r3-repro.txt。

| 發現 | 命令/做法 | 結果 |
|---|---|---|
| e1 | `-k t_deploy_stop_receipt_scope_and_listed_names` 對修補前程式 | HIT:一筆沒名字、一筆記到 web 時,擋下訊息的驗收指令帶了 --workload |
| e2 | `-k t_deploy_hook_indirect_exe_is_unknown` 對修補前程式 | HIT:`-c` 後面接 `--`、`-x`、`-o pipefail`,以及 `-ceo pipefail` 四種寫法都沒記;單引號包的 `$CMD` 與裡面再 eval 的也沒記 |
| t1 | 同上 | HIT:eval 吃進 echo、反引號 echo、printf 印的部署指令,三種都沒記 |
| e4 t2 | 同上 | HIT:`kubectl $OPTS get cm asset-config`、`kubectl $KFLAGS get deploy … \| grep -c create` 各記一筆未定 |
| s1 | 同上 | HIT:`-s`、`--server=`、`--cluster=`、放在子指令後面的 `--cluster` 四種都記成目前的叢集 cur-ctx(資安席的引句錨不到,這條靠這裡採信) |
| e3 g2 s2 t3 | `-k t_deploy_hook_redacts_secret_values` 對修補前程式 | HIT:反斜線跳脫空白、跳脫引號的值都留下後半段;引號沒閉合的整段沒遮(通才席的引句錨不到,這條靠這裡採信)。席位另外點的環境變數前綴、`kubectl set env`、多行輸入本文、沒列到的旗標名,計劃本來就寫明不遮,不算重現對象 |
| res1 | `-k t_deploy_hook_big_inputs_stay_in_budget` 對修補前程式 | HIT:四萬個不同名字與 namespace 的檔跑了 17.6 秒(超過鉤子時限) |
| res2 a2 | 同上 | HIT:送 SIGHUP 後鉤子結束碼 -1、kubectl 的子程序還活著;送 SIGINT 結束碼 -2(子程序有收,但不是安靜結束) |
| g1 | 讀計劃 S32 與 `t_deploy_hook_manifest_edges` 的「指令上的 Deployment 名不合命名規則的不收」 | HIT:條款寫記未定,程式與既有測試是目標照記、只丟那個名字 |
| a1 | 讀鉤子 `_read_capped`、`_kubectl` | HIT:用內建的 OverflowError 當「輸出太多」的訊號 |
| c1 res3 | 讀 `_dv_mgmt_get`:時間上限只在讀本文的迴圈裡比 | HIT(讀碼):如席位所述,標頭階段沒有整段上限;兩席各自有探針輸出(4.8 秒對 1 秒上限、160 秒),我沒有另外重跑探針 |

沒有重現不到的發現(refuted 0 條)。

## 分組與去向

| 組 | 發現 | 去向 |
|---|---|---|
| H1 收工比對與驗收指令不一致(name-collision) | e1 | 折:比對與產生指令問同一支判斷函式;需要整個 namespace 的收據時指令不帶 --workload |
| H2 認不出的殼層與變數寫法(boundary) | e2 t1 e4 t2 s1 | 折:程式位置照 bash 手冊;有 -c 時單引號裡站在指令位置或交給 eval 的變數也算;殼層吃進指令替換而印字指令有部署字樣記未定;變數後面緊接只讀子指令不記;`-s`、`--server`、`--cluster` 記未定 |
| H3 遮密碼(escaping) | e3 g2 s2 t3 | 折:值的樣式補反斜線跳脫與沒閉合的引號;其餘寫法在已知限制補寫清楚 |
| H4 大輸入與訊號(perf-memory) | res1 res2 a2 a1 | 折:去重改用集合、namespace 超過 50 個整筆記未定;三種訊號都走正常收尾;輸出太多改用自己的例外類別 |
| H5 條款文字(文件) | g1 | 折:S32 改成「namespace 不合規則記未定;Deployment 名不合規則只丟那個名字」,預期值補一列 |
| H6 管理介面標頭階段沒有整段時限 | c1 res3 | 放行:要有刻意慢送標頭的服務在自己的叢集裡才碰得到;拖過 Bash 時限時驗收被砍、不寫收據,收工照擋,不會變假通過;標準函式庫沒有管整段標頭時間的參數。寫進計劃〈實務隱患〉已知限制,回頭條件是計劃的 REVISIT:2027-01-31(第二批新增對外請求時做共用的整段時限) |

同輪有 major 席,所以原報 major 的 e1 折入;c1、res3 是原報 minor,放行時逐條指回席報告原條。

## 修補因果(哪些是上一輪修補造成的)

| 發現 | 判定 | 修前(186c89ca) | 修後(ee42076e) |
|---|---|---|---|
| e1 | 上一輪修補造成 | 邊界席:同輸入收工放行 | 擋下,而且指令帶 --workload(我的新案例在 ee42076e 紅) |
| e2(-c 後接選項的四種) | 上一輪修補造成 | 邊界席:記未定 | 沒記 |
| e2(單引號包的變數) | 原有漏查 | 邊界席:兩版都沒記 | 同左 |
| t1 | 上一輪修補造成 | 通才席:記未定 | 沒記 |
| e4 t2 | 上一輪修補造成(多擋,不是漏記) | 兩席:不記 | 記未定 |
| s1 res1 res2 c1 res3 g1 | 原有漏查 | 席位讀碼或實跑:相關行上一輪沒動(res1 實跑 49.6 秒對 54 秒) | 同左 |
| e3 g2 s2 t3 | 新功能的涵蓋缺口(遮密碼是上一輪才加的,修前完全不遮) | 不適用 | 部分遮 |
| a1 a2 | 上一輪修補新增的寫法,不是行為回歸 | 不適用 | 不適用 |

修前那一欄除 e1 之外是席位自己用兩版鉤子實跑的結果,我沒有另外重跑修前版本;記帳的回歸清單填 e1、e2、e4、t1、t2。

## 改壞統計

對這一輪新增與改到的每一道判斷,在工作樹複本上逐處改壞、跑對應的測試。

| 次 | 處數 | 翻紅 | 存活 | 處理 |
|---|---|---|---|---|
| 第一次 | 34 | 30 | 4 | ①部署到全部 namespace 那個分支:補獨立案例;②`--` 那個分支:改壞後行為相同(`--` 本來就會被當長選項跳過),刪掉這段程式;③殼層帶值的長選項:補案例;④有沒有 -c 的判斷:補「腳本前面有選項」的案例 |
| 補跑(存活那幾處) | 6 | 6 | 0 | — |
| 最後一次(程式最後一次改動之後,完整重跑) | 34 | 34 | 0 | — |

另外主動拿掉一個沒有測試守的分支:鉤子裝訊號處理器前「進來前被忽略就不接手」的判斷(鉤子被忽略的訊號本來就收不到,接手只會讓它安靜結束)。

## 修後驗證

都是程式最後一次改動之後跑的:

- 改壞 34 處:34 處翻紅、0 存活。
- 部署驗收整組(`-k t_deploy_`):472 個檢查點過、0 紅,輸出存 r3-final-t_deploy.txt(修補前同一組是 439 過,存 r3-after-t_deploy.txt)。
- 會讀原始碼的守衛測試:`-k t_hooks_never` 59 過、`-k t_hook_inner_timeout` 47 過、`-k t_lumos_content_diffs` 87 過、`-k t_license_headers` 8 過、`-k t_codex_entries` 7 過,都 0 紅。
- 沒有在對話裡跑全套測試(照專案規定留給推送前的閘與 CI)。
- 計劃筆記 lint 0 問題、條款 39 條全部有綁測試或人工驗法;守檔筆記 lint 0 問題。

## 記帳備註

- 載體席選邊界席(引句全部錨得到);通才席有一句錨不到,不當載體。
- 拆包審:各席的範圍行數填各自那一包,被審指紋全輪都填整份快照 r3-snapshot.patch 的 sha256。
- 放行的 c1、res3 逐條指回席報告原條;回歸清單 e1、e2、e4、t1、t2;重現不到的 0 條。
- 這一輪是上限(三輪)。這一輪有一條 major 並已修補,修補之後還沒有新的席看過;要不要加開一輪由使用者裁。

