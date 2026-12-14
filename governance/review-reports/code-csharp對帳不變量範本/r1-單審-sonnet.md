severity: minor

我沒找到會讓實作做出錯行為的問題,有一處測試守不住。S1、S2、S5 的 23 項斷言全過,形狀測試 11 項全過。設了 `LUMOS_RECON_DOTNET=1` 的實跑,正確版和十二種埋錯版的紅綠都跟預期值表一致。

我也在副本上手工加了五種表上沒有的埋錯,都被抓到:
- 沖正重送不去重:紅 L04、L05。
- 沖正同號不反向:紅 L05。
- 餘額漏算沖正分錄:紅 L02。
- 容差用 `>=`:紅 R01。
- 我有他無報兩次:紅 R01。

既有架構範本呼叫端沒變:`proj` 與 `env_extra` 預設值都等於舊行為,取失敗名的正則也沒動。文件的題數也對得上:全表 81、cs 12、補新語言SOP 的 cs 11 都跟 `_STACK_QUESTION_SPECS` 實數一致。

**1. 形狀測試的「每項各改壞一次」宣稱沒做完,三處檢查拿掉測試仍全綠**
severity: minor
blocking: 否
引句:「for k in ("ReversalId", "Tolerance", "// public sealed class MyLedgerAdapter"):」
file: `scripts/test_lumos.py:122136` 附近的 `_t4_shape_problems` 與 `t_csharp_t4_recon_shape`(凍結 patch 裡 `_t4_shape_problems` 一節)
重現:
- 在副本把上面那行改成 `for k in ("Tolerance",):`,再把 `for bad in ("Assert.True", "Assert.False", "Assert.All"):` 改成只剩 `("Assert.True",)`。
- 指令:`env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k t4_recon_shape`。
- 結果:`11 passed, 0 failed`。
- 單獨拿掉 `nt != 8` 的判斷時,只有「一處拿掉 threads: 1」那列翻紅。
- 原因:`bad` 字典只改壞了 Tolerance、Assert.True、threads 等幾項。`ReversalId` 缺、轉接範例註解缺、`Assert.False` 與 `Assert.All` 出現,都沒有對應的改壞案例。docstring 卻寫「每一項各改壞一次都要點名」。
- 目前範本是對的,所以不會誤紅,風險在日後有人動檢查。
建議:在 `bad` 字典補三列。
- 把第二段的 `ReversalId` 與 `// public sealed class MyLedgerAdapter` 各拿掉一次。
- 在程式碼塞進 `Assert.False` 與 `Assert.All`。
- 把 `.Sample(` 的呼叫數改成 9,看計數那條會不會翻紅。

**2. 計劃寫的「訊息分開寫」沒落地,還原失敗與編譯失敗共用同一個斷言句式**
severity: minor
blocking: 否
引句:「check(f"S4 還原與建置成功(實際:{st})", st == "成功", out[-800:])」
file: `scripts/test_lumos.py`(凍結 patch 的 `t_csharp_t4_recon_dotnet`)
重現:
- 計劃範圍 3 要求還原失敗要寫「多半是離線或 NuGet 連不上」。
- 實作只把 `st` 字串(還原失敗或編譯失敗)印在括號裡,沒有那句提示。
- 沒設 `LUMOS_RECON_DOTNET` 的離線機器看到紅,不容易知道不是範本錯。
- 這不影響紅綠判斷。
建議:`st == "還原失敗"` 時補一句提示。

資料狀態五問都不適用:只改題目表、文件、測試,實跑在臨時目錄。

清理:我的副本 `/private/tmp/claude-501/s/775841488459/scratchpad/code-seat-1` 已刪。我在副本上留下的一份紅的測試現場 `gctl-run-tz97t_nc` 也已刪。原 repo 沒動。

最高等級:minor
