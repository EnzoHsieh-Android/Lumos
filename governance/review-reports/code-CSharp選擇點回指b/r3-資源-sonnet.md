severity: minor

# 第 3 輪資源席報告:修補 33024f98e 對 beffb40f6(只審 r3-repair-L.patch)

白話結論:這輪修補沒有 major 以上的洞。GC 堆積上限真的能在上限處把吃記憶體的測試停掉,一般專案在上限下照常編譯和通過。我找到 2 條 minor:一條是修補自己引入的(只認一個變數名),一條是原本就有的(輸出全讀進記憶體)。

我在臨時目錄用真的 dotnet 9.0.117 驗證,所有 dotnet 指令都帶 `MSBUILDDISABLENODEREUSE=1 DOTNET_CLI_USE_MSBUILD_SERVER=0 UseSharedCompilation=false`。修前、修後的 scripts 各從提交取出一份,載入後對同一輸入比對。

## 鏡頭 0:GC 堆積硬上限

① 上限生效。上限設 `80000000`(2GB,我自己的測試用小值),測試一路配置 100MB 陣列:
- 測試內的執行緒在 25ms 內得到 OutOfMemoryException,trx 記 Failed,沒有吃到逾時。
- 背景執行緒吃記憶體時,testhost 在 0.8 秒內以 `Test host process crashed : Out of memory.` 中止,trx 仍寫出。
- 在 `Console.WriteLine` 無限迴圈的測試上,2.4 秒內被上限停掉。

② 一般專案照常編譯。
- 6 萬個類別的生成檔,不設上限編譯 23.2 秒、最大常駐記憶體 3.0GB;設 4GB 上限(`100000000`)是 21.9 秒、2.9GB,兩邊都成功。
- 上限壓到 512MB(`20000000`)才失敗,訊息是 `error : Out of memory.`。
- 這行不符合 `_CS_COMPILE_ERR_RE`(要 `.cs(行,欄): error CSxxxx`)。壞法造成編譯器 OOM 時,結果檔缺席會走 `_choice_cs_no_result` 判成 error,不會誤判存活或被殺。

③ 使用者已設的值有保留。同一輸入(`DOTNET_GCHeapHardLimit=80000000`):

| 版本 | 子程序環境裡的 `DOTNET_GCHeapHardLimit` |
|---|---|
| 修前 | 不帶(只剩 UseSharedCompilation 等) |
| 修後,使用者沒設 | `100000000` |
| 修後,使用者設了 | 不帶,維持使用者的值 |

把 `scripts/lumos` 裡 `if not (k in _CHOICE_RUN_ENV_USER_FIRST and k in os.environ)` 這個條件拿掉,測試 `t_cs_choice_fix5_gc_heap_limit` 會紅,所以這道守衛有被測試咬住。

## Finding 1

severity: minor
blocking: 否
引句:「_CHOICE_RUN_ENV_USER_FIRST = frozenset({"DOTNET_GCHeapHardLimit"})」
file: `scripts/lumos:29582`、`scripts/lumos:84326`
歸因:有證據的修復回歸(修前工具不帶任何 GC 上限變數,修後才蓋)

- **情境:** 使用者為了大型方案,用 `DOTNET_GCHeapHardLimitPercent=90` 或舊名 `COMPlus_GCHeapHardLimit` 調大上限。
- **問題:** 「使用者已設就不蓋」只認 `DOTNET_GCHeapHardLimit` 這個名字。修後工具照樣帶 `DOTNET_GCHeapHardLimit=100000000`。
- **實測(記憶體上限是我的測試用小值,單位:一次配置 1GB 的測試):**

  | 設定 | 結果 |
  |---|---|
  | 只設 `Percent=1`(約 340MB) | 失敗 |
  | `Percent=1` 加 `DOTNET_GCHeapHardLimit=100000000` | 通過,使用者的 Percent 被蓋掉 |
  | `COMPlus_GCHeapHardLimit` 設 512MB 加 `DOTNET_GCHeapHardLimit` 設 4GB | 通過,COMPlus_ 的值被蓋掉 |

- **後果:** 需要超過 4GB 的方案,基準會變紅。輸出尾端有 OOM 字樣,但 `scripts/lumos` 沒有任何一處提示「自己設 `DOTNET_GCHeapHardLimit`」。
- 之所以不到 major,是因為不會判錯、只會多報基準不綠,而且使用者可以用正確的變數名繞過。
- 修法方向:`_CHOICE_RUN_ENV_USER_FIRST` 的判斷也看 `DOTNET_GCHeapHardLimitPercent` 與 `COMPlus_GCHeapHardLimit`。

## Finding 2

severity: minor
blocking: 否
引句:「txt = buf.read()」
file: `scripts/lumos:29461`、`scripts/lumos:29470`(`_kill_run` 逾時與正常兩條出口)
歸因:有證據的原有漏查(修前修後程式相同,r3 補丁只改了 docstring)

