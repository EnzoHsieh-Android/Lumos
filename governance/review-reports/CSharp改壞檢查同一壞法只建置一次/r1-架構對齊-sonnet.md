severity: minor

## 五問

1. **狀態放哪**:一致,理由成立。`_ChoiceCsRun` 現有的 `warm`、`info[cmd]` 都是「這一組(一棵樹加一個平台加模組資料夾)的跑法現場」,而且 `cmd_guard_kill` 每進一組就新建一個(`/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:35022`)。「上一次建的是哪份壞版」跟著組走、換組就空,方向保守。`mstate` 記的是還原後修改時間沒錯開的檔,是樹的屬性,所以放在樹上(`lumos:32646`、`35023`)。設計不去動 `mstate`,只在壞法那一步用寫檔後算出的 `mt_ok`,這個分工對。壞法專用新入口加「基準、暖身只負責清記號」也跟 `run`、`baseline` 的現有分工相容。
2. **語言特有的東西放哪**:屬既有的那一種做法,不是新的。`_choice_cs_cmd_problem` 把 `--no-build`、`--no-restore`、`--blame-*` 的選項名寫死在 C# 專屬的模組常數裡(`lumos:34777-34812`),語言表那一列(`lumos:97565-97626`)只放跑法差異欄位。`dotnet test` 與 `--no-build` 的樣式也放在 `_choice_cs_*` 這一族、`_ChoiceCsRun` 的方法裡,跟這個放法一致。「查表、不寫死語言名」那句註解講的是配方檔的讀法(`lumos:35080`),跟這裡無關。設計沒必要為此新增語言表欄位。
3. **找選項整詞**:界線沿用 `_CHOICE_CS_OPT_L`、`_CHOICE_CS_OPT_R`(`lumos:34782`),這一點不是另寫一套。但專案裡已有認 `dotnet` 這個詞的 `_DOTNET_CMD_RE` 與 `_dotnet_cmd_hit`(`lumos:34175-34187`),設計沒提到。細節見 a1。
4. **關掉的開關**:不完整,見 a2。既有的 `LUMOS_SKIP_CHOICE_MERGE`、`LUMOS_SKIP_CHOICE_INFECT` 都是在 `_choice_kill_body` 頂層讀一次(`lumos:102075-102077`,只認 `1`),並配對應的指令旗標 `--no-merge`、`--no-infect`,旗標也轉給分片子程序(`lumos:101684`)。關掉時會留痕:run 事件記 `infect off`、`merge_off`。測試總檔的 `_isolate_environment` 會清掉所有 `LUMOS_SKIP_*`,所以不用另外登記名單。設計只抄了「只認 1」,漏了旗標、頂層讀取、留痕。
5. **測試的假 dotnet**:設計的新行為能擴充既有那一套,不必另寫第二支,但設計沒明說。`_CSR_DOTNET`(`/Users/enzo/harness/lumos-cs-build-once/scripts/test_lumos.py:185534`)已是薄包裝:用 `CSR_DOTNET_LOG` 記參數,再交給 `tests/run.py`。`run.py` 已經用 `CSR_STATE` 資料夾記基準次數,並用 `beh.json` 控制每個壞法的行為,包括 `notrx`。「不帶旗標時存下原始檔、帶 `--no-build` 時只看存下的那份」可以在包裝層加,放在 `CSR_STATE` 下,`CSR_DOTNET_LOG` 的紀錄照舊。S4 的「帶 `--no-build` 才不寫結果檔」需要在 `beh.json` 加一個新的鍵。這些都是在既有那一套上加,不是第二種做法。

## a1 認 `dotnet test` 的樣式沒說明跟既有的 `_DOTNET_CMD_RE` 的關係
severity: minor
blocking: 否 同樣是認字串整詞,只是少了一個共用,尚未造成第二套行為分歧
- spec 段落:範圍 2(沿用的五個條件之第四件)
引句:「展開後的指令裡恰好一處 `dotnet test`(整詞,前後界照開跑前檢查的寫法」
- 既有做法在哪:`/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:34175` 的 `_DOTNET_CMD_RE` 與 `:34182` 的 `_dotnet_cmd_hit` 已經在認指令字面裡的 `dotnet`、`dotnet.exe`、`…/dotnet`,並排除 `dotnet-sarif`、`mydotnet`、資料夾名 `dotnet/`。界線沿用 `_CHOICE_CS_OPT_L`、`_CHOICE_CS_OPT_R`(`:34782`)沒問題,這兩個本來就給「找選項名」用。但 `dotnet` 與 `test` 之間隔空白的整詞比對,會變成第三種認 dotnet 的寫法。
- 建議:設計寫明是在 `_DOTNET_CMD_RE` 的前界之上再接 `\s+test`,或寫明為什麼不能用。`--no-build` 這個字也要共用 `_choice_cs_cmd_problem` 那個字面,不要另放第二份。

## a2 關掉的開關漏了指令旗標、頂層讀取與留痕
severity: minor
blocking: 否 只漏了既有規矩的配套,不影響判定結論
- spec 段落:範圍 2(第五件)與〈依據來源〉的「關掉用環境變數」那一列
引句:「環境變數 `LUMOS_SKIP_CHOICE_CS_REUSE` 不是 `1`。」
- 既有做法在哪:`/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:102075-102077` 在 `_choice_kill_body` 頂層讀環境變數,合併 `--no-merge` 旗標後當參數往下傳;`:101684` 把旗標轉給分片子程序;`:99110` 附近記 `infect:on|off`,合併則記 `merge_off`。設計寫「同一種寫法」,但只有環境變數、沒指定在哪一層讀、沒有指令旗標、關掉或開著都不留痕。
- 這份設計自己的 RETIRE-IF 與〈回退〉靠「開著與關掉的判定不同」這種回報來判斷要不要撤。帳裡沒記該次有沒有沿用,事後就查不出哪一筆是沿用跑的。
- 建議:寫明在 `_choice_kill_body` 頂層讀一次(只認 `1`),再下傳給 `cmd_guard_kill`;補 `--no-reuse-build` 之類的旗標與環境變數同義;run 事件記一個沿用開、關或沿用次數的欄位。

## a3 假 dotnet 要擴充哪一支沒寫明
severity: minor
blocking: 否 既有那一套能擴充,不需另寫第二支,只是設計沒指出
- spec 段落:預期值表 S2
引句:「假 dotnet 自己記建置狀態:不帶 `--no-build` 時把當下的原始檔內容存成「上一次建置的版本」」
- 既有做法在哪:`/Users/enzo/harness/lumos-cs-build-once/scripts/test_lumos.py:185534` 的 `_CSR_DOTNET` 加 `:185567` 的 `_CsrBox`、`CSR_STATE`、`CSR_DOTNET_LOG`,以及 `tests/run.py` 的 `beh.json`。設計沒說是擴充這一套,實作者可能另寫一支新的假 dotnet。
- 建議:在計劃加一句「擴充 `_CSR_DOTNET` 包裝與 `tests/run.py`,狀態存 `CSR_STATE`,`--no-build` 的行為用 `beh.json` 新鍵控制」。
