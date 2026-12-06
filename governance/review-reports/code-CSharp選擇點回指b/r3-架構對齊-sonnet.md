severity: minor

第 3 輪架構對齊審查:修補沒有引入第二種做法,也沒有跨層直呼。我只找到 2 條 minor,都不擋。正向主張我都在修前 beffb40f6、修後 33024f98e 各跑了一次。實驗放在自己那層臨時目錄,已用字面指令刪掉。

## 三問

**問 1 分層與依賴方向:對齊。**
- C# 專屬的處理都在語言表或 C# 專用物件裡。
  - 語言表的 `run_env` 多一個 `DOTNET_GCHeapHardLimit`。
  - 使用者已設就不蓋的過濾,放在 `_ChoiceCsRun.run` 呼叫端,見 `scripts/lumos:29831`。
- 共用核心 `_kill_run`(`scripts/lumos:29419`)只多了 docstring 說明,邏輯沒動。它一樣只認 `extra_env` 這一個通用入口,跟 Kotlin 路徑的分層相同。
- `_unseen_choice_lines` 判生效用 `_choice_lang_since(lang) <= _choice_today()`,見 `scripts/lumos:89634`。
  - 這跟既有的 `_choice_manual_langs` 在 `scripts/lumos:84390`、以及 `scripts/lumos:88619` 是同一個運算式。
  - 它仍是從語言表衍生,沒有硬寫 C#。

**問 2 命名與錯誤處理:對齊,有 1 處偏離(finding A)。**
- `_CHOICE_RUN_ENV_USER_FIRST` 符合鄰近 `_CHOICE_*` 常數的命名與註解風格(`scripts/lumos:29580`)。
- `_choice_trx_read` 照舊「不丟例外、回空結果」,只是例外元組多了 `LookupError`(`scripts/lumos:29675`)。
- 規則檔 `arid.yml` 的收窄沿用鄰居的 regex 加註解寫法,樣本也照 `// HIT` / `// MISS` 的格式。
- 新測試用 `_os_mod.environ` 存取還原,這在修前測試檔裡已有 23 處同樣寫法(`scripts/test_lumos.py`)。

**問 3 第二種做法:沒有。**
- 沒有另一套讀檔、跑子程序、消毒或路徑處理。
- 環境變數照樣走 `_kill_run(extra_env=…)`。
- 沒有新建的消毒或路徑工具。

## Finding A:LookupError 只補在 C# 這一邊

severity: minor
blocking: 否
歸因:有證據的原有漏查。這是 Kotlin 鄰居本來就有的洞,修補只補了 C# 這一邊。

引句:「except (OSError, ValueError, LookupError, _ET.ParseError, RecursionError):   # LookupError:檔頭宣告不認得的編碼(代碼審 r2 c1)」

