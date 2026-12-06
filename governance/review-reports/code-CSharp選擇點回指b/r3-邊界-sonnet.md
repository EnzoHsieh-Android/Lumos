severity: minor

我審的是 r3-repair-L.patch 與 r3-repair-C.patch。這一輪沒有 major 以上的問題。五組修補的原問題都已修好,正常路徑也都還成立,另有三條 minor。

## 回答三問

**①原問題修復效果**:G1(記憶體上限)、G2(未知編碼)、G3(Serilog 乾節點)、G4(沒看提醒)在修後都有行為證據。G5 只是說明字串,沒有行為可驗。

**②修補處的正常、錯誤與相鄰路徑**:正常路徑都還成立,見下方正向主張。相鄰路徑有一處同族漏網(F1)。

**③新發現同一案例在修前、修後**:見各條 finding。

## 正向主張與兩版證據

| 組 | claim / input / expected | 修前(beffb40f6) | 修後(33024f98e) | 比較 |
|---|---|---|---|---|
| G1 repair | 使用者沒設上限時,子程序帶 `DOTNET_GCHeapHardLimit=100000000`。我用真的 dotnet 9 實跑配置記憶體的程式。 | 子程序沒帶這個變數 | 帶了;真程式在 4200MB 時丟 OOM | 已修復。十六進位 4GB 實測成立,帶這個上限的 `dotnet build` 也成功。 |
| G1 preserve | 使用者設 `DOTNET_GCHeapHardLimit=80000000` 或空字串時,工具不蓋 | 沒帶 | 沒帶,子程序看到使用者的值 | 成立。其餘五個變數照舊。 |
| G2 repair | 一份檔頭 `encoding="foo"` 的 .trx 搭一份正常 .trx | 丟 LookupError | 回 `files=1 rows=1` | 已修復。 |
| G2 repair | 其他不認得的編碼(`cp936x`、`rot13`、`hex`、`zlib`、`bz2`、`mbcs`、`oem`、`uu`、`base64`、`quopri`) | 全部丟 LookupError | 全部不丟 | 已修復。 |
| G2 preserve | UTF-8 BOM、UTF-16 BOM、非法 UTF-8 位元組、`iso-8859-1`、`utf-8-sig` 搭正常檔 | 照讀 | 照讀,結果與修前相同 | 成立。 |
| G2 補測 | 隨機變異 1500 份(含異常編碼名、5000 字元編碼名、NUL) | 未跑 | 沒有任何例外外洩 | 修後沒有新漏。 |
| G3 repair | 規則包樣本 `.cs`,用 ast-grep 0.51.2 實跑 | `ForContext<A>().Information`、`ForContext("k",x).Warning`、`ForContext(...)ForContext(...).Warning`、`Log.ForContext("k", new {a=1}).Warning` 全部沒命中 | 這些都命中 CA-1;`Log?.ForContext<A>()?.Information` 命中 | 已修復。 |
| G3 repair | `log.Write(stream)`、`writer.Write("x")`、`_logger.Write(name)`、`Write(MyLogEventLevel.X…)`、`ForContext(..).Enrich(..)` | 前三種原本就不命中;`Write(MyLogEventLevel…)` 與 `.Enrich` 原本也沒命中 | 全部不命中 | 沒回歸。「log.Write(stream) 誤命中」在修前版沒有重現,見下方備註。 |
| G3 preserve | `Log.Write(LogEventLevel.X, …)`(單行、多行、括號後有空白) | 命中 | 命中 | 成立。 |
| G4 repair | 宣告 C# 但生效日在未來(2099-01-01 與明天),改了 `.cs` 與 `.java` | `.java` 那行寫「只看 Kotlin、C#」 | 寫「只看 Kotlin」,`.cs` 另一行寫「C# 還沒生效」 | 已修復。 |
| G4 preserve | 生效日等於今天、2000-01-01、環境變數寫壞 | 「只看 Kotlin、C#」 | 同左 | 成立。邊界用 `<=`,與 `_choice_manual_langs` 一致。 |
| G4 preserve | 沒宣告 C# | 「只看 Kotlin」 | 逐字相同 | 成立。 |
| G5 | `_choice_trx_read` 說明字串 | 無行為 | 無行為 | 未判定:沒有可比的行為。 |

