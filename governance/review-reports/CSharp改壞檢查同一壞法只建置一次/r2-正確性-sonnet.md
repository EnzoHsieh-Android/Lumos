severity: minor

整份對照程式讀完,沒有找到「沿用的那一次跑到的不是這一份壞版的建置結果」的情況。範圍 1 的記號、範圍 3 的重跑、範圍 2 的旗標插法、S1 到 S11 預期值都推得出來。下面三條是照字面實作時實作者會卡住、或測試造法不夠硬的地方。

## c1 重跑逾時上限與「是否被壓小」要由誰重算,新入口回什麼沒定
severity: minor
blocking: 否 設計字面是對的,但實作者容易讓重跑那一次沿用迴圈裡第一次算好的值,只會在總時限緊的邊角記錯原因,不會判錯殺掉或存活。
- spec 段落:範圍 3,沿用失敗後重跑。
引句:「重跑那一次的逾時上限用同一支算法重算」
- 現況是迴圈先算 `m_timeout, m_cut`(第 35115 行),再叫 `cr.run`,之後用這兩個變數判兩件事。第 35128 行 `if m_to and m_cut` 決定停下還是記逾時。第 35145 行 `timeout_s = ceil(m_timeout)` 寫進列和說明。
- 設計要求「看重跑那一次的」,但沒說新入口要把重跑算出來的 `(timeout, cut)` 一併回給迴圈,或把算上限那段搬進新入口。實作者只把第 35116 行換成新入口、其他不動,就會用沿用那一次開跑前算的值。
- 具體輸入:沿用那一次沒結果,重跑時剩餘時限被壓成 1 秒並逾時。迴圈的 `m_cut` 還是第一次的 False,於是記成 `timed_out_weak` 加 `timeout_s`(第一次的值),不走 `_choice_cs_halt`,事件、說明和 `timeout_s` 都記成一般逾時。
- 同樣的缺口也在「要求停下或時限用完、不重跑」那個訊號上。現有 5 元組裡唯一能讓迴圈走 halt 的是 `m_to and m_cut` 這一對(會跟被期限壓小的逾時混在一起);設計沒說明用它或另開通道。
- 佐證:file: `/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:35115`,`/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:35128`,`/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:35145`,`/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:34702`

## c2 沒有總時限、沒有 should_stop、其他呼叫端的預設值設計沒寫
severity: minor
blocking: 否 目前產品路徑到不了,只有直接呼叫 `cmd_guard_kill` 的測試或日後的新呼叫端才會踩到。
- spec 段落:範圍 3(重跑前先看兩件)與範圍 2(關掉的寫法與往下傳)。
引句:「剩下的總時限已經用完(小於等於 0)」
- `cr.remaining()` 在 `deadline` 是 None 時回 None(第 34719 行)。照字面寫 `remaining() <= 0` 會丟 TypeError;設計沒寫 None 算「沒用完」。
- `hk.should_stop` 也可以是 None。既有的 `_choice_cs_stop_check` 與 `_choice_cs_halt` 都先判 None,設計只寫「`should_stop` 回真」,沒說要沿用這個寫法。
- `cmd_guard_kill` 的其他呼叫端:`situation-rule` 的 `choice_run=True` 且不傳 `deadline`、`should_stop`(第 95059 行);感染觀測那一支不傳 `choice_run`(第 99649 行)。設計沒寫新參數的預設是開還是關,也沒說環境變數只在 `_choice_kill_body` 讀,所以 `situation-rule` 不受 `LUMOS_SKIP_CHOICE_CS_REUSE` 管。
- 目前這幾個呼叫端沒有影響:`situation-rule` 只有一條配方,同一份壞版不會有第二次呼叫。測試若直接呼叫 `cmd_guard_kill`(`choice_run=True`、多條配方)並傳 `hooks=False`,就會走到沿用失敗的重跑,碰上上面兩個 None。
- 佐證:file: `/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:34719`,`/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:34695`,`/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:95059`

