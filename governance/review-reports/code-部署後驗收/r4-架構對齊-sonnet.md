severity: minor

### A1 訊號處理器註冊跟鄰居的寫法不一樣,平台缺 SIGHUP 時連 SIGTERM 都裝不上
severity: minor
blocking: 否
引句:「for sig in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):      # 外層逾時、關終端、Ctrl-C」
file: `scripts/hooks/claude/deploy-verify-hook.py:1810`
1. 輸入:在沒有 `signal.SIGHUP` 的平台(Windows)上跑這支鉤子。
2. 這一行要先把整個元組算出來。`signal.SIGHUP` 丟 AttributeError,被下面新加的 `except (ValueError, OSError, AttributeError): pass` 吞掉。結果是 SIGTERM 也沒裝上。修前只裝 SIGTERM,在該平台是裝得上的。
3. 鄰居 `scripts/hooks/claude/stop-lint-hook.py:443` 的寫法是 `getattr(signal, "SIGINT", None)`、`getattr(signal, "SIGHUP", None)`,再濾掉 None,所以缺的訊號不會連累其他訊號。
4. 次要差異:stop-lint 在 `:444` 與 `:473` 會記下並還原舊的處理器,這支只裝不還原。這支是單次執行的程序,所以不算結構問題。
重現:未能重現(本機是 macOS,沒有 Windows 可驗)。
歸因:有證據的修復回歸。修前只有 SIGTERM,元組不含 SIGHUP;修後元組含 SIGHUP。兩版都是讀程式判斷,沒有跑 Windows。

### 三問
**1. 分層與依賴方向:對齊。**
- 修補新增的 `_first_exe`(:713)、`_whole`(:1591)、`_OutputTooBig`(:999)、`_NS_MAX`、`_OTHER_CLUSTER_FLAGS`(:587-588)全放在鉤子檔裡。
- 呼叫方向是鉤子內部,由下往上:`_whole` 被 `_problems`(:1552)和 `_verify_cmds`(:1605)呼叫。`_verify_cmds` 與 `_problems` 共用同一個函式,所以收工比對與照抄指令不會各算各的。
- 沒有鉤子去做主程式該做的事。這次修補沒動 `scripts/lumos`。

**2. 命名與錯誤處理:大致對齊,只有 A1。**
- 自訂例外 `_OutputTooBig(Exception)` 跟主程式的慣例一致。例:`scripts/lumos:9471 _SecevTimeout`、`:47557 _DvAbort`、`:54117 _E2eGateStop`。
- 它取代了拿內建 `OverflowError` 當自家訊號的寫法。`scripts/lumos` 裡的 OverflowError 都是處理真的數值溢位(`:2114`、`:9598`、`:51235`),沒有拿來當控制流程。這是把上一輪的不一致改回既有做法。
- 命名都用底線開頭加小寫,跟鄰居一樣。

**3. 第二種做法:沒有 major。我搜了這幾個詞:**
- `killpg`:鉤子 `_kill_group` 在 `:1089-1093`。鄰居有 `stop-lint-hook.py:271 _killpg`、`memory-sweep.py:936`、主程式 `:29970-29975`。這是上一輪就有的,不是這次修補新增,鄰居自己也三種寫法各異。
- `select.select` 與 `os.read(`:只有鉤子 `_read_capped`(:1069-1086)有邊讀邊數的寫法。鉤子目錄沒有同類既有函式。主程式 `:41731` 的解壓上限是另一種輸入(xz 串流),不能直接共用。這也是上一輪就有的。
- `_first_exe`:搜 `def _first_exe`、`_exe_of`、`os.path.basename(words[i])`。`_exe_of`(:758 附近)只認 kubectl 與 helm,`_first_exe` 回的是檔名,用來判是不是殼層。`_classify` 內 `:853` 與 `:855` 重複寫 `os.path.basename(words[i])`,沒改用 `_first_exe`。這是同檔內的小重複,講不出會讓人猜哪一套,所以不算 major。
- `_whole` 是把兩處原本重複的算式收成一個函式,是整併,不是新增做法。
- 訊號:見 A1,鄰居已有 `getattr` 加濾 None 的寫法。
- 正規式:`_SECRET_FLAGS` 加 `re.S` 沒有第二套消毒函式,仍走 `_redact`。`bypass-ask-hook.py:106` 也有用 `re.S`。

表態記錄裡沒有 `status=tension` 的題,所以沒有四欄要查。`py-memory satisfied` 指的 `:1428` 沒有對上修補差異,不影響這一席。

### 修補鏡頭三問(我這席的範圍)
- **有沒有把上一輪的不一致改回既有做法:** 有。`OverflowError` 改成專屬例外,對齊主程式慣例。`_whole` 收成單一來源。SIGHUP 與 SIGINT 的補裝對齊 stop-lint 的收法(「同一個收法」的意圖),但寫法沒跟到。
- **有沒有帶進新的不一致:** 只有 A1 一條 minor。
- **證據:** 兩版都只是讀程式判斷,沒跑。`git show` 修前版 `:1810` 附近只有 `signal.signal(signal.SIGTERM, _bye)`,修後是上面那個元組。鄰居對照是 `stop-lint-hook.py:443`。這是靜態對照,判斷能不能比、能不能歸因,只能算比得上、屬修復回歸,但沒有 Windows 環境實測。

不對齊共 1 條,其中 major 0 條。

整體最高等級是 minor:結構與分層都對齊,只有訊號註冊的寫法跟鄰居不同。
