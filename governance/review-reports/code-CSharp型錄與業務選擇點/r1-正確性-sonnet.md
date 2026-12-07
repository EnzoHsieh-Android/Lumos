severity: minor

我逐個重現了規則行為:跑 ast-grep 實測、跑 `-k cs_choice_fix6` 的 45 條測試(全過),並把 22 列的型錄、規則檔和樣本的列號與內容對過一遍。結果只有一個 minor,沒有 major 或 blocker。

## c1
severity: minor
blocking: 否
引句:「if not any(n in os.environ for n in _CHOICE_RUN_ENV_USER_FIRST.get(k, ()))}」
file: `scripts/lumos:29843`
- 場景:使用者環境把 `DOTNET_GCHeapHardLimit`(或 Percent、`COMPlus_` 前綴)設成空字串,例如 wrapper 寫了 `export DOTNET_GCHeapHardLimit=`。
- 結果:`n in os.environ` 對空字串也成立。我用 `DOTNET_GCHeapHardLimit=` 實跑,工具帶的 `run_env` 只剩 5 個鍵,堆積上限不再蓋。
- 影響:.NET 把空值當沒設,實際沒有上限,刪陳述類壞法會一路吃記憶體到逾時,正是這條要擋的情形。
- 修法:判斷改成 `os.environ.get(n, "").strip()` 有值才算已設。
- 測試缺口:`t_cs_choice_fix6_gc_limit_aliases` 只驗四個名字設成 "14" 的情形,沒驗空字串。

## pitfalls manifest
r1-manifest.json 我沒另外逐條讀,只對 diff 本身做了正確性檢查。

## 圖譜鏡頭
- 鏡頭文字開頭兩行寫「query 品質閘:文本為檔頭雜訊/過短,L 臂靜默」,殘留與外部碼表兩段也寫「算不出來」「中止」。所以最後那條「殘留問答有沒有換編號」我無從核對,也沒有新增殘留可查。
- 固定席節點只列出名單:`guard-kill`、`bound-tests-gate`、`test-quality-cli`、`csharp規則包`、`lumos-cli-read` 等。
- 對照結果:
  - `test_quality.junit` 把 LookupError 轉成 `JUnitRejected('report_unparseable')`。它是 ValueError 子類,既有呼叫端的例外組都接得住,`_secev_junit_facts` 先接 JUnitRejected。
  - `_TEST_QUALITY_BUNDLE_DIGESTS` 的 `test_quality.py` 雜湊與 `shasum -a 256` 實算一致,是 `91ec7f41…`。
  - guard-kill 的兩條 INVARIANT(rc 優先序、`--json` 純度)沒有被碰到。
- 我試了 15 種檔頭編碼:`foo`、`rot13`、`hex`、`base64`、`bz2` 等都被轉成拒收。`idna`、`undefined` 丟 UnicodeError,`punycode`、`utf-7` 丟 ValueError,仍是 ValueError 家族,呼叫端歸成 `report_malformed`,不會崩。

## 各鏡頭走查結果(無需另列 finding)
- **Serilog 乾行**:
  - 一至四段 ForContext 判乾,五段不判乾,`?.` 鏈和多行鏈也正確。
  - `Write` 要第一個引數是 LogEventLevel,`Write(level,…)`、`Write(logEvent)`、`other.ForContext…`、`MyApp.Log.Information`、自家 `SomeLog.Information` 都不算乾,方向是多挑。
  - `Log.Write(/*c*/ LogEventLevel…)` 引數內有註解時判不成乾行,方向也是多挑,罕見。
  - `Log.Information<int>(…)` 明寫泛型判不成乾行,但舊 regex 本來就不收,不是退步。
- **22 列新規則**:對上述寫法實測,命中的語法節點與型錄所述一致,壞法也編得過。
  - CS-52、CS-53、CS-55 的排除(運算式本體、lambda、單獨一句、鏈後接成員)都排對了。
  - `ThenInclude<…>` 明寫泛型多挑、`nameof` 與比較裡的 CS-61~63、`+=` 的 CS-56,都屬計劃載明的已知形狀。
  - CS-75 與 CS-59/73 的互斥成立;具名引數 `mode: MidpointRounding.ToZero` 改歸 CS-75,換成 AwayFromZero 仍編得過。
  - `CultureInfo.CurrentCulture.DateTimeFormat.X = 1` 的 CurrentCulture 換成 InvariantCulture 後,執行期會丟「唯讀」例外而被殺。這是極少見形狀,且測試多半會殺掉,不算 finding。
- **衍生資料一致**:型錄 22 列(48、50–56、58–65、67、68、72–75)與 api.yml 19 條加 sbr.yml 3 條一一對上,api.yml 檔頭列的號碼也對。
- **生效日**:`_choice_lang_live` 即 `_choice_lang_since(lang) <= _choice_today()`,與四處舊內聯比較等價。`_choice_push_switch` 先判 live、不 live 才取 `s` 印「被環境變數關掉」。生效日等於今天算生效(測試有守邊界)。
- **測試品質**:`t_cs_choice_fix6_live_lang_one_judge` 自己註明推送前提醒那一處「改回內聯比較行為相同,變異存活」。這是等價改寫,不是守衛缺口。

臨時目錄已用字面指令 `rm -rf /tmp/lumos-seat-work/code-CSharp型錄與業務選擇點/正確性-sonnet` 刪除,沒有改動 repo 內任何檔。