`-k cs_choice_fix5` 的 16 條在修後全過。

備註:派工單說 G3「`log.Write(stream)` 要變成不命中」。我用同一份規則在修前版跑,它原本就不命中,因為修前版的 Write 分支有接收者限定與別的條件。所以 G3 repair 在修前沒有失敗案例,「修好」這個結論不成立;我只能判定修後行為正確。

## Findings

### F1(同族漏網,Kotlin 路徑)

severity: minor
blocking: 否
歸因:有證據的原有漏查。這段程式不在本分支改動範圍(`git diff 46bc14c54..HEAD` 沒動到 `_secev_junit_facts`)。修前、修後行為相同。

**問題**:c1 修的是「XML 檔頭宣告不認得的編碼會丟 LookupError」。同一個根因還留在 Kotlin 合併快篩讀 `TEST-*.xml` 的路徑,那裡沒接 LookupError。

**重現**:
- 輸入:資料夾裡放一份 `TEST-a.xml`,內容 `<?xml version="1.0" encoding="foo"?><testsuite/>`。
- 呼叫:`_choice_merge_facts(dir, test_quality)`。
- 修前、修後兩版都丟 `LookupError unknown encoding: foo`。
- 結果:`_choice_merge_classify` 的說明寫著「不丟例外」,但 LookupError 會直接穿出去。
- 風險:Gradle 產出的 XML 通常是 UTF-8,實際機率低。

引句:「except (OSError, ValueError, LookupError, _ET.ParseError, RecursionError):   # LookupError:檔頭宣告不認得的編碼(代碼審 r2 c1)」

file: `scripts/lumos:9289`(`_secev_junit_facts` 只接 ParseError、RecursionError、ValueError)

file: `scripts/lumos:30546`(`_choice_merge_facts` 只接 OSError)

### F2(修補覆蓋不全)

severity: minor
blocking: 否
歸因:有證據的修復回歸?否。這是修補本身沒蓋全,修前版根本不看使用者設定。

**問題**:「使用者已設就不蓋」只認字面 `DOTNET_GCHeapHardLimit`。同一個使用者意圖的其他寫法會被工具的 4GB 蓋掉。

**重現**:我用真 dotnet 9 在 32GB 機器上實跑。
- 使用者設 `DOTNET_GCHeapHardLimitPercent=14`:單獨設時在 6800MB 才 OOM;加上工具的值後在 4200MB 就 OOM。
- 使用者設 `COMPlus_GCHeapHardLimit=140000000`(5GB):單獨設時在 5300MB 才 OOM;加上工具的值後在 4200MB 就 OOM。
- 修前版這兩種都沒帶工具的值,使用者設定有效。

**後果**:調大記憶體的大型方案基準會被砍,結果是「基準不綠」,沒有損壞資料。`DOTNET_` 開頭的設定優先於 `COMPlus_`。

引句:「_CHOICE_RUN_ENV_USER_FIRST = frozenset({"DOTNET_GCHeapHardLimit"})」

file: `scripts/lumos:29582`

### F3(規則包邊界,假陰性)

severity: minor
blocking: 否
歸因:有證據的原有漏查。修前這些寫法同樣沒命中,修後仍不命中,不是回歸。

**問題**:修補的 ForContext 正則(`(<[^>(]*>)?` 加上最多一層括號的引數)對下列寫法不命中 CA-1,記錄語句會被當成可刪除的選擇點。

我用 ast-grep 實跑,下列寫法修前、修後都不命中:
- 巢狀泛型:`Log.ForContext<List<int>>().Information("x");`
- 兩層括號:`Log.ForContext("k", Foo(Bar(x))).Information("x");`
- 引數字串含 `;` 或 `)`:`ForContext("k","a;b")`、`"a)b"`
- 含陳述式的 lambda:`ForContext("k", x => { return 1; })`
- 鏈中間有 `//` 註解的多行鏈

