severity: clean

我沒有找到 finding。r2 這包修補的核心行為都用具體輸入走過一遍,修前與修後的差異也有實跑證據。

## 三問

**①原問題的修復效果有何行為證據**:有。修前版本只問環境變數名字在不在,空字串和空白都會讓工具不帶堆積上限。修後改為值去掉空白後非空才算已設。我在臨時副本把這一行改回 `n in os.environ`,`t_cs_choice_fix6_gc_limit_aliases` 紅 8 條(四個名字各設空字串與兩個空格)。原版跑 13 條全綠。

**②正常、錯誤與相鄰路徑是否仍成立**:成立。
- 四個名字都沒設時照帶 `100000000`,設 `14` 時不帶,設不相干的 `DOTNET_gcServer` 時照帶。這幾條都綠。
- 空白判定不影響工具自己帶的其他五個環境變數。`_CHOICE_RUN_ENV_USER_FIRST` 只有 `scripts/lumos` 兩處引用(定義與 `_ChoiceCsRun.run`),沒有別的呼叫端。
- 非空但無效的值(例如 `abc`)仍視為使用者已設,這是使用者自己的選擇。

**③新發現的同一案例在修前、修後各是什麼**:沒有新發現,見下表。

## 已驗主張(claim / input / expected / case_source / before / after / comparison / attribution)

| # | claim | input | expected | case_source | before | after | comparison | attribution |
|---|---|---|---|---|---|---|---|---|
| 1 | 空字串或空白視為沒設,工具照帶上限(repair) | 四個名字各設 `""` 與 `"  "`,子程序印 `${DOTNET_GCHeapHardLimit-unset}` | `GC=[100000000]` | `t_cs_choice_fix6_gc_limit_aliases` 新增八條 | 改回只看名字在不在:8 條紅,輸出 `GC=[]`、`GC=[  ]`、`GC=[unset]` | 13 passed | 同一輸入,修前紅、修後綠 | 有證據的修復效果 |
| 2 | .NET 9 把空白值當沒設 | 在臨時小專案(`dotnet` 9)印 `GC.GetGCMemoryInfo().TotalAvailableMemoryBytes`,`DOTNET_GCHeapHardLimit` 依序設成未設、`""`、`" "`、`"  "`、`"0"`、`100000000` | 空白應等同未設 | 臨時小專案實跑 | 未設、`""`、`" "`、`"  "`、`"0"` 都是 34359738368 | `100000000` 得 4294967296 | 修補的前提屬實。`"abc"` 會讓執行階段起不來(0x8007000E),屬使用者設錯 | 前提屬實 |
| 3 | 生效日等於今天算生效,「碰到的計劃都早於生效日」提醒照印(preserve 加強) | `LUMOS_CHOICE_SINCE_CSHARP=2026-12-06`,今天 `2026-12-06` | 照印那一行 | `t_cs_choice_r1fix_old_plans_reminder` 新增一條 | 修前沒有這條,舊測試改壞也綠(作者自述,未取修前版驗) | 把 `_choice_lang_live` 的 `<=` 改成 `<`:新條紅;把提醒處改成內聯 `<`:新條紅,其他兩條仍綠 | 新條能殺掉這兩種改壞 | 有證據的測試補強 |
| 4 | Serilog 三段、四段 ForContext 正例守住「最多四段」上限(preserve) | `Log.ForContext("a").ForContext("b").ForContext("c").Information(...)` 與四段版 | 判成乾行,CA-1 不挑 | `t_cs_choice_fix6_serilog_arid_structure` 新增兩行 | 作者稱最長正例兩段,上限降到三段測試也綠 | 規則改成上限三段:第 12 行(四段)紅;上限兩段:第 11、12 行紅 | 能抓到上限被降低。原版 19 passed | 有證據的測試補強 |
| 5 | 沒裝 ast-grep 時四支測試記為略過,不再印一行就通過 | 用不含 ast-grep 的 PATH 跑四支加 serilog 那支 | 每支顯示 `skip ... 1 skipped(來源 repo 專用)`,0 failed | `-k` 子集 | 修前是 `print` 後 `return`,記為通過(讀 diff 得知,未重跑修前版) | 五支都是 skip,前半段斷言照跑(25、24、25、7 passed) | `_SrcOnly` 由執行器接成 skip | 有證據 |

## 其他核對

- **raise 之前的資源**:四支測試在 `raise _SrcOnly` 之前沒有開暫存目錄,`raise` 不會留下殘骸。
- **CI**:`.github/workflows/ci.yml` 有釘 ast-grep 0.51.1 的安裝步驟,所以這個改動不會讓 CI 上多出略過。
- **筆記一致性**:`scripts/lumos` 的註解、`guard-kill.md` 的 WHY、`csharp-idioms/SKILL.md` 的環境變數表、`CSharp選擇點回指_計劃.md` 的依據列,都寫著「值是空白不算設了」,彼此一致。`SKILL.md` 還寫了「工具照帶」。

## 未驗範圍

- 沒有逐列重核 22 列新規則(r2 修補沒動 `api.yml`、`sbr.yml`、`arid.yml` 與樣本)。
- 沒有核對 pitfalls manifest,也沒有重驗 `test_quality.py` 的 LookupError 路徑,這兩項都不在 r2 修補範圍內。
- 沒有取修前版 `166feef` 重跑測試。「修前」的結果,我是用「在修後程式上改回舊寫法」的變異來代替,不是修前版本本身。這點歸因為「未判定:未取修前版原檔」,但變異結果已足以證明新測試有抓錯能力。

## 小事(沒有失敗場景,不列為 finding)

`scripts/test_lumos.py` 裡 `multi =[` 少了一個空格(E225)。專案目前的 ruff 沒有開 E225,所以不會擋推送。

臨時目錄已用字面路徑刪除。
