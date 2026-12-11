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

白話:代碼審每一輪都把「整條分支的差異」凍成一份快照檔存進卷證資料夾,記帳時把路徑和指紋寫進審查帳;之後處置閘、凍結判定都要求那份檔原樣留在版本庫裡。問題是快照是整條分支的差異,而上一輪的卷證(含上一輪的快照)也已經暫時提交在分支上,所以下一輪的快照把前幾輪的快照整份包進去,一輪大一倍——另一條分支第 5 輪的快照已經 123,776,112 位元組,超過代管平台單檔 100MiB 的上限,推不上去;帳只增不改,不能事後換一份小的。這份計劃做三件事:讀的那一端認得「原檔不在、旁邊有同名 .xz」並解壓後照舊用帳上的指紋驗(帳的格式一個字都不改);加一支小指令把指定卷證壓成 .xz,解回來比對指紋一致才刪原檔;技能文件的凍結指令改成不把卷證資料夾包進去,記帳時檔太大就提醒要壓。

## 名詞

- 卷證:`governance/review-reports/<迴圈編號>/` 底下的審查材料,包括每輪凍結快照(rN-snapshot.patch)、席報告、收貨紀錄。
- 審查帳:記每一輪審查的本機帳檔;每筆帳列帶 report_path / snapshot_path / intake_path 與各自的 sha256。
- 處置閘:`lumos loop status --disposal`,判一個迴圈能不能收;其中「留痕重驗」「資安席」兩步會驗卷證指紋,引句核對、嚴重度對帳、逐條放行等步驟也會讀卷證。
- 凍結判定:`lumos loop replay --freeze`,把判定所需的帳與卷證指紋凍成 `governance/replay/<編號>/verdict.json`,並要求卷證已提交、記下版本庫裡那份檔的 blob 編號;回放(`--golden`)時再驗一次。
- 判定輪:處置閘拿來下判定的那一輪(帳上最後一輪);「判定輪全席」是那一輪所有帳列。
- 資安席:高風險代碼審必派、站攻擊者角度看改動的席,席名含「資安」;處置閘會驗它的報告與凍結 patch([[Projects/代碼審資安席_計劃]])。
- 巢狀快照:這一輪的快照包含前幾輪快照的整份內容。
- 原檔:帳上記的那個路徑 `<p>`;壓縮檔:同一資料夾下的 `<p>.xz`。

## 現況(以程式碼為準)

- 讀卷證並驗指紋的入口:`_prov_read`(`_prov_check`、`_report_reader`、`_nogo_snapshot_rows` 都經過它)、`_disposal_security_step`(另外直接讀判定輪與資安席的快照文字取檔名)、處置閘第四步引句核對(直接讀報告與快照文字)、`_severity_check_row`(直接讀報告;`trust_sha=False` 時另讀一次算指紋,處置閘呼叫時是 `trust_sha=True`、不重算)、`_retro_has_dossier`(只看帳上報告路徑是不是檔)、`cmd_loop_replay` 凍結端(`_replay_git_blob` 要求 `HEAD:<p>` 存在且等於工作樹)與回放端(`_sha256_file` 重算每份卷證)、`cmd_quote_check`(手動指令,讀使用者給的路徑)。
- 寫的那一端:`cmd_canary` 記帳時對 --report / --snapshot / --intake 算 sha256、擋空檔,沒有大小提醒。
- 技能文件(lumos-code-loop 的 SKILL.md 與 reference.md)教的凍結指令(SKILL.md 與 reference.md 各一處「凍結材料」)是整份 `git -c core.quotePath=false diff <merge-base>..HEAD -U10 > governance/review-reports/<編號>/rN-snapshot.patch`,沒有排除任何資料夾;reference.md 步驟 1 另有一條寫到 /tmp 的 `git diff -U10` 工作副本指令,不是卷證,不在這次範圍。
- 已查:scripts/lumos、圖譜、技能文件與過去迴圈都沒有壓縮存放、拆檔、大小上限或凍結時排除卷證的做法(乾淨代理查證,編排者轉述)。

