severity: major
model: claude-sonnet-5-6

claude-sonnet-5-6

## 第一問:分層與依賴方向

**一致,沒有跨層直呼。**

- **check.py**:`--skill` 給多次仍走原本那條鏈:`_alert_args` → `alert_pack_main` → `alert_pack_problems` → `_alert_read` / `skill_problems`(`configs/ast-grep/kotlin-android/check.py:2631-2657`)。
- **取值方式**:沿用既有的 `_argv_values`(`check.py:2349`)。這支檔裡的 `--first` 本來就可以重複給(`check.py:2373`)。`_ALERT_MULTI` 的寫法跟旁邊的 `_ALERT_VALUED`、`_ALERT_FLAGS` 同型。
- **指路檢查**:`_skill_pointer_problems` 剝圍欄時用工具既有的 `_visible_lines`,沒有自己另寫。

## 第二問:命名與錯誤處理

**大致一致,有兩條小的不一致(F2、F3)。**

- 多支技能檔讀不到時,仍用 `_alert_read` 回 `(tag, 訊息)`,再併進 `probs`,跟旁邊型錄那段一樣(`check.py:2613`)。
- 「只能給一次」的訊息沒改。
- `kotlin規則包`、`csharp規則包` 新增的 `WHY:` 行,`[出處:]`、`[因:]` 都有寫,符合前綴表。

## 第三問:第二種做法

「入口頁加附檔接起來讀」在這份 diff 的測試裡有三種寫法:

| 寫法 | 位置 | 接哪些檔 |
|---|---|---|
| `_skill_doc_text(repo, rel)` | `scripts/test_lumos.py:170` | 代碼審目錄頁加各章,章名單從目錄表解析 |
| `_csskill_text()` | `scripts/test_lumos.py:157608` | C# 入口頁加 `security.md`,名單寫死 |
| 就地 `"\n".join(…)` | `scripts/test_lumos.py:162533` | 入口頁與 `security.md` 的同名節 |

另有只讀單一附檔的寫法(`_csperf_skill_text("performance.md")`)。那是沿用既有函式,不算新做法。產品程式 `check.py` 自己也接一次 `--skill` 清單,那是被測行為。

用 `git show 7b2dec206:scripts/test_lumos.py` 查過,基準版沒有 `_skill_doc_text`、`_cl_chapters`、`_csskill_text`,三種寫法都是這次帶進來的。

### F1
severity: major
- 嚴重度附註 ⚠(兩個共用函式接的範圍本來就不同,是否降級交編排者)
- blocking:是
- 位置:`scripts/test_lumos.py` 的 `_csskill_text`、`_skill_doc_text`、`t_csharp_idioms_privacy_section`
- 對照:`scripts/test_lumos.py:170`、`:157608`、`:162533`
- 問題:同一件事開了兩個共用函式,外加一處就地拼接。`_skill_doc_text` 只認代碼審那一支技能,C# 拆檔後沒有接上它,另開一支。下一個拆附檔的技能沒有明顯該沿用哪一種。
- 建議:收成一支。讓 `_skill_doc_text` 依入口頁查附檔名單:代碼審照目錄表解析,C# 給明列清單。`_csskill_text` 改成呼叫它,或直接拿掉。162533 行只取節,可保留切節,但檔案名單走同一處。

引句:「"""寫了規則標註的技能文件(入口頁加資安附檔)接起來的全文,跟自檢的 --skill 給兩次比的是同一份。"""」

依據: file: `scripts/test_lumos.py:170`

### F2
severity: minor
- blocking:否
- 位置:`scripts/test_lumos.py` 的 `_csskill_text`
- 對照:`scripts/test_lumos.py:161748` 的 `_csperf_skill_text`
- 問題:兩個名字幾乎一樣。`_csperf_skill_text()` 只回入口頁,`_csskill_text()` 回入口頁加資安附檔,從名字看不出差別。`t_csharp_idioms_nuget_audit_recipe` 就把原本的前者換成了後者。
- 建議:併進 F1;若保留,改成看得出有接資安附檔的名字。

引句:「skill = _csskill_text()」

依據: file: `scripts/test_lumos.py:161748`

### F3
severity: minor
- blocking:否
- 位置:`configs/ast-grep/kotlin-android/check.py` 的 `alert_pack_problems`
- 對照:`check.py:2631`(同函式其他參數都是單一形狀)、`check.py:2373`(`--first` 先整理成固定形狀才往下傳)
- 問題:`skill` 同時收單一路徑或一串路徑,裡面再用 `isinstance` 分辨。我查到唯一的呼叫端是 `alert_pack_main`(`check.py:2713`),傳的只會是清單或 `None`,單一路徑那一支沒有人用。
- 建議:`skill` 固定收清單或 `None`,拿掉型別判斷。

引句:「read = [_alert_read(p, "<skill>", "技能文件") for p in ([skill] if isinstance(skill, (str, os.PathLike)) else skill)]」

依據: file: `configs/ast-grep/kotlin-android/check.py:2373`

## 順帶看到的(不屬架構對齊,不計數)

⚠ `t_csharp_idioms_skill_no_contradiction`(約 `scripts/test_lumos.py:160002`)仍只讀 `_CSSKILL_REL` 入口頁。它呼叫的 `_cs_skill_contradiction_problems` 說明寫的是檢查「技能文件整份」。拆檔後附檔裡的矛盾句是否漏檢,請交給找 bug 的席位確認;我沒有實跑。

我沒有建臨時目錄、沒有寫任何檔,所以沒有要刪的東西。

不對齊共 3 條,其中 major 1 條。
