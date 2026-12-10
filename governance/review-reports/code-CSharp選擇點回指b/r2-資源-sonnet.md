severity: major

我的資源席第 2 輪結論:找到 1 條 major。這條不是修補造成的,是原本設計就沒有、修補前後行為相同。其餘修補處行為都對。臨時目錄已刪(`rm -rf /tmp/lumos-seat-work/code-CSharp選擇點回指b/資源-sonnet`)。

## Finding

**1. C# 壞法測試的記憶體沒有上限,會一路吃到逾時**

severity: major
- blocking: 是
- 歸因:有證據的原有漏查。修前 07e659930c 與修後 beffb40f62 跑同一個案例,結果相同。兩版的 `scripts/lumos` 裡都沒有 `GCHeapHardLimit`(grep 計數 0:0)。
- 引句:「"run_env": {"MSBUILDDISABLENODEREUSE": "1", "DOTNET_CLI_USE_MSBUILD_SERVER": "0", "UseSharedCompilation": "false",」
- file: `scripts/lumos:84318`(`_CHOICE_LANGS["csharp"]["run_env"]`)、`scripts/lumos:29419`(`_kill_run` 沒有記憶體守衛)、`scripts/lumos:83052`(只有 ast-grep 有 1GB 上限)
- 失敗場景:壞法是「刪陳述」類,例如拿掉 `i++`,而迴圈裡有 `list.Add(...)`。testhost 就一路配置記憶體,直到逾時才被收掉。逾時是 max(基準×5, 下限, 暖身耗時),最長可到 600 秒。Kotlin 那邊 Gradle 測試工作程序預設堆積只有 512MB,所以不會碰到這件事。.NET 預設沒有堆積上限。
- 最小重現(我把自己的測試上限設成 2GB,避免傷到機器):在 xunit 專案裡放一個一路配置 64MB 區塊的測試,走 `_ChoiceCsRun.run("dotnet test --no-restore --filter Leak", proj, 25)`。
  - 修前:25 秒逾時才收,testhost 尖峰 2152MB。
  - 修後:同樣 25 秒逾時,尖峰 2153MB。
  - 速度:1.0 秒時 76MB,2.2 秒時 2151MB,約 1.7GB/秒。沒有 2GB 上限的真壞法會在逾時前把 32GB 吃完。
- 建議修法與驗證:`run_env` 加 `DOTNET_GCHeapHardLimit`。
  - 加上 `0x20000000` 後,同一個測試 1.4 秒就失敗(trx 記 `LeakTests.Leak Failed`),testhost 只用 67MB。
  - 有編譯的正常跑法在 `0x80000000`(2GB)下仍通過(rc 0,`Tests.Quick Passed`)。

## 三問

**① 原問題的修復效果**

| claim | input | before | after | 歸因 |
|---|---|---|---|---|
| G2 剝字串改線性(case_source:`r2-behavior-cases.md` G2) | `_cs_strip_spans` 吃 100000 個 `$` 或 `@` | `$` 25.08 秒、`@` 38.32 秒、`$@` 混合 31.82 秒 | 0.00 秒 | 修復有效 |
| G4 兩次 dotnet 之間查停止(G4) | 停止旗標一開始就真,量基準 | 跑 2 次 dotnet,沒丟 `_KillHalt` | 跑 1 次,丟 `_KillHalt` | 修復有效 |
| G7 符號連結不讀(G7) | 結果資料夾含指向資料夾外的 `link.trx`、一般 `ok.trx`、子資料夾 `ok2.trx` | 讀到 3 份(連結被跟隨) | 讀到 2 份 | 修復有效 |

- G2 另量了 17 種病態輸入:長 `'`、未收尾字串、長空白、深巢狀等。修後在 80 萬字元下仍是線性。
- G7 的符號連結資料夾兩版都不跟隨,Python 3.14 的 rglob 不跟隨符號連結。

**② 修補處的正常、錯誤與相鄰呼叫路徑**

- **G4 正常路徑**:停止旗標一直是假時,暖身加基準仍是 2 次 dotnet,修前修後相同。
- **逾時**:用真的 `dotnet test` 掛住的測試,逾時 12 秒後 `scratch` 目錄空了,沒有新的 dotnet、testhost、VBCSCompiler 殘留(`_ChoiceCsRun.run`)。
- **正常路徑**:正常跑與強制重新編譯都沒有殘留程序(`_ChoiceCsRun.run`)。
- **第一個終止訊號**:`_situation_rule_signals` 轉成 KeyboardInterrupt,`_kill_run` 收掉程序群組,結果資料夾已刪,沒有殘留。
- **第二個終止訊號**:`_situation_rule_force_exit` 會收 `_KILL_RUN_LIVE` 並 `os._exit`。我沒能做出「第二個訊號正好落在收尾中」的案例。兩個 SIGTERM 連送時,Python 把同號訊號合併成一次,收尾太快就結束了。這一段未判定。
- **ast-grep 1GB 上限**:8000 行 `a > b ||` 長鏈在約 1.1 秒內被收掉,報「用的記憶體超過 1024MB,已停掉」,沒有殘留程序(`_choice_sg_run`)。2000 行的鏈被檔案大小上限擋下(SIGXFSZ,回 -25),也當作算不出來。
- **結果檔讀取上限**:8 份各 8388374 位元組、共約 800k 筆結果的結果檔,讀完 1.99 秒、約 201MB;`_choice_cs_no_result` 單次約 0.4 到 0.95 秒(`_choice_trx_read`)。
- **選擇點掃描函式**:`_choice_dead_cover`、`_choice_enclosing_decls`、`_choice_strip`、`_kt_sit_levels` 在 2.2MB、10 萬行、40 萬行、單行 50 萬個 `[` 等輸入下都在 0.4 秒內。`_CS_COMPILE_ERR_RE` 在 256KB 的 9 種病態輸入下都不到 0.01 秒。
- **綁定測試**:`guard_kill_rc_precedence`(4 通過)、`guard_kill_json_purity`(6 通過)、`cs_choice_r1fix`(65 通過)、`cs_choice_run`(97 通過)全綠。

**③ 新發現在修前修後各是什麼**:見 Finding 1,兩版相同,屬原有漏查。

## pitfalls manifest 四條

這四條都不是真隱患,全是誤報,都用 `with` 確定關閉。

- `scripts/lumos:28388`:`_kill_src_read`
- `scripts/lumos:28399`:`_kill_src_write`
- `scripts/lumos:31071`:還原寫回的 `with open(t,"wb")`
- `scripts/lumos:83066`:`_choice_sg_rss` 讀 `/proc`

## 圖譜鏡頭

- **guard-kill 的兩條 INVARIANT**(rc 優先序、`--json` 純度):不受影響。新增的停止檢查只丟 `_KillHalt`,最外層照既有方式吞掉,後面只是少幾列,不改 rc 規則。新增的提示都走 stderr。上面綁定測試實跑通過。
- **bound-tests-gate、lumos-cli-read、測試假綠形態、design-loop**:本席範圍內沒看到破壞它們的宣稱。
- **殘留段**:鏡頭自己寫「算不出來」,我沒有翻 `residual-index.json` 與治理帳。這一段未判定。

## 本案特定鏡頭

- 兩段式中斷:choice-kill 第一個訊號只記旗標,不收正在跑的 dotnet(`st.defer = True`)。要等那一支跑完,最長 600 秒,第二個訊號才強制收。這是設計,不是漏洞。
- 結果資料夾:每一條出口(正常、逾時、中斷)都有 `shutil.rmtree`。第二個訊號強制結束時,資料夾留在隔離工作樹上層暫存目錄,由一天後的清殘骸收。

## 未驗範圍

- 沒量到 `_kill_run` 在 `Popen` 回傳後、`try:` 之前被 KeyboardInterrupt 打斷會留下孤兒的窗口。這段是原有程式,修補沒碰,窗口只有幾個位元組碼,我沒造出案例。
- `_choice_changed` 一次把全部改到的檔讀進記憶體,沒有總量上限,只有單檔 4MB 上限。這段是原有行為,我沒實測。
- 推送前掃描有 30 秒總時限。ast-grep 整批輸出超過 64MB(約 7 萬個命中)時整批作廢、退回逐檔掃,1000 個合成檔(每檔約 30 個類別)就會觸發。我合成的 3000 檔案例花了 114 秒,逾時後的檔記「沒檢查到」,是擋下而不是放行。真實專案的命中密度我沒量。

severity 總結:max severity = major