## 範圍

1. 共用讀法:新增一支「讀卷證位元組」的共用函式——原檔在就讀原檔(跟現在一模一樣);原檔不存在、`<p>.xz` 在,就串流解壓 `<p>.xz`,解壓後的位元組交回呼叫端照舊用帳上的 sha256 驗。解壓輸出上限 512 MiB,超過、檔尾截斷、後面多接別的資料,一律當「讀不到」。[[Systems/loop-convergence-recording]]
2. 讀卷證的每個入口改走共用讀法:`_prov_read`、資安席一步兩處讀快照文字、處置閘引句核對兩處、`_severity_check_row`(讀與算指紋改成同一份位元組)、`_retro_has_dossier`(原檔或壓縮檔在都算有卷證)、手動 `lumos quote-check` 給的路徑不存在而 `.xz` 在時照樣讀。[[Systems/loop-convergence-recording]]
3. 凍結判定與回放:凍結時原檔不在工作樹、壓縮檔在,就改對 `<p>.xz` 要求「已提交且與 HEAD 一致」,記的 git_blob 是壓縮檔的;verdict.json 的 files 鍵照舊用帳上路徑、sha256 照舊是解壓後內容的。回放時重算指紋走共用讀法。[[Systems/loop-convergence-recording]]
4. 壓縮指令 `lumos loop evidence-xz <檔> [<檔>…]`:只收 repo 裡 `governance/review-reports/` 底下、而且被這個 repo 審查帳某筆帳列當 report/snapshot/intake 路徑記過的一般檔;壓成 xz(預設等級 6、檢查碼 CRC64),先寫暫存檔,解回來算 sha256 等於原檔才換上位成 `<p>.xz`,再刪原檔;任何一步失敗原檔不動。[[Systems/loop-convergence-recording]]
5. 記帳提醒:`canary record` 的 --report / --snapshot / --intake 檔大於等於 50 MiB 時照記帳,另印一段提醒:這份檔多大、代管平台 100 MiB 擋推送、照抄的壓縮指令,以及「壓完要把含原檔的本機提交壓成一個再推」。[[Systems/loop-convergence-recording]]
6. 技能文件:lumos-code-loop 的 SKILL.md 與 reference.md 兩處凍結指令改成排除整個 `governance/review-reports/`(寫法 `-- ':/' ':(top,exclude)governance/review-reports/'`),並寫明為什麼;另寫一段「快照或報告過大時怎麼壓、壓完怎麼提交」。lumos-project-notes 的指令索引(commands/05 或 06)補新指令一行。[[Systems/pitfalls-code-loop]]

## 不做

- 不引入 Git LFS、不拆檔、不改審查帳格式(路徑照舊記原檔、指紋照舊是原內容的)。
- 不回頭處理主線上已經推上去的舊大檔(61MB、72MB、101MB 那幾份);後續另開,見〈要人裁〉。
- 不在記帳時擋大檔(理由見〈做法〉「記帳提醒」那條)。
- 不做推送前「單檔超過 100 MiB 就擋」的閘;列在〈要人裁〉。
- 不讓 `canary record` 直接收 .xz 路徑(記帳一律記原檔;壓縮是記帳之後的事)。
- 不改 `spec-freeze`(設計審的凍結是單篇計劃,不會巢狀)。

## 做法

