severity: major

blocker 0 條、major 1 條、minor 2 條。

### F1 新加的 100755 條件沒有測試守住:改成只收 100644,可執行的測試檔整批不見,備援測試照樣全綠
severity: major
blocking: 是
依據: repro: 在複本裡把 `scripts/lumos` 第 100813 行的 `("100644", "100755")` 改成 `("100644",)`,再跑 `python3.14 scripts/test_lumos.py -k t_lens_fallback_`
```
-        test_files = [... and base_modes.get(p) in ("100644", "100755")      # 只讀真的檔案…
+        test_files = [... and base_modes.get(p) in ("100644",)      # 只讀真的檔案…
…
  ✓ t_lens_fallback_multiplatform
  ✓ t_lens_fallback_output_unchanged
────────────────────────────────────────
51 passed, 0 failed
```
引句:「if _testmap_is_test(p) and base_modes.get(p) in ("100644", "100755")」

- **問題**:這個條件是本輪新加在測試檔清單上的。帶執行權限的測試檔很常見,例如有 shebang 的 Python 或 shell 測試。上面那種改壞會讓它們從「受影響測試」整批消失。
- **為什麼測不出來**:`test_lens_fallback_batch.py` 等備援測試裡沒有任何可執行的測試檔。我用 grep 查 `100755|chmod|S_IX`,相關命中都是別的用途。
- **現況**:目前的程式是對的,缺的是守衛。補一支 100755 的測試檔並斷言它附得出來即可。
- **歸因**:有證據的修復回歸,缺口跟著本輪新增的篩選出現。`git show 588fedbb:scripts/lumos | grep -n "test_files = \["` 得到的那行沒有任何模式篩選。

### F2 掛鉤實際走的 `--deadline` 那條路缺內容時不會講「缺物件」,筆記寫的是「都會講明」
severity: minor
blocking: 否
依據: file: `scripts/lumos:101586`
引句:「的專案缺某一支舊版時,整批讀與逐支退回都會在結尾講明」

派工掛鉤對範圍派工一律帶 `--deadline`,這時的流程是:
1. 背景程序負責算,它的 stderr 丟到 DEVNULL。
2. 讀不全時不寫快取。
3. 等待端等滿整個期限,回 rc5 和 `lock_uncertain`。

我實跑的結果,缺一支 `src/use.py` 舊版:
```
new  missing + deadline: rc=5 32.7s {"timed_out": true, "still_warming": false, …, "lock_uncertain": true, …}
new  missing no deadline: rc=2  (stderr 有「沒查成:[缺物件]」)
main-ec06 missing + deadline: rc=5 33.6s (同樣的 lock_uncertain)
```
- **影響**:審查員拿到的是「鎖狀態未知」,看不到缺物件;每次派工還白等滿期限。掛鉤裡的 `MISSING_NOTE` 在這條路用不到。「不回成功、不寫快取」成立,「講明」不成立。
- **歸因**:有證據的原有漏查。主線 ec06c0f0b 行為相同,是主線快取等待機制的問題,不是這份 diff 造成的。這份 diff 的問題是筆記(Issues 那行和 Systems 的 WHY)寫得比實際寬。建議筆記註明「背景暖機那條路看不到」,或另立 Issue。

### F3 本輪刪掉的那句限制在一般專案仍然成立
severity: minor
blocking: 否
依據: repro: 在不是部分複製的專案刪掉 `HEAD~1:src/use.py` 的鬆散物件,再跑 `lumos dispatch-lens HEAD~1..HEAD`
```
--- plain repo missing blob: rc=0
呼叫者(base 版識別字在 base 樹 code 檔的引用):
  (0)
ERR:(空)
```
引句:「輸出跟逐支讀時逐字相同;讀不到的那支不當成空檔」