- 鄰居是 Kotlin 合併快篩讀 JUnit 的 `_secev_junit_facts`(`scripts/lumos:9281`)與 `_choice_merge_facts`(`scripts/lumos:30528`)。
- 它們只接 `ParseError`、`RecursionError`、`ValueError`、`OSError`,沒接 `LookupError`。
- 對應的不一致:既有的 `_SECEV_RESILIENT`(`scripts/lumos:9010`)已把 LookupError 列進可接例外,但 Kotlin 讀 JUnit 這條沒用它。
- 這是「既有 X(Kotlin 讀結果檔未接 LookupError)/隱患 Y(結果檔檔頭編碼宣告亂寫會讓合併快篩丟例外)/這次 Z(只補 C# 的 trx 讀取)/不一致 1 檔」。
- 這一條不屬於上面「有 satisfied 表態卻發現不一致」的情形,所以沒有張力形狀要補。

證據:
- claim:同一份壞編碼輸入,C# 讀取不丟例外,Kotlin 讀取會丟。
- input:`<?xml version="1.0" encoding="foo"?><TestRun/>`;Kotlin 那邊用同樣檔頭的 `<testsuite/>`。
- expected:兩邊都不丟例外。
- case_source:`r3-behavior-cases.md` 的 G2 repair,再加我補的 Kotlin 對照。
- before:`_choice_trx_read` 丟 LookupError;`_secev_junit_facts` 丟 LookupError。
- after:`_choice_trx_read` 回 `{'files':0,'rows':[],…}`;`_secev_junit_facts` 仍丟 LookupError。
- attribution:C# 這邊是修補修好的,Kotlin 沒動、修前修後相同。

## Finding B:C# 生效判斷在 `_unseen_choice_lines` 裡重寫了一次

severity: minor
blocking: 否
歸因:有證據的修復回歸。這是修補新寫進去的重複,不是原有的。

引句:「        if _choice_lang_since(lang) <= _choice_today():   # 只列這次真的生效的語言(還沒生效的另印一行,代碼審 r2 u1)」

- 既有的 `_choice_manual_langs(rr)` 已經算「宣告了平台而且已生效」的語言集合,見 `scripts/lumos:84384`。
- 同一個判準現在內聯出現在 `scripts/lumos:84390`、`:88619`、`:89634` 三處。
- 判準一致、結果相同,只是沒有重用 helper,日後有人改判準(例如加條件)時容易漏掉一處。
- 這不構成第二種做法,所以不列 major。

## 驗過的正向主張

| claim | input | expected | before | after | 歸因 |
|---|---|---|---|---|---|
| G1 repair | 使用者沒設 `DOTNET_GCHeapHardLimit`,跑 `_ChoiceCsRun.run`,用 `printf` 印環境 | 子程序看到 `100000000` | `GC=[unset]` | `GC=[100000000]` | 修復有效 |
| G1 preserve | 使用者設 `80000000` | 子程序看到使用者的值,`MSBUILDDISABLENODEREUSE=1` 照舊 | `GC=[80000000] NR=[1]` | `GC=[80000000] NR=[1]` | 兩版相同,正常路徑仍成立 |
| G3 repair | `log.Write(stream)` | 不命中 | 命中 | 不命中 | 修復有效 |
| G3 repair | `Log.ForContext<A>().Information("x")`、`_log.ForContext("k", v).Warning("w")`、`Log.ForContext("k", Save2(n)).Error("e")` | 命中 | 不命中 | 命中 | 修復有效 |
| G3 preserve | `Log.Write(LogEventLevel.Information,"x")`、`Log.Information("x",a)`、`_logger.Information("y")`、`Save(x)`、`logger.BeginScope(s)`、`writer.Write("x")` | 前三個命中,後三個不命中 | 同預期 | 同預期 | 兩版相同,無回歸 |
| G4 repair | 宣告 C#、C# 生效日 2999-01-01,改 .cs 與 .java | .java 那行只說「只看 Kotlin」 | 「只看 Kotlin、C#」 | 「只看 Kotlin」 | 修復有效 |
| G4 preserve | C# 已生效(2000-01-01) | 仍說「只看 Kotlin、C#」 | 「只看 Kotlin、C#」 | 「只看 Kotlin、C#」 | 兩版相同 |
| G2 repair | 壞編碼 .trx(上表 Finding A 的證據) | 回空結果、不丟例外 | 丟 LookupError | 回空結果 | 修復有效 |

G3 是在 Python 內用 regex 模擬,規則取自修補差異,沒有真跑 ast-grep。G2 和 G4 是載入兩版 `scripts/lumos` 後直接呼叫函式。

## 未驗範圍

- 沒用真的 dotnet 跑大型方案,所以「編譯階段的 MSBuild 也吃到 GC 上限」這條 G1 preserve 是未判定。
- 沒跑 ast-grep 的真規則包。
- 沒跑 `test_lumos.py` 的測試子集。
- 文件類只做了殘留字串檢查:全 repo 在 33024f98e 已無「五個環境變數」,也沒有舊測試名 `t_cs_choice_guard_same_lang` 殘留。計劃、條款文字與程式的逐條核對沒做。

不對齊共 2 條,其中 major 0 條

最高嚴重度:minor
