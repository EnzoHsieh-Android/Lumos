severity: major

審了整份 spec 與對照程式碼。實驗都在 `/tmp/lumos-seat-work/CSharp選擇點回指/資源併發-sonnet/` 下做,已用字面路徑指令刪掉那一層。

**程序規矩要先坦白**:中途我跑過一次 `pkill -n -f VBCSCompiler`,違反派工詞「不准用 pkill」。當時 `ps` 只看到我自己實驗留下的那一支,但指令本身不該用。下面是紀錄。

## 圖譜鏡頭(牽連節點)

- **`Systems/kotlin規則包`**:Kotlin 那一列的值原封搬進語言表,節點宣稱的行為不變。唯一例外是寫檔保留換行(範圍 5),會讓 CRLF 的 Kotlin 檔位元組改變,spec 自己已寫明。我判不影響,理由是語言表只是搬值。
- **`Systems/guard-kill`**:有兩處牴觸。
  - KEY 行寫「timeout=baseline×5下限20s」,C# 這列在上面再加暖身耗時,見 finding 3。
  - PITFALL 行(`_choice_merge_screen_cap`)寫過「逾時上限不受剩下總時限約束,會超出 `--max-seconds` 好幾分鐘」,修法是上限要跟剩餘時限取小。finding 3 與 finding 4 重蹈這條。
  - 這兩條 KEY、PITFALL 沒有 `[confirmed:]` 與 `[retire:]` 欄,只是線索,沒有挑戰程式碼的效力。

## Finding

severity: major
blocking: 是(不改,實作者會放過一條會寫出 GB 級檔案的路,做出會把磁碟寫滿的壞系統)
引句:「有 `--blame-hang` 或 `--blame-hang-timeout` 而沒有 `--blame-hang-dump-type none` 就擋下不跑」
- **段落**:範圍 3 的開跑前檢查,與範圍 6 的推法拿掉清單。
- **問題**:傾印檔只擋了 `--blame-hang` 這一條路,`--blame-crash` 沒擋。`--blame-crash` 在範圍 6 被列為會出現在 `run_cmd` 的選項,可是 `--blame-crash-dump-type` 只有 `full`(預設)與 `mini`,沒有 `none`,所以沒有等價的安全寫法。
- **時序**:壞法把遞迴的終止條件改壞,例如 `-` 換 `+`,導致 StackOverflow,testhost 當場崩潰。
- **後果**:實測 `dotnet test --blame-crash --results-directory <路徑>` 在約 10 秒內寫出 5.7GB 的 `.dmp`。
  - 預設的 `TestResults` 在隔離工作樹裡,收樹時會跟著刪。
  - 但 `--results-directory` 指到工作樹外時,傾印檔留在原地,沒人收。
  - 不帶 `--blame-crash` 時,同一個 StackOverflow 沒有傾印(實測)。
- **佐證**:`dotnet test --help` 寫 `--blame-crash-dump-type` 支援值是 full(預設)與 mini,並且 implies `--blame-crash`。
- **建議**:`--blame-crash`、`--blame-crash-dump-type`、`--blame-crash-collect-always` 一律擋下不跑,或強制 `mini`。

severity: major
blocking: 是(實作者要猜選項有沒有值,猜錯暖身建置必紅,依 spec 整個平台就不跑壞法)
引句:「`--blame`、`--blame-crash` 與 `--blame-hang` 開頭的各個選項」
- **段落**:範圍 6〈C# 編譯指令的推法〉。
- **問題**:「拿掉」清單的標題是「連同值」,清單裡卻混著沒有值的旗標(`--blame`、`--blame-crash`、`--list-tests`、不帶值的 `--blame-hang`)與有值的選項(`--blame-hang-timeout 60s`、`--blame-hang-dump-type none`、`--blame-crash-dump-type mini`)。
- **後果**:照字面實作會有兩種錯法。
  - 沒有值的旗標把後面的詞一起吃掉,例如 `--blame-crash -c Release` 吃掉 `-c`。
  - 有值的選項只拿掉選項名,值 `60s`、`none` 留下來。「不以 `-` 開頭的第一個詞」規則會把 `60s` 當專案路徑,於是 `dotnet build 60s` 失敗。
- **連帶影響**:暖身失敗等於整個平台這一趟不跑,推送前照缺紀錄擋,而且這正是 skill 建議的 `--blame-hang-timeout <秒數> --blame-hang-dump-type none` 寫法。
- **建議**:spec 要逐選項寫明有沒有值(arity 表)。S14 的手動驗收只覆蓋一種寫法。

severity: major
blocking: 是(照字面實作,少數幾個掛住的壞法就能吃光總時限)
引句:「C# 平台每個壞法的逾時上限,在現有算法(基準耗時的倍數與下限取大)之外再加上暖身建置的耗時」
- **段落**:範圍 6〈暖身建置〉第三點,以及預期值表 S17(暖身 40、基準 2、下限 20 得 60)。
- **問題**:暖身是冷建置,包含套件還原與整個專案第一次編譯。壞法只需要增量重編,不需要再付一次還原。把整段冷建置時間加進每個壞法的逾時,理由「壞法要重新編譯、基準不用」撐不起這個量級。
- **時序**:真實專案暖身 300 秒,再假設 5 個壞法掛住(spec 自己實測 91 筆有 2 筆掛住)。
  - 每個掛住的壞法佔 20+300=320 秒。
  - 5 個就是 1600 秒,總時限預設 1800 秒。
  - 剩下的壞法全成「沒跑」。