**進一步的相鄰漏洞**:修補把 Write 收窄為只認 `Write(LogEventLevel.` 開頭,所以下列寫法修後不再命中:
- `Log.Write(level, …)`:變數等級。
- `Log.Write(Serilog.Events.LogEventLevel.Debug, …)`:全名。
- `Log.Write(logEvent)`:LogEvent 物件。
- 這三種修前版都命中,修後版都不命中。這是作者明文選的取捨,也是真實的行為變化。
- 計劃要求的是「規則包靠字面收窄,不是型別資訊」,所以我只列為 minor。

引句:「(\s*\??\s*\.\s*ForContext\s*(<[^>(]*>)?\s*\(([^();]|\([^();]*\))*\))*」

file: `configs/ast-grep/csharp-choice/rules-arid/arid.yml`(CA-1 的 log-call 正則)

## 本案特定鏡頭(線性與繞過)

- 這次修補在 Python 端沒有新增掃描或正則,只有 arid.yml 的一條正則。
- 它用 ast-grep 內建的 Rust regex,線性,沒有回溯炸彈。
- 我實測一條 ForContext 長鏈在單檔內:10000 段 2.4s、20000 段 8.9s,修前 0.35s 與 1.2s。
- 這是因為每個巢狀呼叫節點都各掃一次整條鏈,所以是平方成長。要 1 萬段的單一陳述才有感,實際程式碼碰不到,所以不報 finding。
- 我沒讀 `_cs_strip_str_end`、`_CHOICE_CS_OPT_L/_R` 等程式,它們不在這個包裡。

## pitfalls manifest 四條

四條都判誤報,每一處都是 `with open(...)`,檔案一定關閉:
- `scripts/lumos:28388`,`with open(path, "rb") as fh`(`_kill_src_read`)。
- `scripts/lumos:28399`,`with open(path, "wb") as fh`(`_kill_src_write`)。
- `scripts/lumos:31076`,`with open(t, "wb") as fh`。
- `scripts/lumos:83071`,`with open(f"/proc/{int(pid)}/statm", encoding="ascii") as f`。

## 圖譜鏡頭

- **guard-kill、bound-tests-gate、lumos-cli-read、lumos-cli-lifecycle、design-loop、測試假綠形態等合約行**:這份修補沒碰它們宣稱的行為。guard kill 的 rc 優先序與 `--json` 純淨度沒變,run_env 多一個變數,不影響 rc 路徑。
- **殘留段「算不出來」**:我沒翻 `governance/residual-index.json` 與 `docs/.governance-log.jsonl`。這兩個檔在 L 與 C 兩份差異之外。這一條判未判定。
- **殘留問答換編號或改字重問、第二個代理是不是另一個代理**:同樣未判定,理由同上。

## 其他觀察

- `scripts/test_lumos.py` 的測試說明還寫「五個環境變數」(`scripts/test_lumos.py:166247`、`166384`、`166417`、`166442`、`166453`、`166471`)。實際已是六個,`_CSR_FIXED` 含 `DOTNET_GCHeapHardLimit`。這是測試檔,不在我的包內,措辭精度層級,不另列 finding。
- 我在本機設 `DOTNET_GCHeapHardLimit=80000000` 跑 `-k cs_choice_run_env`,48 條全過,測試對使用者環境有隔離。更大的 `-k cs_choice` 子集太久,我中止了,所以那一段未判定。

## 未驗範圍

- 沒跑完整 `-k cs_choice` 子集。
- 沒看 T、D 兩份差異。
- 沒對真正大型方案用真 dotnet 驗 4GB 上限不誤傷基準。
- 沒審 `_cs_strip_str_end`、錯誤行樣式、`_CHOICE_CS_OPT_L/_R`。

暫存目錄 `/tmp/lumos-seat-work/code-CSharp選擇點回指b/邊界-sonnet` 已用字面路徑刪除。

最高嚴重度:minor
