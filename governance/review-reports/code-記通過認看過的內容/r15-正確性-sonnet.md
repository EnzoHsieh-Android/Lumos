severity: minor

沒有找到擋推送等級的問題。`scripts/lumos` 的三處手解沒有漏掉任一邊。以下五條都是 minor。

## F1
severity: minor
blocking: 否

引句:「block = _insp.getblock(at) if (at := _lc.getlines(str(p))[cls.__firstlineno__ - 1:]) and _re.match(rf"class {cls.__name__}\b|@", at[0]) else []」

呼叫端只接 `(OSError, TypeError)`,有兩種情況會漏接,讓整個挑測試當掉:

1. **動態建立的類別(比修之前差)**:`type()` 或 `namedtuple` 建的類別沒有 `__firstlineno__`,會丟 `AttributeError`。舊寫法的 `getsource` 丟 `OSError`,會被接住。
2. **較前面分檔的長字串裡有 `@` 開頭的行**:行號剛好等於目標類別的行號時,`getblock` 丟 `tokenize.TokenError`。症狀跟這次要修的當掉一樣。

兩種現在的測試檔都沒有踩到。出事時是大聲當掉、推送被擋,不會放行。改法是把 `AttributeError`、`SyntaxError`、`tokenize.TokenError` 一起接;或改用語法樹找類別,就不需要切塊。

依據:repro: 在 `scripts/` 的複本上跑 `python3.14 test_lumos.py --suite docs --list`
- 在 `test_003_rel_cascade.py` 補空行,讓第 1133 行(`_guard_hang` 的行號)是字串裡的 `@@ -1 +1 @@`,下一行收字串。結果 rc 1、列出 0 支,尾端是 `tokenize.TokenError: ('EOF in multi-line string', (2, 1))`。
- 分檔加 `_pt_x = collections.namedtuple("_pt_x","a")`,再加一支呼叫 `_pt_x(1)` 的 `t_` 測試。新版 rc 1,`AttributeError: type object '_pt_x' has no attribute '__firstlineno__'`。把那一行改回 `_insp.getsource(fn)` 後 rc 0、列出 132 支。

## F2
severity: minor
blocking: 否

引句:「測試檔前後多幾行,文件子集選出的名單不能變。以前類別的行號拿去切測試總檔,多一行就可能選錯或當掉。」

`t_docs_suite_list_survives_line_shift` 守不到它描述的那個退步。把修法整個改回舊寫法,它照樣綠。原本的當掉要靠行號剛好對上,檔案一變動,固定的「多 1 行、多 7 行」就碰不到了。這次的退步目前只有 `t_docs_suite_class_source` 抓得到。

依據:repro: 在複本把 `_class_source(fn) if isinstance(fn, type) else _insp.getsource(fn)` 改成 `_insp.getsource(fn)`,各用 `-k` 跑。`t_docs_suite_list_survives_line_shift` 是 `3 passed, 0 failed`,`t_docs_suite_class_source` 是 `3 passed, 1 failed`。

## F3
severity: minor
blocking: 否

引句:「人裁接受之後又改、輕量記滿兩筆後又改,擋的是另外兩道、原因碼不同」

「人裁接受之後又改」不一定有東西擋。人裁已涵蓋最後一輪時,`_review_cover_over_cap` 回 `None`。接下來只有跑滿回顧會擋(`cap-accept-risk`),而它只管有卷證資料夾的迴圈;沒有卷證資料夾的照收。同一次筆記對照的 `483b0fb6…` 判定檔也寫了「沒有卷證資料夾就照收」,補寫時漏掉了這個限定。

依據:file: `scripts/lumos:105215`(`_review_cover_over_cap` 裡的 `if decision: return None`),以及 `_cap_retro_record_block` 的 `if not st["applies"]: return None`。

## F4
severity: minor
blocking: 否

