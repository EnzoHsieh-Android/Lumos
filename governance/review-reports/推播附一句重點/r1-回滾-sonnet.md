severity: major

審查範圍:整份 spec 逐節讀完,並對照 `scripts/hooks/claude/impact-hook.py`、`scripts/lumos`、`scripts/scenario_probe.py` 查證。

**開關與旗標清單,逐一答「遇到舊版另一端」**

| 開關或旗標 | 另一端是舊版時 | 見 |
|---|---|---|
| 環境變數 `LUMOS_IMPACT_PUSH`(掛鉤讀) | 舊掛鉤不認這個變數,一律當 `name`。設 `off` 的人仍收到筆記名,沒有任何警告 | #1 |
| `lumos impact --key-lines` | 舊 lumos 的 argparse 不認這個旗標,結束碼 2,整次推播失敗 | #1 |
| JSON 鍵 `key_lines`、`key_lines_status` | 只有新 lumos 才有,舊掛鉤直接忽略,無害 | 無 finding |
| 探針跑一場函式的三個選用參數 | 舊呼叫端不給就走原樣,無害 | 無 finding |
| Claude 命令列的 `--include-hook-events` | 版本較舊的命令列會直接報未知選項,每場都起不來 | #1 |

1. 掛鉤與 lumos 版本不同步時,`line` 模式會讓整份推播消失
severity: major
   blocking: 是。照字面實作,掛鉤與 lumos 一旦版本錯開就會做出壞系統。
   引句:「只有掛鉤在 `line` 模式且不在冷卻窗時帶」
   - 這份 spec 只要求「等 1 到 3 合進主線並更新本機」,沒有版本握手,也沒有「帶旗標失敗就去掉旗標重試」。
   - 掛鉤找 lumos 的順序是:先 `which lumos`,再 `LUMOS_HOME`,再 `~/harness/lumos-toolchain`。見 file: `scripts/hooks/claude/impact-hook.py:319-330`。掛鉤與 lumos 本來就是兩份獨立安裝。
   - 重現:掛鉤是新版,PATH 上的 lumos 是舊版,環境變數設 `line`。命令列變成 `impact ... --ranked --key-lines`,舊 lumos 回結束碼 2。
   - `_run_impact` 把它記成 `("rc", 2)` 並回 None。見 file: `scripts/hooks/claude/impact-hook.py:1013-1015`。後果是這次連名單都沒有,冷卻標記被撤,同一會談還會注入一次失敗說明。
   - 回退段只寫「刪 `--key-lines` 與重點段」,沒有順序。先退 lumos、別台機器的掛鉤還在,而 `~/.zshrc` 或專案 `.claude/settings.json` 的 `LUMOS_IMPACT_PUSH=line` 還在,就是上述情形。
   - 反向:舊掛鉤搭新 lumos 時,環境變數被忽略。
   - 實驗:`off` 組實際收到筆記名,`line` 組退化成 `name`。篩題用的 `off` 組基準被污染,而 spec 只檢查 `name`/`line` 組的送達,不檢查 `off` 組沒有推播。
   - 實驗前也沒有冒煙驗證。舊命令列或舊掛鉤會讓 36 場篩題全部變成無效場,然後補跑。

2. 實驗結果是「量不出」時,spec 沒說拆不拆、拆哪些,孤兒測試與筆記沒有清單
severity: major
   blocking: 是。實作者無法判斷實驗落在最可能的結果時該怎麼處置。
   引句:「沒達到〈對照實驗怎麼判〉的門檻,就拿掉重點段與抽取程式」
   - 〈天花板〉自己寫 6 到 12 題「只看得出大差距」,沒過門檻要寫成「量不出」而不是「沒用」。「量不出」就是沒達到門檻,所以 RETIRE-IF 會把還沒被證明無效的功能拆掉。兩節互相矛盾。
   - REVISIT 又寫「跑、縮小,還是整案撤掉」,三條路沒有判準。
   - 一旦拆,spec 沒有列出會留下的孤兒:
     - 測試:S4、S5、S6、S7、S8、S9 綁的 `t_key_lines_*`、`t_push_key_line_sanitized`、`t_push_line_additive_and_total_cap`。
     - 實驗工具與探針:`push_ablation.py`(S10、S11 的 `line` 組與判定門檻)、探針新增的三個選用參數。
     - 題庫與筆記:`governance/scenarios/` 的 12 題與判定程式、三篇家筆記、手冊、〈合約候選〉那一句。
     - 抽取程式:新寫的 `PITFALL:`/`RULE:` 抽取。
   - 「只留不推與只推名字兩檔」之後,`LUMOS_IMPACT_PUSH=line` 變成什麼,spec 沒說。依「看不懂的值當 `name`」是靜默降成 `name`,而 `push_ablation.py` 的 `line` 組會悄悄變成跟 `name` 一樣。