- **問題:** 輸出先整份寫進暫存檔,再整份讀進記憶體,`_kill_cap` 在讀完之後才截。
- **實測:** 以 `_kill_run("yes", ".", 2)` 跑 2 秒,修前 Python 最大常駐記憶體 5072MB,修後 4474MB。逾時越長記憶體越大。
- ⚠ **C# 走不到:** 我試了 `Console.WriteLine` 與 `Console.OpenStandardOutput()` 兩種灌法,都被 testhost 吸收。前者被 GC 上限在 2.4 秒內停掉,後者 12 秒逾時時外層輸出只有 252 字元。所以這條對 C# `dotnet test` 沒有具體場景,主要影響 Kotlin 與一般 guard kill 共用的路徑。

## 原問題三問

**① 原問題修復效果的行為證據**

| 組 | 同一輸入 | 修前 | 修後 |
|---|---|---|---|
| G1 repair | 使用者沒設上限,看子程序環境 | 沒有該變數 | `100000000`,吃記憶體測試在上限處失敗 |
| G2 repair | `<?xml version="1.0" encoding="foo"?><TestRun/>` 的 trx | `_choice_trx_read` 丟 LookupError | 回空結果,不丟例外 |
| G2 preserve | 同一資料夾放一份正常 trx | 修前會被壞檔的例外擋住,拿不到證據,未判定 | 正常那份讀到 2 筆(Hog Failed、Ok Passed) |
| G4 repair | 宣告 C# 平台、C# 未生效,改 .cs 與 .java | .java 那行寫「只看 Kotlin、C#」 | 寫「只看 Kotlin」 |
| G4 preserve | C# 已生效 | 寫「只看 Kotlin、C#」 | 逐字相同 |

G3(Serilog 的 CA-1 規則)與 G5(說明字串)不屬資源範圍,我沒有驗,留未判定。

**② 修補處的正常、錯誤與相鄰路徑**
- 使用者已設值、未設值兩條路都成立(見鏡頭 0③)。
- 讀結果檔的 LookupError 修補沒有擋住正常檔。
- `-k t_cs_choice_fix5` 跑出 16 個全過,`-k t_cs_choice_run_env` 跑出 48 個全過。
- ⚠ `t_cs_choice_run_env` 本機跑 68.2 秒,對 180 秒上限只剩 3 倍餘裕,機器忙時可能超時。這條不是 finding,只當環境提醒。

**③ 新發現的同一案例修前修後**
- Finding 1 是修補才引入的:修前沒有該環境變數,修後才有。
- Finding 2 修前修後相同。

## 中斷與清理(鏡頭 4)

- 兩段式有照做,第二個訊號沒有被吞掉(`_situation_rule_signals`,`scripts/lumos:82098` 一帶)。
- **第一個訊號:** 轉成 KeyboardInterrupt。`_kill_run` 收掉程序群組並 `wait`。`_ChoiceCsRun.run` 的 finally 刪結果資料夾,`_isolated_worktree` 的 finally 刪工作樹。
- **第二個訊號:** `_situation_rule_force_exit` 收程序群組、印出留下的工作樹路徑後 `os._exit`。
- **強制結束的留存:** 工作樹與暫存資料夾留給殘骸清理。`_ChoiceCsRun` 在 `scratch` 存在時(`cmd_guard_kill` 路徑下一律存在)把結果資料夾放在工作樹上層,所以會被一起清掉。
- **未動範圍的一個窗口(⚠ 僅記錄):** `_kill_run` 在 `Popen` 回來到 `try:` 之間約五行,KeyboardInterrupt 落進去時該程序群組不會被收。我沒有重現,不列為 finding。

## pitfalls manifest 四條

四條都是誤報:
- `scripts/lumos:28388`、`scripts/lumos:28399`:`_kill_src_read`、`_kill_src_write` 都是 `with open(...)`。
- `scripts/lumos:31076`:`with open(t, "wb")`。
- `scripts/lumos:83071`:`_choice_sg_rss` 的 `with open(f"/proc/..."`。

## 圖譜鏡頭

- **guard-kill:** 兩條 ★INVARIANT★ 是 rc 優先序與 `--json` 純度。這份 diff 只動 `_kill_run` 的 `extra_env` 註解、`_ChoiceCsRun.run` 的環境剔除和 `_choice_trx_read` 的例外清單,沒有改 rc 判定或 JSON 輸出,不影響。
- **其餘固定席節點:** 合約都不在這份修補的路徑上,判不影響。涉及的有 bound-tests-gate、lumos-cli-read、lumos-cli-lifecycle、design-loop、測試假綠形態。
- **殘留段:** 派工詞寫「算不出來」,我沒有翻 `governance/residual-index.json` 與 `docs/.governance-log.jsonl`,這段殘留逐條必答留未判定。

## 其他

- 清理:`rm -rf /tmp/lumos-seat-work/code-CSharp選擇點回指b/資源-sonnet` 已跑完,另刪了一份我自己測試紅時留下的 `gctl-run-` 暫存。
- 殘留程序:結束時有一支 VBCSCompiler(PID 12635,01:10:39 起、父程序是 1)。
- 我之後在同樣環境變數下跑兩次 build 與 test,沒有新增這類程序,所以應該不是這組變數失效。我不確定它是不是我的,沒有收它。

最高嚴重度:minor