- **現象**:Issue 筆記原本有一句「讀不到某一支舊版時安靜略過那一支、輸出沒有說明」,本輪換成只講部分複製的那一條。
- **仍然安靜略過的情況**:一般專案缺物件;大小問得到、內容讀不到。後者我把鬆散物件尾端截掉,`--batch-check` 仍回 `blob 21`,指令回 rc=0,呼叫者是 0,沒有任何說明。
- **歸因**:筆記少了這句是有證據的修復回歸(`git show 588fedbb:<該 Issue>` 第 36 行還在)。安靜略過這個行為本身是改前就有的。

## 三件事的回答

**1. 退回逐支讀改回 `f"{base_sha}:{p}"`:行為沒變。**
- `p = paths[i:j][k]` 就是 `paths[i+k]`,而 `specs = [f"{base_sha}:{p}" for p in paths]`,字串相同。
- 筆記說的測試依賴是真的。改回 `specs[i + k]` 再跑 `-k t_git_entry_env_source_guard`,結果 `✗ ⑧ … ['100784 _lens_base_texts show']`,138 passed、1 failed。還原後 139 passed。

**2. 備援接上主線的缺物件機制:直接跑(不帶 `--deadline`)是對的,掛鉤那條路見 F2。**

**3. 缺內容的實跑結果**(不帶 `--deadline`):

| 情境 | 結果 |
|---|---|
| 缺改到的那支 | rc=2,有講明,沒抓回內容 |
| 缺呼叫者檔 | rc=2,有講明,沒抓回內容 |
| 缺無副檔名的 shebang 檔 | rc=2,有講明;同時印「非 python 檔,呼叫者格跳過」(讀不到被說成不是 python,這個判斷式本輪沒改) |
| 子模組 `tests/bottle.py`、`src/sub.py`、`vendor/tool` 換了版本,另有沒換版本的 | rc=0,沒有誤報 |
| 缺符號連結的內容(測試檔與程式檔) | rc=0;這兩類不會被讀,沒有少附 |
| 只缺歷史版本(共改那格) | rc=2;這是主線機制,本輪沒改 |
| 500 支測試加 500 支程式全缺 | 新版 31.3s,跑完三格;主線 ec06 版 39.9s,呼叫者超時。都沒抓回內容 |

- 全缺時訊息寫「4 次」,主線寫「683 次」。那是 git 程序數,不是缺的份數。
- 「缺了再補齊」由 `t_lens_fallback_missing_object` 的 ② 涵蓋,本輪測試全綠。
- 篩選有沒有少附:`git ls-tree` 會把舊的 100664 正規化成 100644(實測),沒看到原本附得出來、現在附不出的情況。
- 時間快用完又缺內容:只在主線版的全缺案例看到「另有未查(超時)」加缺物件說明並存。沒有另外造新版的案例。

**新測試的改壞嘗試**:拿掉整個模式篩選,`t_lens_fallback_missing_object` 會紅(12 passed、1 failed),子模組那條守得住。守不住的是 F1 的 100755,以及測試沒有走 `--deadline` 那條路(F2)。

## 固定席筆記判定

這份改動只動備援讀檔和它的測試、筆記,以下都不會被破壞:
- **帶合約的**:guard-kill、lumos-cli-read、bound-tests-gate、lumos-cli-lifecycle、測試假綠形態。改動沒有碰到它們管的程式路徑。
- **帶 RISK 的**:pitfalls-code-loop、loop-convergence-recording、reversibility-governance-ledger,同樣沒碰到。
- **只列名的其餘節點**:沒有逐篇讀。

## 收尾

- 我自己那層 `/tmp/lumos-seat-work/code-派審備援整批讀舊版檔案/正確性-sonnet` 已用指定的指令刪掉。
- 兩個刻意改壞的測試留下了暫存現場。派工詞限定只能刪自己那層,所以沒動,請編排者處理:
  - `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-q91icyns`
  - `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-vkxzf15q`
- 量耗時的時候機器負載偏高(20 到 180),秒數只能拿來做新舊相對比較。

總結:程式行為沒找到新的錯;要補的是一支 100755 測試檔的守衛(F1),另外兩處筆記寫得比實際寬(F2、F3)。