3. 送達判定跟「不硬湊」互斥,而且沙盒裡讀不到未 commit 的筆記
severity: major
   blocking: 是。依字面實作會得到系統性偏誤的實驗,且成本被低估。
   引句:「當 `line` 組某場的紀錄裡沒有重點段、`name` 組沒有推播段,應記成沒送到而不是沒違規」
   - 範圍 2 規定沒命中就不選、不湊。因此「抽取器合法地回空」的場次,在 S11 會被判成沒送到、無效、補跑。補跑後仍空就記缺。
   - 結果是 `line` 組只剩抽取器剛好有命中的題。違規率比的不再是同一批題,偏向抽取器好用的題。
   - 先篩只看 `off` 組 3 場都沒違規,不檢查抽取器對該題是否有輸出。
   - 沙盒會把來源未 commit 的改動 `git add -A` 成一個 probe 快照。見 file: `scripts/scenario_probe.py:861-866`。
   - 而 `_lens_trusted_ref` 讀的是 HEAD 與主線的分叉點,也就是快照之前的版本。見 file: `scripts/lumos:76163`。
   - 所以題目依賴的、來源裡還沒 commit 的新 PITFALL 筆記,名單看得到、重點句永遠空。這等於 `line` 組失去內容,卻只被記成沒送到。
   - 引句「來源要是停在主線的完整 clone」只要求停在主線,沒有要求工作樹乾淨、筆記已進主線。
   - 補跑次數沒進成本。「最多約 216 場」把無效場補跑排除在外。

4. 「沒有改到檔」被排除並補跑,讓完成率閘擋不住它要擋的失敗
severity: major
   blocking: 是。有效/量不出的判定公式本身壞了。
   引句:「撞用量上限、逾時、沒有改到檔、`name` 與 `line` 組的紀錄裡找不到推播,都不算分、補跑」
   - 完成率閘「不低超過 10 個百分點」的用意,是抓「重點句讓 AI 因為看到合約而不敢改檔」。
   - 這種場次落在「沒有改到檔」,被當無效、不進分母、補跑。重點句造成的拒改被同一條規則洗掉,補跑一次仍無效才記缺。
   - 結果是 `line` 組的完成率看起來沒掉,違規率分母也被挑過。
   - S10 的預期值「沒改檔回已完成、分母 2」把這個行為寫成了規格。

5. 放寬守衛沒有留痕,而且記載的放寬範圍比實際窄
severity: major
   blocking: 是。守衛面合約缺少可驗證的痕跡,事後無法追查。
   引句:「開啟重點的唯一入口是環境變數,lumos 自己的專案設定檔不能開啟它。」
   - 實際的入口不只環境變數:〈重開的舊裁定〉自己承認專案 `.claude/settings.json` 可以設環境變數,使用者信任後就生效。
   - 〈合約候選〉那句只寫 lumos 自己的專案設定檔,沒覆蓋這條路。S2 的測試只驗 `.lumos/*.json`,不驗設定檔設的環境變數。
   - 一次注入被照做後,事後找回的資訊不足:
     - 注入框只印筆記名加截斷後的核心句。
     - 不印來源版本(分叉點 sha)、條目種類(INVARIANT/PITFALL/RULE)、是否被截斷。
     - `[出處:]`、`[applies:]` 都被拿掉,不同條目可以有相同核心句。
   - 掛鉤端只有 `_mark_event`,而它只記失敗。見 file: `scripts/hooks/claude/impact-hook.py:847`。
   - spec 沒有要求把「這次推了哪些句、讀哪個 sha、模式從哪來」寫進任何本機紀錄。
   - 結果是同一支檔被一個壞句子引導出問題後,看不出是哪一篇哪一條、哪一版筆記造成的,也看不出是不是被專案設定檔打開的。
   - 注入框的標題與狀態也沒標示本次是 `line` 模式。