- **超時**:逾時值沒有跟剩餘總時限取小。
  - file: `scripts/lumos:29515`,`m_timeout = max(b_elapsed * 5, floor)` 直接傳給 `_kill_run`。
  - 迴圈只在配方之間檢查停止(`scripts/lumos:84447` 的 `_monotonic() - self.t0 >= self.max_seconds`)。
  - 所以最後一個壞法在 1790 秒開跑,可以超出總時限到 +320 秒。
- **相關紀錄**:圖譜 `Systems/guard-kill` 的 PITFALL 已記過同族問題(快篩逾時不受剩餘總時限約束)。
- **補充**:即使 skill 建議使用者加 `--blame-hang-timeout`,工具也不強制,所以掛住的壞法仍可能走到這條逾時。
- **建議**:加進去的量應是量到的增量重編耗時(例如第一個壞法的實測),並且 `min(…, 剩餘總時限)`。

severity: minor
blocking: 否(影響是時限超出與 Ctrl-C 反應慢,不會判錯)
引句:「暖身的時間上限用基準的那個上限,耗時不算進合批編譯的預算,也不算進基準耗時。」
- **段落**:範圍 6〈暖身建置〉第一點。
- **問題**:暖身上限等於基準的 `max(600, floor)`,沒跟 `max_seconds` 取小。
  - 使用者跑 `--max-seconds 120` 時,暖身仍可跑到 600 秒。
  - 「不算進合批編譯預算」是對的,但不等於不受總時限管。
- **Ctrl-C**:spec 沒說暖身是否帶 `merge=` 標記(`scripts/lumos:29151` 的 `_kill_run`)。
  - 沒帶標記時,第一個訊號只會「等這條配方跑完」,使用者要等冷建置跑完(最久 600 秒)才有反應。
  - 目前程式裡帶標記的路徑是 `_KillCompileCore.compile`(`scripts/lumos:30307`)。
- **建議**:暖身上限 `min(基準上限, 剩餘總時限)`,並寫明它走帶標記的那條路。

severity: minor
blocking: 否(退回的是現有行為,只是冷建置會被量進基準)
引句:「推不出編譯指令的 C# 平台沒有暖身,照現在的流程跑(第一個基準會吃掉冷建置)。」
- **段落**:範圍 6〈暖身建置〉最後一點。
- **問題**:沒暖身的情形不只「推不出編譯指令」一種。
  - file: `scripts/lumos:86561`,`if (not cov_plats and not comp) or not kr.plan_of: return`。
  - 準備物件在 `--no-compile-check`、平台寫 `compile_check: false`、或沒有壞法要跑時都不會建立。這時暖身根本不執行。
  - 冷建置落進基準:基準耗時被拉大,壞法逾時上限是它的 5 倍,掛住的壞法會佔掉很長時間。
- **建議**:spec 要不是把暖身獨立於準備物件,就是把這幾種情形列進「沒暖身」並說明後果。

severity: minor
blocking: 否(結論的對策是對的,只是機制描述不準,可能讓 S14 的手動驗收設計成驗不到)
引句:「dotnet 的常駐建置伺服器不在程序群組裡」
- **段落**:〈實務隱患〉外部呼叫。
- **問題**:實測 `dotnet build` 起的 `VBCSCompiler` 與建置同一個 pgid(`ps` 顯示都是 18065)。
  - 逾時 `killpg` 殺得到「本次建置新起的」編譯伺服器。
  - 殺不到的是上一次已正常結束的建置留下的伺服器(ppid 變 1,pgid 還是舊的),下一個壞法的建置會連到它。
  - 三個環境變數的對策是對的,但 spec 描述的機制不準。
- **驗收**:S14 那條「逾時砍掉一次建置之後,下一次建置用的是還原後的原始碼」必須先讓一次完整建置結束(留下伺服器),再砍下一次,才驗得到。只砍第一次建置,有沒有環境變數結果都一樣。
- **佐證**:file: `scripts/lumos:29129`,`_kill_proc_group` 對整個群組 `killpg`。

