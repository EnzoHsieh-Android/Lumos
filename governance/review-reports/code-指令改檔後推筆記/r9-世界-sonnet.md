severity: minor

### F1 合併器在標準輸出被關掉時，從「照常剪掉、合併」變成開頭就壞掉、什麼都沒寫

severity: minor
blocking: 否
依據: repro: 暫存 HOME 放一筆懸空註冊，跑 `sh -c '"$@" >&-' sh python3.14 -B <合併器> --prune-only`；有、沒有新增那一行各跑一次（也各跑一次 `PYTHONIOENCODING=ascii`）
```
new closed    rc 1 dangling_left True  ["AttributeError: 'NoneType' object has no attribute 'reconfigure'"]
new ascii     rc 0 dangling_left False []
noline closed rc 0 dangling_left False []
noline ascii  rc 1 dangling_left True  ["UnicodeEncodeError: 'ascii' codec can't encode character '\u2192' ..."]
```
引句:「sys.stdout.reconfigure(encoding="utf-8")      # 接了管線會改用系統碼頁編碼:印不出中文就整支失敗」

- **官方行為**：[sys 文件](https://docs.python.org/3/library/sys.html) 寫明 `sys.stdout` 在某些情況是 `None`，常見的是 pythonw 和沒接主控台的 Windows 圖形程式。POSIX 上關掉 fd 1 實測也是 `None`。這時 `print()` 什麼都不做也不報錯，`None.reconfigure` 則會丟 `AttributeError`。
- **哪條路會中**：安裝那條路（`_sync_global_hooks`）有接管線，不受影響。拆除那條路呼叫 `--prune-only` 時沿用父程序的標準輸出。
- **後果**：父程序的 fd 1 是關的時候，懸空註冊不會被剪掉。讀碼看到拆除端不看回傳碼，接著照樣印成功；這段沒有實跑 teardown。
- **觸發面很窄**：要有人用 `>&-` 或無主控台的方式跑，我沒找到現成的呼叫端會這樣做。
- **最小改法**：照旁邊 `scripts/test_lumos.py` 開頭的做法包起來（`try/except`），或寫成 `if sys.stdout is not None:`。

歸因：有證據的修復回歸。上面的 `noline` 是同一份合併器只拿掉這一行，等同修前版本的寫法：關掉標準輸出時修前 rc0，修後 rc1。

## 兩個問題的查證結果

**1. `reconfigure` 跟 `PYTHONIOENCODING` 的差別**

來源：[io.TextIOWrapper.reconfigure](https://docs.python.org/3/library/io.html#io.TextIOWrapper.reconfigure)、[PYTHONIOENCODING](https://docs.python.org/3/using/cmdline.html)、[sys](https://docs.python.org/3/library/sys.html)。

| 項目 | 文件與實測 | 對這份程式的影響 |
|---|---|---|
| `errors` | 只給 `encoding` 時會重設成 `strict`。實測 `latin-1:replace` 之後變 `strict`，C 語系原本的處理方式也被蓋掉。 | 安裝路徑修前設的 `utf-8` 本來就是 `strict`，沒有差。直接跑時只有印到不合法字元才有差，合併器只印設定路徑和腳本名，沒找到實際會中的情況。 |
| 跟環境變數誰優先 | 後呼叫的 `reconfigure` 贏過 `PYTHONIOENCODING`，實測成立。 | 符合預期。 |
| stderr | 環境變數原本也管 stderr，新寫法只改 stdout。 | stderr 的錯誤處理固定是 `backslashreplace`，不會壞。非 UTF-8 管線上中文錯誤訊息會變成系統碼頁或跳脫碼，但跟父程序自己的 stderr 一致，不列發現。 |
| 緩衝裡已經有字 | 寫入後仍可改編碼，改之前會先沖出緩衝。 | 入口處呼叫，沒問題。 |
| Windows 主控台 | 主控台本來就用 UTF-8。 | 只有另外設了 `PYTHONLEGACYWINDOWSSTDIO` 才會不同，不列。Windows 沒實測。 |
| 舊 Python 重跑 | `_py_floor_gate` 在 `reconfigure` 之前就換掉程序，新程序自己會再走到那一行。 | 讀碼確認沒問題，沒拿 3.9 實跑合併器。 |

**2. 父程序用 `errors="replace"` 讀**
- 子程序的 stdout 是 `strict`，遇到代理字元會直接 `UnicodeEncodeError` 結束，不會送出非 UTF-8 的位元組。實測 `os.fsdecode(b'a\xff')` 即如此。
- 所以父程序收不到替代字元。子程序會回非 0，父程序回 `merge-failed`。
- 修前設 `PYTHONIOENCODING=utf-8` 時同樣是 `strict`，這次沒有改變行為。

## 共同要求的三問

**1. 三支紅是否真的修對**：四支考題各自單跑都通過。

| 考題 | 結果 |
|---|---|
| `t_merge_prune_only` | 2 過 |
| `t_env_names_registered` | 22 過 |
| `t_impact_r1_kts_and_once` | 11 過 |
| `t_cmdpush_codex_and_old_installs` | 36 過 |

- 新增那一行有考題守著。拿掉它，在 `ascii` 管線下合併器回 1（上面的 `noline ascii`）；考題正是用這個環境並要求 `RC ok`。這是拿合併器實跑推得的，沒有把整支考題改壞後重跑。
- `t_merge_prune_only` 多放掛鉤檔是讓對照組重新分得出兩種模式，斷言沒有放寬。我沒有另做「改壞後會紅」的實驗。

**2. 有沒有弄壞別的行為、夾帶無關改動**：除 F1 外沒看到。快照裡的程式改動都對得上那三支紅和合併器編碼。

**3. 跟同類做法比**：`test_lumos.py` 的 `reconfigure` 有包 `try`，合併器這行沒有，即 F1。

## 看過判為沒問題
- **`_run_one_by_one` 加上 `and fails`**：真實的 `_run_impact` 回 `None` 時都會記原因，唯一例外是 lumos 最後一行輸出字面 `null`。那種情況下 `notes_for_changed` 的 `fails[-1]` 仍會出錯，但真的 lumos 不會這樣印，不列發現。
- **`LUMOS_COMMAND_NOTES` 列進登記表**：考題通過；我沒有另外追登記表的所有讀取端。

圖譜鏡頭依派工詞未做。repo 沒有改動，我的實驗資料夾已刪。

總結：安裝路徑的編碼修法符合官方文件，只有一條低風險的 minor（標準輸出是 `None` 時合併器會壞掉）。