6. 標題把合約與 PITFALL 都寫成「以程式碼為準」,跟專案對合約的定位衝突
severity: minor
   blocking: 否。只是一句標題字串,不影響其他部分的實作。
   引句:「這支檔最相關的幾句(筆記原文,可能過時,以程式碼為準)」
   - `CLAUDE.md` 第 3 條明寫:INVARIANT 這類合約行與齊備的 RULE 有挑戰程式碼的效力,「以程式碼為準」只用在線索。
   - 範圍 2 選的條目含 INVARIANT、IRREVERSIBLE、CHECKPOINT。標題一句話要模型把它們全部讓位給程式碼,等於被推播自己削弱合約。
   - 這條建議改成兩種條目分標。

7. S6 預期值表沒有練到「家的合約不命中也選」那個例外
severity: minor
   blocking: 否。例外條款是少數情形,漏測不會讓整體設計出錯。
   引句:「同內容的合約放在 about_code 列了 `pay.py` 且正文寫出路徑的筆記」
   - 條款文字:沒寫目標檔、也沒有共用識別字,但它是這支檔的家的合約條目時應選。
   - 表格裡的輸入「正文寫出路徑」,本來就會被路徑規則選上,沒走到例外分支。
   - 實作者漏掉例外,S6 的測試仍會綠。

8. 識別字比對沒有停用詞,4 字元門檻會被常見字命中
severity: minor
   blocking: 否。spec 自己把 4 標為未校準的起始值,會由實驗檢驗。
   引句:「識別字=英文字母或底線開頭、後接英數或底線、總長 4 以上,不分大小寫;中文不算。」
   - 這次編輯的內容是 Python 或 Kotlin 程式文字,幾乎必含 `self`、`None`、`return`、`path`、`file`、`name`、`list`、`true`。
   - 筆記條目裡只要提到這些常見字(例如「`path` 含空白時…」),就算「共用識別字」而入選。排序又先比命中個數。
   - 重現:改一支 `.py`,條目只含 `path`、`file`,卻會壓過真正提到 `charge_total` 的條目。
   - 查詢字串本身另有上限,Write 全文每段只取 8000 字、最多 512 個不同詞,後段定義的識別字不會參與比對。見 file: `scripts/hooks/claude/impact-hook.py:463-522`。

9. 多檔累計 3 句與單行處理,沒對上掛鉤現有的結構
severity: minor
   blocking: 否。多檔修補是少數路徑,且是附加內容。
   引句:「一次改多檔(只有 Codex 的修補會)時,由掛鉤在這一次執行裡累計,全部合計最多 3 句。」
   - `_impact_for_file` 回傳的是已框好的字串,`_query_files` 逐檔各自成框。見 file: `scripts/hooks/claude/impact-hook.py:960-962`。
   - 要跨檔累計,得先改成回結構化資料。spec 沒說誰先吃額度(第一檔吃光、後面檔沒分)、跨檔同一篇同一句是否去重。
   - 每個框各放一段「必看之前」的重點,3 檔就是 3 個框。
   - `_plain_label` 預設 `cap=120`。見 file: `scripts/hooks/claude/impact-hook.py:546`。spec 的 200 字不會自己生效,不傳 cap 會在掛鉤端被切成 120。
   - 每檔 2 秒預算乘上檔數,也沒對上 `APPLY_PATCH_BUDGET_SEC`。

10. 環境變數殘留會改掉既有探針的每週基準
severity: minor
    blocking: 否。只影響本機基準的解讀。
    引句:「三組只差 `LUMOS_IMPACT_PUSH`」
    - `_git_env()` 把 `os.environ` 整份往下傳。見 file: `scripts/scenario_probe.py:612-621`。
    - 機器上若有人在 shell 設了 `LUMOS_IMPACT_PUSH=line` 或 `off`,既有的每週探針與其他組別都會在該模式下跑。
    - 環境指紋看的是 init 與掛鉤名,不含這個變數。見 file: `scripts/scenario_probe.py:373-402`。每週警報分不出「規矩變了」與「環境變了」。
    - 新工具三組要各自明確設值,S10 有守;既有探針路徑預設該把它拿掉或固定成 `name`。

11. 三組原始輸出的存放與清理沒寫
severity: minor
    blocking: 否。只是本機暫存的資源釋放。
    引句:「額外環境變數、要不要輸出掛鉤事件、原始輸出存到哪」
    - 最多約 216 場,每場一份含完整注入文字與模型輸出的 stream-json。spec 只寫「判完立刻刪沙盒」,沒寫原始輸出何時刪、放哪。
    - 這些檔會一直留在本機,而且帶有筆記原文。

已讀、無 finding 的節:〈為什麼〉、〈不做〉、〈依據來源〉、〈審計修正紀錄〉。

最嚴重等級 major,blocking 共 5 條。