引句:「lumos 自己叫的 git 都繼承(唯一例外是產審查材料的隔離環境」

「唯一例外」不成立。`_ledger_inherited` 回傳的清單包含 `GIT_NO_REPLACE_OBJECTS` 與 `GIT_GRAFT_FILE`(git 把這兩個列在 local-env-vars 裡)。所以讀寫帳的幾個 git 呼叫不繼承它們。`_ledger_drop_inherited` 更是直接從整個程序的環境拿掉,由 `scripts/lumos:2878` 呼叫。這句寫了兩處(`lumos-cli-lifecycle` 的兩條 WHY)。

依據:repro: 在複本載入主程式,先設入口那組環境變數,再對本 repo 呼叫:
- `_ledger_inherited` 回傳含 `['GIT_GRAFT_FILE', 'GIT_INDEX_FILE', 'GIT_NO_REPLACE_OBJECTS']`
- `_ledger_drop_inherited` 之後,兩個防護變數都是 `None`

程式行為不是這份材料改的。帳本指令裡比兩個提交那條路是否因此看得到替身物件,我沒有驗,建議另查。

## F5
severity: minor
blocking: 否

引句:「結論:**比過的版本裡,沒有該跑沒跑、或選錯的測試**,所以沒有要補跑的。」

卷證把 `34c8f30be` 叫「目前主線」,但這條分支接的主線是更新的 `4faf73553`(#467)。分支頭本身(多了兩支測試)也沒比,卷證沒有講這個限制。我補比了分支頭:修前、修後都是 132 支,名單相同,所以結論仍成立。

依據:repro: `git log --oneline 34c8f30be..4faf73553` 列出 #467 的提交;複本上 `--suite docs --list` 兩版的差集是空的。

## 五個必答

**① `_class_source`**

| 情況 | 後果 |
|---|---|
| 兩支分檔有同名頂層類別 | 載入器直接拒跑,走不到這裡 |
| 函式裡的巢狀類別 | 不在 `globals()`,不會查 |
| 模組層縮排的類別(在 `if`、`try` 裡) | 丟 `OSError`,少讀一段;目前沒有這種類別 |
| 有裝飾器 | `__firstlineno__` 是第一個裝飾器那行(實測),切得到 |
| 行號超過檔尾 | 切出空清單,換下一支檔,不會當掉 |
| 類別不是這些檔定義的 | 被 `__module__` 條件濾掉 |
| 動態建立、或 `@` 撞行號 | 當掉,見 F1 |

- 拿掉 `|@` 分支,兩支新測試照樣綠,因為現在沒有帶裝飾器的類別。日後有了,逐字比對那一項會紅。
- 另有一個既有限制(不是這次改的):找輔助名字的正規式要求底線後接小寫,所以 `_SrcOnly`、`_Cov`、`_SbBox` 這類類別從來不會被讀,可能少挑。

**② 找不到時**

`OSError` 被接住後,快取成空字串,那支輔助類別就安靜地不參與比對,可能少挑且沒有提示。
- 比修之前好:舊寫法是安靜地讀錯幾行,或直接當掉。
- 對現有類別有守衛:`t_docs_suite_class_source` 會紅。

**③ 兩支新測試**

| 改壞的方式 | `class_source` 測試 | `line_shift` 測試 |
|---|---|---|
| 改回 `getsource` | 紅 | 綠(F2) |
| 回傳到檔尾 | 紅 | 綠 |
| 少切最後一行 | 紅 | 綠 |
| 拿掉 `\|@` 分支 | 綠 | 綠 |

**④ 接主線的三處衝突**

- `_nodehome_cat_sizes` 與 `_nodehome_cat_blobs` 兩邊都留到了:`_run_fed` 加上 `env=env`。
- `env=None` 時等同主線行為;`_run_fed` 只設 `stdin`,不會跟 `env` 互相蓋掉。
- 兩處各拿掉 `env=env`,`t_cover_freeze_ignores_git_settings` 都紅(25 過 1 紅)。改回 `input=` 那兩種我沒有重跑。
- `_ReviewCoverBox` 分三次問:逾時、回非零、空輸出分別仍是 `timeout`、`git`、`git`。淺層複本判定與相對路徑的解法沒變。
- 舊寫法把路徑放在最後、用 `split(…, 2)`,本來就不會切錯帶換行的路徑。這次改動只是符合專案規則,行為沒變。

**⑤ 名單比對卷證**

- 60 個版本的數字核得上。
- 「只抽 20 個」、「歷史沒比讀圖譜那組」、「其餘 40 個沒比」都有講清楚。
- 缺的是 F5 那一點。歷史各版的名單我沒有重跑。

## 證據與筆記

- `Ef11d5e10702a`、各棧別題與已放行的密鑰命中跟這份材料的改動無關,前輪已答。
- 圖譜鏡頭列的合約(design-loop、lumos-cli-read 等),這份材料的程式改動沒有碰到。
- 其他筆記改動(`審查材料兩個小問題`、`補抓掛鉤…`、`審過的內容`、`測試執行器`、`pitfalls-code-loop`)我沒看出跟程式對不上的地方。

實驗都在 `/tmp/lumos-seat-work/code-記通過認看過的內容/正確性-sonnet/` 的複本上做,只用 `-k` 子集和 `--suite docs --list`。做完已刪掉這一層,repo 的 `git status` 是乾淨的。