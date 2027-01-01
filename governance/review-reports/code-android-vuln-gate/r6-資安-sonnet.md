severity: major

第一部分(資安)只有兩件次要的漏網。第二部分有一件重大:一處修補拿掉後,測試照樣全綠。程式現在的行為是對的,缺的是守它的測試。

# 第一部分:資安

逐類結果:
- ①提示注入:見 S1。
- ②讀寫與執行越界:已看,無。
- ③一步就能繞過的守衛:這次修補本身已看,無。

### S1 一個還沒修的缺口
severity: minor
blocking: 否
依據: repro: 原文暫存本機
```
(刪節:輸出暫存本機)
```
歸因:有證據的原有漏查

(這一段刪節過:講的是一個還沒修的缺口怎麼發生,原文暫存本機,指紋見 r3-r7-原文指紋.md。Oreo 代裁,待主人複核。)

### ② 合併指令印出的步驟名
已看,無。
- `not_run_here` 印的名字全部來自程式裡的常數 `GATE_STEPS`。
- 流程檔內容只拿來做「有沒有這一行」的比對,不會被印出來。
- 所以流程檔塞什麼都進不了這句話。

### ③ 修補有沒有開新的洞
已看,無。沒有新的讀寫、執行或環境變數入口。

# 第二部分:其餘修補的正確性

(`scripts/merge_pr.py` 與它的測試歸另一席。)

### C1 一個還沒修的缺口
severity: major
blocking: 是
依據: repro: 原文暫存本機
```
(刪節:輸出暫存本機)
```
歸因:未判定

(這一段刪節過:講的是一個還沒修的缺口怎麼發生,原文暫存本機,指紋見 r3-r7-原文指紋.md。Oreo 代裁,待主人複核。)

### C2 一個還沒修的缺口
severity: minor
blocking: 否
依據: repro: 原文暫存本機
```
(刪節:輸出暫存本機)
```
歸因:有證據的修復回歸

(這一段刪節過:講的是一個還沒修的缺口怎麼發生,原文暫存本機,指紋見 r3-r7-原文指紋.md。Oreo 代裁,待主人複核。)

### 守雲端步驟的測試:改壞九種
只呼叫 `_ci_test_tools_problems`,另外用 `read_workflow` 對同一份改壞的流程檔試讀。

| 改壞法 | 這支守衛 | `read_workflow` |
|---|---|---|
| 指令改成 `true`、原指令留在註解 | 紅 | 擋下 |
| 環境變數換名 | 紅 | 讀得過 |
| 整步搬到 `shards` | 紅 | 讀得過 |
| 指令尾巴加 `\|\| true` | 綠 | 擋下 |
| 指令前加 `echo` | 綠 | 擋下 |
| 測試名尾巴加字 | 綠 | 擋下 |
| `gates` 整個工作加 `if: false` | 綠 | 擋下 |
| `gates` 整個工作加 `continue-on-error` | 綠 | 擋下 |
| 步驟加自訂 `shell` | 綠 | 擋下 |

- 守衛沒抓到的六種,`t_merge_pr_reads_real_workflow` 讀真流程檔時都會丟 `Stop`。這是讀碼推得,該測試我沒有實跑改壞版。
- 九種裡沒有兩邊都漏的,所以不列發現。

### 筆記與計劃的新句子
- `合併指令` 新段落、計劃的第 5 輪那行,跟我讀到的程式一致。
- 第 5 輪的條數(5 條、折 3、放行 1、重現不到 1)我沒有核對,依指示沒讀那輪卷證。

# 證據包與圖譜
- 誤報: E849b47a95498, Ef0676b7270bf 理由:兩處的檔案讀取都在 `with` 裡,資源有關。
- `secret-scan` 有 1 支太大或讀不到的檔沒掃,是哪一支我沒查。
- 固定席合約:這次修補沒碰到 `bound-tests`、`guard kill` 回傳碼、re-inject 邊界這幾條合約的程式路徑。

# 未驗範圍
- 沒跑整套測試,也沒跑 `gradle`、`dotnet`。
- (刪節:還沒修的缺口,原文暫存本機)
- 整條分支 `3c87cf6f..e61d4c4c` 只當上下文,沒有逐段審。

# 現場
- 我的臨時目錄 `/tmp/lumos-seat-work/code-android-vuln-gate/資安-sonnet` 已刪。
- 三次故意改壞造成的紅測試可能留下現場,我沒刪:
  - `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-vofvec89`
  - `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-fnmplqdm`
  - `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-mg74x4j9`

最高等級:major