## c3 S3 的對照組只證明 M2/b,逾時與編不過兩組實際斷言的是 M2b/a
severity: minor
blocking: 否 「錯的實作也會綠」要靠額外的偶然條件才成立,但表上沒把這些條件寫死。
- spec 段落:預期值表 S3。
引句:「對照:五組都拿掉那個設定時,M2/b 帶 `--no-build`(證明這個造法本來會沿用)」
- 逾時與編不過兩組會讓 M2 整組停掉,M2/b 不跑,斷言落在 M2b/a。對照組拿掉設定後,序列變成 M2/a、M2/b、M2b/a 都跑,M2b/a 帶旗標只是順帶發生,對照列沒要求看它。
- 我走過程式:M2/a 逾時或編不過之後,到 M2b/a 之間沒有別的 dotnet 呼叫,基準 a 在 M1 就快取了,記號不會被清,所以這個造法本身站得住。
- 站得住還有兩個前提,表沒寫:M1 要同時綁 a 和 b 並都先跑完,否則 M2/b 開跑前才量 b 的基準。基準(`cr.baseline`)會把記號清掉,不寫結果檔、零筆、修改時間沒錯開這三組的「M2/b 不帶」就跟記號有沒有清無關,也會是綠的。M2b 要是另一個 group,不能被 M2 的停止鍵略過。
- 對照列補成「拿掉設定時,逾時與編不過兩組的 M2b/a 也帶旗標;另外三組的 M2/b 帶旗標」,並寫明 M1 綁 a、b 兩支。
- 從 `choice-kill` 的壞法清單造 M2b 做不出來(壞法身分要求 `old` 在檔案裡恰好一次,兩處同原文做不出來)。S3 要走直接呼叫 `cmd_guard_kill` 加臨時配方這一條。
- 佐證:file: `/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:35050`,`/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:34735`,`/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:99177`

## 已查過、無發現
- `mt_ok` 在第 35107 到 35110 行算好:`_kill_after_write` 真、`discard(target)` 之後 `not mstate["unsure"]` 與 `not b_unsure`。算好之後到第 35116 行呼叫 dotnet 之間沒再變,跟設計的三個條件一致。唯一會再改它的是第 35127 行還原沒錯開時設 False,在 dotnet 跑完之後。標記照「寫檔後那一次的值」設,或照還原後的值設,都只會更保守,不會讓錯的沿用發生。
- 迴圈每條路徑的記號跟輸出資料夾實際內容一致:
  - 基準、暖身:必清。
  - 提早 `continue`(略過、drifted、名稱撞到、檔名不合法):都在寫檔之前,記號與檔案都沒動。
  - 還原失敗 `break`:該組結束,下一組有自己的 `_ChoiceCsRun`,記號從空開始。
  - 逾時被期限壓小而停下:檔已還原。
  - 換了壞版文字:記號不吻合,直接重建。
- 同一棵樹共用 `mstate`、各組各有一個 `_ChoiceCsRun`:各組依序跑、不交錯,不會讓某一組的記號對到另一組的輸出。
- C# 的合併快篩只認 Gradle 指令,所以不會有別的 dotnet 呼叫繞過 `cr` 去改輸出。逐測試覆蓋對 C# 是 `coverage: False`,準備物件在迴圈前才跑,也不碰記號。
- `_cs_trx_run` 逾時時 `res` 一定是 None,所以「逾時」與「有結果」兩件在程式裡有重疊。這只是冗餘,判成「不沿用」的結果相同。
- 範圍 2 的「恰好一處 `dotnet test`」認法:`_DOTNET_CMD_RE` 的前後界加上 `_CHOICE_CS_OPT_R` 能分辨 S10 七條指令。`/usr/bin/dotnet`、`dotnet.exe`、兩個空白都認得;`mydotnet`、`testx`、`test-foo` 都不認。
- 逐支的「`_ran_solo` 轉 on_row 的 `ran_solo` 轉 `p["single_runs"]` 轉事件」整條路,以及 `reused_builds` 要沿用的做法(`_choice_event_extra`、重讀帳的 ck 區塊、`_GOV_FIELD_TYPES`):`single_runs` 只出現在這幾處,沒有別的彙總或統計點。
- 分片:`_choice_shard_args` 的旗標列表與 `opts` 字典要各補一處,設計「照 `--no-merge` 的寫法帶下去」涵蓋得到。
- S1、S2、S4、S5、S6、S9 的預期值:錯的實作(記號只比路徑、不清記號、沿用判定不重跑)都會在 S2 的假建置狀態或 S1、S3 的呼叫紀錄上變紅。

臨時目錄沒有建過,不需要刪。