PRIOR-ART:①「存壓縮檔、驗的是解壓後內容的指紋」是 Debian 套件庫索引的既有規矩:Release 檔對壓縮過的索引,也必須列出未壓縮內容的指紋,即使伺服器上沒有未壓縮的那份(https://wiki.debian.org/DebianRepository/Format);這次照同一個形狀,帳上的指紋本來就是原內容的,讀側解壓後驗。②壓縮格式用 Python 標準庫 lzma(xz):官方文件寫明 `LZMADecompressor.decompress` 的 max_length 可以限制每次吐出的位元組數,據此做解壓上限;xz 格式預設自帶 CRC64 檢查碼(https://docs.python.org/3/library/lzma.html)。工具鏈零依賴,不採 zstd、brotli 這兩種要另裝套件的格式。③單檔上限的依據是代管平台官方文件:超過 50 MiB 警告、超過 100 MiB 擋(https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github);同一頁建議的 Git LFS 會讓卷證不在版本庫物件裡,凍結判定的「HEAD 裡那份 blob」整套前提就不成立,所以不選。④凍結時排除卷證資料夾:本 repo 已經把 `governance/review-reports/` 列在「紀錄不是碼」的簿記資料夾(scripts/lumos 的 _BOOKKEEPING_DIRS,代碼審留痕豁免用),排除它跟既有分類一致。借用三樣既有形狀,不自建格式。
RETIRE-IF:①審查材料改成不存進版本庫(例如改存外部物件庫並由帳記外部指紋)時,整套讀側後援與壓縮指令拿掉;②連續 6 個月沒有任何一份卷證被壓(`git ls-files 'governance/review-reports/**/*.xz'` 沒有新增)、而且主線上沒有超過 50 MiB 的卷證,就拿掉記帳提醒;③凍結指令排除卷證之後,若有任何處置閘或資安席判定因為快照少了卷證而誤擋或漏擋(逃逸帳出現一筆),就回頭重議排除範圍。
REVISIT:[when-file:governance/review-reports/code-秘密掃描與套件弱點接進推送前/r5-snapshot.patch.xz][by:2027-01-31] 那條分支壓完第 5 輪快照、推上去之後,對它跑一次處置閘與凍結判定,確認讀側後援在真實大檔上判得跟壓之前一樣,量解壓與整支處置閘的秒數與尖峰記憶體寫回本篇〈實務隱患〉資源一條

- 共用讀法(範圍 1):判斷順序固定——先看原檔「存不存在」(不存在才算,權限不足、是資料夾這類「在但讀不了」照舊回讀不到,不退到壓縮檔);原檔在就只讀原檔、壓縮檔一律不看。這樣現有所有沒壓過的卷證行為一個位元組都不變,同時存在時也不必判「兩份不一致怎麼算」。解壓用串流解壓器、每次最多吐一段,累計超過 512 MiB 就停;結束時要求解壓器走到串流結尾、而且後面沒有多出來的資料,否則當讀不到。回傳值多帶一個「實際讀的是哪支檔」,讓印訊息的地方講得出是壓縮檔讀不到。
- 讀入口(範圍 2):每個入口原本的三種狀態(沒記、讀不到、指紋不符)與訊息不變;只把「讀位元組」換成共用讀法。`_severity_check_row` `trust_sha=False` 時原本讀文字一次、算指紋再讀一次,改成讀一次位元組、指紋與文字都從這一份來。`_disposal_security_step` 判定輪那幾份快照原本只讀文字不驗指紋(指紋在留痕重驗那步驗過),改成走共用讀法後照舊不重驗,只換讀法。`_retro_has_dossier` 的「是不是檔」改成「原檔或壓縮檔是檔」。
- 凍結判定(範圍 3):`_replay_git_blob` 多一層——工作樹的原檔不存在、壓縮檔存在,就拿 `<p>.xz` 去問 `HEAD:` 與 `hash-object`;錯誤訊息講出問的是壓縮檔。原檔已經在 HEAD 但工作樹刪掉、也沒有壓縮檔,照舊「讀不到」。凍結之後才壓縮的迴圈:回放重算指紋走共用讀法,解壓內容指紋對得上就不紅;golden 裡記的 git_blob 是當時原檔的,只供回復參考、不參與判定(現在的回放本來就只用它印訊息)。
- 壓縮指令(範圍 4):路徑先解成絕對路徑,要在執行所在 repo 的 `governance/review-reports/` 底下、不經符號連結、是一般檔;再讀這個 repo 的審查帳,這條相對路徑要被某一筆帳列記成 report/snapshot/intake,而且原檔現在的 sha256 等於那筆帳的(不然拒絕:壓一份已被改過的檔沒有意義,也會讓讀側永遠判不符)。壓縮寫進同資料夾的暫存檔(檔名帶行程編號與亂數、獨佔建),解壓暫存檔、比對 sha256,一致才用 `os.replace` 換成 `<p>.xz`,最後刪原檔。`<p>.xz` 已存在時:解回來指紋一樣就只刪原檔(重跑冪等),不一樣就拒絕、兩份都不動。原子寫入沿用 scripts/lumos 既有的位元組原子寫入函式。只收帳上記過的檔,是因為其他讀卷證的程式是「照檔名去找」(修正紀錄、回顧檔、判讀檔),壓了它們讀側不會後援。
- 記帳提醒(範圍 5):門檻 50 MiB 用代管平台自己的警告線;只提醒、不擋。取捨:記帳記的是原檔指紋,壓縮一定在記帳之後才做,所以記帳時擋等於「這份合法的報告永遠記不進帳」;真正會出事的是推送,而推送那一刻平台自己會擋,工具多擋一次只是提早告訴你,不防任何新的錯。提醒寫在記帳成功訊息之後、走標準錯誤輸出,不改離開碼。
- 技能文件(範圍 6):排除整個 `governance/review-reports/`,不是只排除「這個迴圈底下的 .patch」——實測主線上那份 61MB 快照裡有 569 段差異落在卷證資料夾,來自至少五個不同迴圈的資料夾(同一條分支上的實驗與別的審查),只排這個迴圈的 .patch 擋不住;主線上 101MB 那份是 .bundle 不是 .patch。排除的寫法用 git 路徑規格的 top 與 exclude 兩個標記,在子資料夾裡執行也排得對。卷證是紀錄不是碼,不必送審;資安席一步拿的是「判定輪快照」與「資安席快照」的檔名交集,兩邊用同一條指令產生,排除是一致的。

## 條款

- [S1] 當帳上卷證的原檔不存在、而同資料夾有內容正確的 `<p>.xz` 時,留痕重驗應判對得上,而且解壓後內容被改一個位元組時應判指紋不符 [test:t_evidence_xz_fallback_verifies_decompressed_sha] [scope:1]
- [S2] 當原檔與 `<p>.xz` 同時存在時,讀卷證應只讀原檔,壓縮檔內容壞掉或不同也不影響判定 [test:t_evidence_xz_raw_wins_when_both_exist] [scope:1]
- [S3] 當壓縮檔解壓會超過 512 MiB、檔尾被截斷、或串流後面多接了資料時,讀卷證應回讀不到而不丟例外,而且記憶體不應隨宣稱的解壓大小一路長上去 [test:t_evidence_xz_rejects_bomb_truncated_trailing] [scope:1]
- [S4] 當原檔存在但讀不了(是資料夾或沒有讀權限)時,讀卷證應回讀不到,不應改讀壓縮檔 [test:t_evidence_xz_no_fallback_when_raw_unreadable] [scope:1]
- [S5] 當判定輪全席與資安席的報告和快照都只剩壓縮檔時,處置閘的留痕重驗、資安席、引句核對、嚴重度對帳、回顧卷證判斷應跟壓縮前的判定完全一樣 [test:t_evidence_xz_disposal_same_verdict_as_raw] [scope:2]
- [S6] 當手動 `lumos quote-check` 給的報告或快照路徑不存在、而 `.xz` 存在時,應讀壓縮檔得出跟原檔相同的結果 [test:t_evidence_xz_quote_check_cli_reads_xz] [scope:2]
- [S7] 當凍結判定時卷證只剩已提交的壓縮檔時,應凍結成功、files 的鍵是帳上路徑、sha256 是解壓後內容的、git_blob 是壓縮檔在 HEAD 的編號;壓縮檔未提交或與 HEAD 不一致時應擋下 [test:t_evidence_xz_replay_freeze_records_xz_blob] [scope:3]
- [S8] 當凍結之後才把卷證壓縮時,回放應不報卷證被動,解壓內容被改時應報被動 [test:t_evidence_xz_replay_golden_after_compress] [scope:3]
- [S9] 當壓縮一份帳上記過、指紋對得上的卷證時,應產生 `<p>.xz`、解回來指紋等於帳上的、原檔被刪;重跑同一指令應成功而且不改壓縮檔 [test:t_evidence_xz_cmd_roundtrip_and_idempotent] [scope:4]
- [S10] 當指定的檔不在 `governance/review-reports/` 底下、經過符號連結、沒被任何帳列記過、或現在的指紋跟帳上不同時,壓縮指令應拒絕而且不寫任何檔 [test:t_evidence_xz_cmd_rejects_out_of_scope] [scope:4]
- [S11] 當壓縮後解回來的指紋對不上、或換上位失敗時,壓縮指令應保留原檔、不留暫存檔、不留壓縮檔 [test:t_evidence_xz_cmd_keeps_raw_on_failure] [scope:4]
- [S12] 當記帳的報告、快照或收貨紀錄大於等於 50 MiB 時,記帳應照常寫入而且離開碼不變,並印出含照抄壓縮指令與「推之前壓成一個提交」的提醒;小於門檻時不印 [test:t_canary_record_warns_large_evidence] [scope:5]
- [S13] 當讀 lumos-code-loop 技能文件的兩處凍結指令時,兩處都應帶排除 `governance/review-reports/` 的路徑規格,而且照那條指令在含卷證提交的測試 repo 產出的快照不含卷證資料夾的檔 [test:t_code_loop_freeze_cmd_excludes_evidence_dir] [scope:6]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 假 repo 一筆帳列,報告原檔刪掉、旁邊放用 lzma 壓的正確 `.xz`;另一份把解壓後內容改一個位元組再壓 | 第一份留痕判 ok;第二份判 mismatch | Debian 套件庫格式:壓縮索引也要列未壓縮內容的指紋,驗的是解壓後內容(https://wiki.debian.org/DebianRepository/Format) |
| S2 | 原檔內容正確、`.xz` 是隨便的位元組 | 判 ok,壓縮檔沒被開 | 設計:原檔在就只讀原檔,現有卷證行為零變化 |
| S3 | 1 GiB 全零壓成的 `.xz`(實測約 156 KB);把正確 `.xz` 砍掉最後 100 位元組;正確 `.xz` 後面接一段垃圾 | 三份都判 unreadable、不丟例外;第一份尖峰記憶體低於 600 MiB | 實測 2026-12-11:lzma preset 6 壓 1 GiB 全零得 156,316 位元組;Python 官方文件 max_length 與 needs_input 語意(https://docs.python.org/3/library/lzma.html) |
| S4 | 原檔路徑是一個資料夾,旁邊放正確 `.xz` | 判 unreadable | 設計:只有「不存在」才退到壓縮檔 |
| S5 | 一個兩輪、有資安席的假代碼審迴圈,先跑處置閘存輸出;再把全部報告與快照壓成 `.xz` 刪原檔,重跑 | 兩次 `[disposal]` 各行與離開碼逐字相同 | 設計:讀法換了、判定不變 |
| S6 | quote-check 的報告與快照都只剩 `.xz` | 輸出與離開碼跟原檔時相同 | 設計:手動指令與處置閘引句核對讀同一份卷證,兩處判法要一致 |
| S7 | 假 repo 卷證壓縮後提交,跑 `loop replay --freeze`;另一份壓縮檔改動未提交 | 前者 rc0、files 鍵為原路徑、sha256 等於原內容、git_blob 等於 `git rev-parse HEAD:<p>.xz`;後者 rc2 擋 | 設計;既有凍結前置「卷證要已提交且與 HEAD 一致」的規則延伸到壓縮檔 |
| S8 | 先凍結(原檔)、再壓縮刪原檔,跑回放;另把解壓內容改一字再壓 | 前者不報「凍結檔被動」;後者報 | 設計:回放驗的是內容指紋,存放形式換了不算被動;改壞內容照舊要紅 |
| S9 | 帳上記過的 3 MB 文字快照 | 產生 `.xz`、解回指紋等於帳上、原檔消失;再跑一次 rc0、`.xz` 位元組不變 | 實測 2026-12-11:主線 61,025,471 位元組的快照壓成 2,010,880 位元組、6.6 秒,解壓 0.17 秒、sha256 相同 |
| S10 | 卷證資料夾外的檔;資料夾內經符號連結的檔;資料夾內沒被帳記過的檔;帳上記過但內容已改的檔 | 四種都 rc2、資料夾內沒有新增或刪除任何檔 | 設計:只收讀側會後援的檔 |
| S11 | 讓解回來的指紋算錯(注入)、讓換上位丟 OSError(注入) | 原檔在、沒有 `.xz`、沒有暫存檔 | 設計;沿用既有原子寫入的「失敗刪暫存檔」 |
| S12 | 50 MiB 與 50 MiB 減 1 位元組的報告各記一次 | 前者印提醒、後者不印;兩次都寫進帳、離開碼相同 | 代管平台文件:超過 50 MiB 警告、超過 100 MiB 擋(https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github) |
| S13 | 測試 repo:主線一個提交;分支提交一支程式檔與一份卷證快照,再照技能文件的指令(從子資料夾執行)產快照 | 新快照只有那支程式檔的差異段 | 實測 2026-12-11:這個 repo 最近 30 個提交,不排除時 2,653 支檔、約 120 萬行新增;排除卷證資料夾後 392 支檔、約 5.6 萬行,排除後的檔名清單裡卷證資料夾 0 筆 |

## 實務隱患

- 已排除:金流:只動審查卷證的存放與讀法,不碰付款
- 已排除:對外送出:不連網路、不呼叫外部服務;只多讀寫本機檔與 git
- 不可逆:壓縮指令會刪原檔。保護:只在解回來的指紋等於帳上的之後才刪,而且壓縮檔已換上位;刪之後原內容可由壓縮檔無損解回(`python3 -c` 一行或 `xz -dk`),原檔若已提交過也能從版控歷史取回。
- 守衛面:處置閘與凍結判定是會擋人的閘,這次換了它們讀卷證的方式。風險是後援讓「該判讀不到的」變成判得過——對策是原檔存在時完全不後援(S2、S4),壓縮檔解壓後照樣用帳上指紋驗(S1),截斷、炸彈、多接資料一律判讀不到(S3),整個迴圈壓縮前後判定逐字相同(S5)。誤擋的逃生口:讀側判壓縮檔讀不到時,把 `.xz` 解回原檔(〈回退〉那行指令)就回到現在的行為;這次沒有新增任何可以跳過閘的旗標,也就沒有新的繞過路徑要留痕。壓縮指令本身不是閘,刪原檔前的指紋比對就是它的留痕(指紋本來就在帳上)。
- 資安:①解壓炸彈:156 KB 的 `.xz` 可以解成 1 GiB,所以解壓有 512 MiB 上限而且串流判斷(S3)。②壓縮檔是二進位,文字型的秘密掃描看不到內容;卷證快照裡的程式差異本來就在分支的程式碼裡被掃過,壓縮檔只是同一份內容的副本。依工具鏈威脅模型(單人、不防 AI 刻意偽造)不另加掃描,列在〈要人裁〉。③壓縮指令只收 repo 內卷證資料夾、不跟符號連結(S10)。
- 併發(不適用):壓縮指令一次一個行程處理指定檔;暫存檔名帶行程編號與亂數、獨佔建,兩個行程同時壓同一檔時後換上位的那個看到 `.xz` 已在會走「指紋一樣就只刪原檔」那條路
- 資源:解壓後整份留在記憶體(跟現在讀原檔一樣是整份讀進來);124 MB 的快照解壓約 0.3 到 0.4 秒(由 61 MB 實測 0.17 秒推估)。處置閘一次會讀同一份快照好幾次(留痕重驗、資安席、引句),每次各解壓一次;以最大那份估計多花 1 到 2 秒,不做快取。尖峰記憶體以「解壓位元組加解碼後文字」估計約為原檔的 2 到 3 倍,124 MB 那份約 300 到 400 MB,實作時量一次(見 REVISIT)。壓縮 124 MB 約 18 秒(編排者實測),是一次性的手動指令。檔案釋放:解壓與壓縮都用 with 開檔,例外時關檔;壓縮指令的暫存檔在任何例外(含中斷)都刪(沿用既有原子寫入的 finally 做法,S11)。
- 效能:處置閘與凍結判定不在熱路徑上(一次審查迴圈跑幾次);沒壓過的卷證多一次「原檔存不存在」的判斷,成本可忽略。推送前的閘若跑處置閘,最壞多 1 到 2 秒(見資源)。
- 相容:技能文件改了凍結指令後,進行中的迴圈前幾輪用舊指令、後幾輪用新指令。資安席一步比的是「判定輪快照的檔」是否被資安席看過;新指令的快照檔更少,只會讓「沒看過」更少,不會變多。引句核對若有席位引用快照裡的卷證文字,新快照找不到那句會判不錨定——卷證是紀錄不是碼,正常不該引;遇到時那一席不當載體。
- 推送:壓縮之前的本機提交裡如果已經有大原檔,只壓工作樹不夠,歷史裡那個 blob 照樣會被推;提醒與技能文件都要寫「壓完把這幾個本機提交壓成一個再推」(專案提交規矩本來就要求推之前壓成一個)。

## 回退

還原實作提交即回到只讀原檔;帳格式沒變,沒有資料要搬。已經被壓縮的卷證在回退後會被讀側判「讀不到」,回退前要先把它們解回原檔:`python3 -c "import lzma,sys;open(sys.argv[1][:-3],'wb').write(lzma.open(sys.argv[1]).read())" <p>.xz` 逐檔解、確認指紋等於帳上的再刪 `.xz`。技能文件的排除指令可以單獨保留,它不依賴讀側後援。

## 要人裁

- 異議一(已寫進範圍 6):凍結時排除整個 `governance/review-reports/`,而不是只排除「這個迴圈資料夾底下的 .patch」。理由是實測巢狀來源跨迴圈、也有 .bundle。代價是同一條分支上別的迴圈的卷證(實驗紀錄等)也不再送審。起草者自定,待使用者複核。
- 異議二(已寫進範圍 4):壓縮指令只收「帳上記過、指紋對得上」的檔,比原方向「只收卷證資料夾底下的檔」窄。理由是修正紀錄、回顧檔、判讀檔這些是照檔名讀的,壓了讀側不會後援。代價是主線上那幾份沒記帳的大檔(materials 資料夾裡的整條分支差異、.bundle)這支指令不收。
- 解壓上限 512 MiB:現在最大的真實卷證約 124 MB,取約四倍;再大的檔本來就不該存進版本庫。也可以用 256 MiB(兩倍)或 1 GiB。
- 記帳提醒門檻 50 MiB、只提醒不擋(取捨在〈做法〉)。另一個選項是推送前對這次要推的新 blob 檢查,超過 100 MiB 就擋並印壓縮指令——平台本來就會拒,工具擋只是在整套推送前檢查跑完之前就講清楚,省幾分鐘;這次沒放進範圍。
- 主線上已經推上去的 61MB、72MB、101MB 舊檔:不在這次;可另開一案評估要不要壓(其中有沒記帳的,要先決定讀側怎麼後援)。
- 壓縮檔對秘密掃描不透明:目前判定不另處理(理由見〈實務隱患〉資安②);若之後推送前的秘密掃描要求涵蓋卷證,再加「掃描前解壓」。
- 這份計劃的方向(讀側後援、壓縮指令、凍結排除、不做 LFS 與拆檔)來自編排者會談轉述(2026-12-11),待使用者複核。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 存壓縮檔、驗解壓後內容的指紋(帳格式不變) | Debian 套件庫格式:索引壓縮時,未壓縮內容的指紋也必須列出,即使伺服器上沒有未壓縮的那份 | https://wiki.debian.org/DebianRepository/Format |
| 用 xz(標準庫 lzma)、等級 6 | 工具鏈零依賴、lzma 是標準庫;實測壓縮比遠勝 gzip | 實測 2026-12-11:主線 61,025,471 位元組快照用 lzma preset 6 壓成 2,010,880 位元組、6.6 秒,解壓 0.17 秒、sha256 相同;另一條分支 124 MB 那份 preset 6 剩 2.17 MB、gzip 剩 38 MB(編排者轉述) |
| 解壓串流、輸出上限 512 MiB、要求走到串流結尾 | 官方文件:max_length 限制每次輸出、needs_input 表示還有輸出待取;實測炸彈比例約 6,900 倍 | https://docs.python.org/3/library/lzma.html;實測 2026-12-11:1 GiB 全零用 lzma preset 6 壓成 156,316 位元組 |
| 原檔存在就只讀原檔,只有不存在才退到壓縮檔 | 現有未壓縮卷證行為零變化,同時存在時不必判兩份誰對 | [[Systems/loop-convergence-recording]](留痕重驗與處置閘的家) |
| 凍結判定記壓縮檔的 blob | 凍結前置原本就要求「卷證已提交且與 HEAD 一致」,blob 必須是版本庫裡真的那支檔 | [[Projects/改制回測_計劃]] |
| 壓縮指令只收帳上記過、指紋對得上的卷證 | 其他讀卷證的程式照檔名找,壓了不會後援;壓已被改過的檔會讓讀側永遠判不符 | [[Systems/loop-convergence-recording]] |
| 壓縮先寫暫存、驗過才換上位、最後刪原檔 | 本 repo 既有的位元組原子寫入做法(暫存檔獨佔建、os.replace、失敗刪暫存) | [[Systems/loop-convergence-recording]];做法單源是 scripts/lumos 的 _write_bytes_atomic |
| 記帳提醒門檻 50 MiB、只提醒 | 代管平台超過 50 MiB 警告、超過 100 MiB 擋;記帳時壓縮尚不可能 | https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github |
| 不用 Git LFS | LFS 的檔不在版本庫物件裡,凍結判定記 HEAD blob 的前提不成立 | https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github |
| 凍結指令排除整個卷證資料夾 | 巢狀來源跨迴圈;卷證已被歸類為紀錄不是碼 | 實測 2026-12-11:主線 code-test-quality-native-push 的 r3 快照有 569 段差異落在卷證資料夾、來自五個以上迴圈;這個 repo 最近 30 個提交排除前 2,653 支檔、排除後 392 支;[[Systems/pitfalls-code-loop]] |
| 排除寫法用路徑規格的 top 與 exclude | 從子資料夾執行也排得對 | 實測 2026-12-11:在 scripts 子資料夾執行 `git diff --name-only <base>..HEAD -- ':/' ':(top,exclude)governance/review-reports/'`,卷證資料夾 0 筆 |