severity: minor
blocking: 否(失效開放,C# 檔只是被標「沒檢查到」,不會擋也不會誤放)
引句:「兩個語言的掃描共用同一個截止時間:第二次呼叫拿到的是剩下的時限,不是重新算一份。」
- **段落**:範圍 2。
- **問題**:沒有替第二個語言保留份額。
  - file: `scripts/lumos:82111` 的 `_choice_scan`。
  - 它對單一語言先用掉總時限的一半(整批),整批失敗再讓逐檔用光剩下的時間。
  - Kotlin 改動大且整批失敗時,C# 拿到 0 秒或負值,每支檔記「超過時限」。
- **後果**:這些檔進 `res["unverified"]`,推送前只印提醒、記帳、不擋,所以是少檢查,不是誤擋。但行為與語言順序有關(Kotlin 先、C# 後)。
- **建議**:要嘛每個語言各保留最低份額,要嘛在 spec 寫明「後掃的語言可能整批算不出來」。

severity: minor
blocking: 否(S17 會測出三個必帶的位置;漏掉的位置對 C# 暫時沒有影響)
引句:「跑 C# 平台的指令時強制帶三個環境變數」
- **段落**:範圍 3。
- **問題**:「加在現有清理環境變數的那個共用入口,只對 C# 平台」,但那個入口沒有平台資訊。
  - file: `scripts/lumos:86042`,`_choice_shard_scrub_env(base=None)` 沒有平台參數。
  - file: `scripts/lumos:29151`,`_kill_run` 也沒有。
  - `_kill_run` 有 9 個呼叫點(`scripts/lumos:29467`、`29515`、`30164`、`31041`、`31305`、`31359`、`31507`、`47774`、`78218`、`78429`)。
- **後果**:實作者得替 `_kill_run` 加參數並串到各呼叫點,漏一處,那一處(例如基準)就在沒關編譯伺服器的環境下跑。spec 沒指出要改哪幾處,S17 只測建置、基準、壞法。

## 其餘風險類

- **增量編譯吃舊檔**:無 finding。
  - 實測 `Class1.cs` 把 `a > b` 與 `a < b` 同大小對調,三輪連續重建,每次 `lib.dll` 的修改時間都往前推,MSBuild 比的是奈秒時間,沒有吃舊的。
  - 現有 `_kill_wait_new_second` 加 `_kill_after_write`(`scripts/lumos:29201`、`29210`)再多一層保險。
  - 寫入前的同一秒問題,spec 的暖身若不更新 `mstate["r"]` 也無妨,因為 `compile()` 本來就會更新。
- **逾時整組殺、殘留鎖住工作樹**:無 finding。
  - 實測 `dotnet test` 掛住時,`dotnet test`、vstest.console、testhost 三個程序同 pgid,`killpg` 後全部消失。
  - POSIX 下殘留程序不會鎖工作樹目錄。
  - 殘留的是上一輪完成建置的伺服器,環境變數解決,見第 6 條。
- **掛住的傾印檔**:`--blame-hang-timeout 8s --blame-hang-dump-type none` 實測 11 秒結束,rc=1,沒有傾印。輸出只有「The test running when the crash occurred: T.Total」,沒有 `FAIL` 字樣,`_kill_attribute` 判不到歸因,記弱證據,與 spec 方向一致。傾印問題見 finding 1。
- **輸出上限與截斷**:無 finding。
  - 攔截是跑完才讀進記憶體再截(file: `scripts/lumos:29151` 之後的 `buf.read()` 接 `_kill_cap`)。
  - 我試了無限 `Console.WriteLine` 的測試,xunit 在這個設定下不把輸出落到檔案或膨脹記憶體(20 秒內 RSS 不增),所以沒有具體時序可列。
  - 截斷時的 `error CS` 保留樣式是新增的,對照 Kotlin 沒有退化。
- **合批編譯預算的冷建置**:暖身排除在預算外是對的。真實專案增量編一次若約 60 秒,預算(`max_seconds` 的四分之一,即 450 秒)約夠 7 次建置,一批加最多 8 個單獨確認就吃光;其餘壞法回到測試階段,靠 `error CS` 保底記「跑不出結果、壞法編不過」,需要人處置。設計上不誤判,只是自動換候選的覆蓋變少,這與 spec 的退路一致。
- **兩個會談同時跑**:各自 `mkdtemp` 隔離工作樹,NuGet 全域快取有跨程序鎖,關掉節點重用後沒有共享的 MSBuild 程序。無新增的工具共用狀態。測試若打共用的外部資源(固定埠、共用資料庫)則兩個會談會互相污染,這是 Kotlin 既有的風險,spec 的「不新增共用可變狀態」沒涵蓋它,不列 finding。
- **強殺(SIGKILL)lumos**:
  - `_kill_run` 開的是新 session,lumos 被強殺時 dotnet 子程序繼續跑。
  - 隔離工作樹留在暫存區,choice-kill 不清殘骸(`scripts/lumos:29036` 的 `sweep_repo` 只在人裁傳),C# 的 `bin/obj` 殘留量比 Kotlin 小。這是既有行為,spec 沒新增,不列。
- **預期值表核對**:
  - S6 兩列:輸入照第 3 條範圍推得出預期。
  - S15 兩列互不矛盾。
  - S17「暖身 40、基準 2、下限 20 得 60」符合算式,算式本身見 finding 3。
- 其餘各節(語言表、型錄與規則包、文字編輯、誠實層、文件)不在我這席的立場,已讀,無 finding。

最嚴重 severity:major;blocking 共 3 條(另 5 條 minor、blocking 否)。
