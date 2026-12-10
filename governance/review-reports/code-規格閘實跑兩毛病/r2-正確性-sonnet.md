severity: minor

先交代範圍:三處修補我都逐項走過輸入,沒找到會做錯行為的洞。另外兩條 minor 在修補之外(c1、c2)。窄關鍵字 `py_assert`(23 支)、`test_ref_hit`(9 支)、`note_shape_test_refs`、`no_result`(合計 58 支)都綠。

## 修補①:`_py_uncaught_exc` 與 `_run_no_result` 的 Python 那條路

我拿真的直譯器輸出(Python 3.14)加手造輸入走過,結果如下。

| 輸入 | 結果 |
|---|---|
| 真跑 `print('hello'); assert 1==2`,stdout 與 stderr 合併 | `AssertionError`,判紅 |
| Windows 換行(`\r\n`) | `splitlines` 與 `rstrip` 處理掉,判紅 |
| 標頭被時間戳或前綴蓋住 | 不認,維持沒結果(已寫進 Issue) |
| 多段連鎖例外 | 取最後一段;每遇到標頭就重置,正確 |
| 例外類別帶模組路徑 | 照印出來的樣子回傳。直譯器對內建例外只印 `AssertionError`,不會印 `builtins.AssertionError`,這條路走不到 |
| pytest 的 `E   AssertionError` | pytest 一定有 `N failed`,數得出支數,不經這條路 |
| 輸出被截在 256KB | 尾巴那半一定留著,最後一段 traceback 是完整的,不受影響 |

其他格式(Node、C# 等)不看 Python traceback。測試裡 `csharp-xunit` 那條有驗。

我想過幾種改壞,現有案例都會翻紅,所以測試有抓住:
- 標頭改成子字串比對,「夾在別的行」與 `INTERNALERROR>` 兩案會紅。
- 拿掉 `armed=False` 重置,多行訊息那案會紅。
- 不去色碼,色碼那案會紅。

## 修補②:`_NsTrJudge._judge`

改呼叫 `_test_ref_hit(method, plat, self.methods_for, dotted=True) or method`。

- 走到這行前,`_classify_test_refs` 已用同一組參數判 `real`,所以 `or method` 走不到,舊式切法等價。
- 唯一的呼叫端 `self._judge(nm, plat)` 已同步改簽名。
- 語法樹版結構檢查:直接比與先存變數再比都抓得到。限制是只認 `methods_for` 這個名字,別名或 `any(... for m in methods_for(p))` 抓不到。現在九處各有自己的 dotted 案例,抓不到的後果只是這道備援失效,我不另標。

## 修補③:`_run_bound_tests` 說明補一句

只是說明文字,與程式行為相符。

## c1 `cfg_gone` 對 C# 的「平台:類別.方法」不再偵測到

引句:「cfg_gone = [t for t in tests if not split and ":" in t and _test_ref_hit(t, default, methods_for) is None]」
file: `/Users/enzo/harness/lumos-csharp-realrun-fixes/scripts/lumos:18009`
severity: minor
blocking: 否

- **輸入:** 多平台時期留痕記成 `csharp:PayTests.M5`,之後設定改回單平台,預設平台是 C#。
- **走到哪一行:** 主線版 `t not in methods_for(default)` 會把它列進 `cfg_gone`,擋下並講「設定從多平台改回單平台了」。現在 `_test_ref_hit` 先整串比不中,再用 `_test_ref_method` 以最後一個點切,取到 `M5`,而 `M5` 在集合裡,所以回傳 `M5`。
- **結果:** 它不算 `cfg_gone`,被當成名字帶冒號的真測試去跑。我用 in-process 呼叫確認,`_test_ref_hit("csharp:PayTests.M5", "cs", mf)` 回 `M5`;同情境下 `csharp:M5` 與 `jvm:fee_jvm` 回 `None`,仍照舊偵測到。
- **為什麼只有 C# 受影響:** 只有 C# 取最後一個點,且不檢查冒號。
- **影響:** 這個分支(實際跑出的結果沒追蹤到最後,未重現完整推送流程)本來要給「不猜、照擋」的明確訊息,現在變成用帶冒號的名字去跑 dotnet 篩選,多半跑不到任何測試,原因講得不對。
- **建議:** 這一處的 `_test_ref_hit` 對含 `:` 的名字不取方法段,或沿用 `cfg_gone` 先判冒號的順序。

## c2 init 對「同名 .sln 加 .slnx」誤判為挑不出方案檔

引句:「if len(cands) == 2 and len(slns) == 1 and len({os.path.splitext(n)[0].lower() for n in cands}) == 1:」
file: `/Users/enzo/harness/lumos-csharp-realrun-fixes/scripts/lumos:39702`
severity: minor
blocking: 否

- **輸入:** 根目錄有 `a.sln` 與 `a.slnx`(`dotnet sln migrate` 之後常見)。
- **實測(dotnet 9,空檔):** `dotnet test` 不報 MSB1011,而是選了 `.sln`(回 MSB5010 檔頭錯誤)。程式裡 `slns` 有 2 支,`len(slns)==1` 不成立,所以回傳候選清單。
- **結果:** init 把 `run_cmd` 換成 `YOUR_SOLUTION_OR_PROJECT` 佔位,多印提醒。指令其實本來可以跑,使用者白改一次。
- **補充:** 同一輪我也確認 `a.sln` 加 `b.csproj`、`a.csproj` 加 `a.vbproj`、`a.sln` 加 `Directory.Build.proj` 都是 MSB1011,這幾種判斷正確。
- **定位:** 只是多一步、不是錯跑,所以是 minor。

## 圖譜固定席與殘留

- **bound-tests-gate、規格閘、pitfalls-code-loop、測試執行器、測試假綠形態:** 不影響。合約測試閘不傳 `_BtTails`,不讀非零結束碼的結果檔,行為不變;`_run_bound_tests` 的簽名沒動。
- **Issue 與 PITFALL 的講法:** 與程式一致。我核對了 `_py_uncaught_exc` 的規則、已知限制、現在怎麼繞三處。
- **lumos-cli-lifecycle:** `_init_config_skeleton` 已有設定檔時直接 return,不會蓋掉使用者填好的指令。
- **殘留算不出來:** 鏡頭計算已超時。上一則「這次新增的殘留」我沒辦法逐條答,也沒自己翻 `residual-index.json`。

## 未驗範圍

- 沒有跑 mainline 對 branch 的九處逐項輸出比對,只靠讀碼確認九處改動在純方法名下等價。
- 沒有做 `_spec_gate_judge_items` 外來文字回顯與超長輸出的實驗。
- 沒有實際改壞 `_test_ref_hit` 與 init 看對應 `-k` 會不會紅。

臨時目錄 `/tmp/lumos-seat-work/code-規格閘實跑兩毛病/正確性-sonnet` 已刪。
