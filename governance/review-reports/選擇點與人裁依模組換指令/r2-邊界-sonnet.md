severity: minor

沒有附加段。

我在凍結副本與 `scripts/lumos` 之間逐項對過。七個鏡頭裡,(1)(2)(7) 沒找到會擋的問題。(2) 的單純 `test` 路徑:`_GRADLE_UNIT_TASK_RE` 接受它,`_kill_merge_ready` 不依賴覆蓋或變體名,`_KillPrep._measure` 在 `_KillCovBase.start` 回 None 時只回「覆蓋接不起來」。找到的六條都是預期值列或說法對不上現行程式,寫不出或測不準。

### F1 S12 同名那一組在最後的列,輸入造不出所稱的情境
severity: minor
blocking: 否:只影響這一列測試能不能抓到「最後一組是只記錯誤列的組」那條收樹分支,實作行為不受影響。

- spec 位置:預期值表 S12 第四列。
- 問題:這一列要測「沒用到樹的組是最後一個組時也要收」,輸入寫成依序 `moneyOnly`、`zeroIsRejected`、`cartOnly`,最後再放一條綁 `zeroIsRejected`。分組字典照「配方第一次出現的順序」插入,所以組序是 `(android, core/money)`、`(android, 同名哨兵)`、`(android, feature/cart)`。末尾那條同名配方只是併進第二組,不會把哨兵組挪到最後。走訪到的最後一個組仍是 `feature/cart`,它用樹、自己收樹。
- 後果:把「只記錯誤列的組是最後一組也要收樹」那段拿掉,這一列照綠。這一列要有殺傷力,配方順序得改成 `moneyOnly`、`cartOnly`、`zeroIsRejected`。
- 佐證:`file: scripts/lumos:33751` 是 `groups.setdefault((_gp, _gm), []).append(r)`,組序由第一次出現決定。`file: scripts/lumos:33796` 的同名分支只記錯誤列後 `continue`。
- 引句:「最後再放一條綁 `zeroIsRejected`(同名那一組是這個平台走訪到的最後一個組)」

### F2 S2 斷路器列的輸入會讓合併基準先失敗,斷路器到不了
severity: minor
blocking: 否:預期值照這個輸入造不出,測試寫的人會當場發現,不會產生錯的實作。

- spec 位置:預期值表 S2 斷路器那一列。
- 問題:假腳本對 `:feature:checkout:impl:` 的合併呼叫一律不寫結果檔。但每組開跑的第一步是 `_kill_merge_base`,它先跑一次合併基準,指令形狀與快篩相同(多個 `--tests`)。基準拿不到結果檔就走 `_kill_merge_off(…, "合併基準:…")`,整組直接關快篩,一次斷路器計數都沒累積。
- 後果:`merge_trips` 不會出現,`module_groups` 裡會是 `merge_off`。預期「只有 `feature/checkout/impl` 那一項帶 `merge_trips`」成立不了。
- 佐證:`file: scripts/lumos:35569` 的 `_kill_merge_ready` 與 `_kill_merge_base` 是先基準後快篩。既有 `t_choice_kill_merge_breaker`(`file: scripts/test_lumos.py:164206`)用依壞法序號區分的 `__merge__` 假腳本,基準照綠、只讓快篩逾時。這一列要改成「基準照綠、壞法套上後的合併呼叫才不寫結果檔」。
- 引句:「假腳本對 `:feature:checkout:impl:` 的合併呼叫一律不寫結果檔」

### F3 「同一時間只開一棵樹」在多平台交錯時不成立
severity: minor
blocking: 否:只是資源與同時開樹數的說法不實,不改判定。

- spec 位置:〈不做〉組數上限那一條、〈共用工作樹〉平行那一條、〈成本〉平行那一條。
- 問題:走訪順序是配方第一次出現的順序,不是依平台聚在一起。兩個平台交錯時,組序可以是 `(A,None)`、`(B,None)`、`(A,m1)`。A 的第一組不是 A 的最後一組,所以樹要留著給 `(A,m1)`;接著 B 開自己的樹。同一程序內同時開著兩棵,數量等於交錯中的平台數。
- 後果:〈不做〉「同一個程序裡各組依序跑、同一時間只開一棵樹」與〈平行〉「同時開著的樹數等於子程序數」都不實。S12 的兩平台列(`android`、`android2` 各一條配方)只測了不交錯的情形,沒覆蓋交錯。
- 佐證:`file: scripts/lumos:33751` 的分組插入序;`file: scripts/lumos:33759` 的 `for (plat, gmod), plist in groups.items()`。
- 引句:「同一個程序裡各組依序跑、同一時間只開一棵樹」

### F4 S9 第二列的「沒被追蹤的新檔」輸入在新建資料夾時被摺成一行,不會被扣掉
severity: minor
blocking: 否:警告多印一次,不會漏警告,只是這一列的輸入描述不夠精確。

- spec 位置:〈問題單 13 點處置〉只有簿記檔改過(`untracked=True`);預期值表 S9 第二列。
- 問題:`_dirty_non_bookkeeping(…, untracked=True)` 用 `--untracked-files=normal`。整個資料夾都沒追蹤時,git 只回一行資料夾路徑。例如某個 repo 的 `governance/` 底下沒有任何已追蹤檔,只多一支 `governance/code-loop/n.md`,輸出就是 `?? governance/`。這個字串不等於 `_BOOKKEEPING_FILES` 的任一項,也不以 `_BOOKKEEPING_DIRS` 的任一項開頭,所以不被扣掉,警告照印。
- 後果:S9 第二列「只有用量帳與代碼審留痕資料夾裡一支沒被追蹤的新檔 → 沒有警告」要成立,測試固定件裡留痕資料夾的上層必須先有已追蹤的檔。spec 沒寫這個前提;沒寫的話照字面造固定件會紅。
- 佐證:我在臨時 repo 實測,輸出 `?? governance/|`。`file: scripts/lumos:27827` 是 `_dirty_non_bookkeeping`,用 `startswith(_BOOKKEEPING_DIRS)` 比對;`file: scripts/lumos:49145` 是 `_BOOKKEEPING_DIRS`。
- 引句:「工作目錄沒提交的只有用量帳,與代碼審留痕資料夾裡一支沒被追蹤的新檔」

### F5 S6 的例外與「字面值不准為了讓測試過而改」自相矛盾
severity: minor
blocking: 否:只影響那一句警告的比對,其餘比對仍有效。

- spec 位置:〈沒寫表的專案不變怎麼釘〉。
- 問題:對照怎麼來寫「那份字面值之後不准為了讓測試過而改」。例外一條又寫「對照的字面值在這一句上以改之後為準」。S6 的固定件裡簿記檔(治理帳)必然髒,改前輸出有那句警告,改後沒有,所以這一句的字面值只能改成跟新輸出一致。
- 後果:這一句在測試裡是拿改後輸出當期望,等於同義反覆。
- 建議寫法:把這一句改成明確的「期望這一句不出現」,不要用「以改之後為準」。
- 引句:「對照的字面值在這一句上以改之後為準,並在測試裡註明」

### F6 截斷提示的 `--only` 指令對含空白的檔路徑不能照抄
severity: minor
blocking: 否:只有路徑含空白或殼層元字元的專案才碰到。

- spec 位置:〈選擇點端〉截斷時點名跨組沒到齊的行(`_choice_kill_cross_hint`);預期值表 S2 跨組截斷那一列。
- 問題:spec 印的是 `  lumos choice-kill --only <檔>:<行>`,並宣稱「可照抄」。檔路徑沒寫要不要加引號,現行同類輸出(`--only` 補的提示)用的是 `_kill_esc(loc)`,不加引號。專案裡有 `My Module/Foo.kt` 這種含空白的路徑時,貼上就拆成兩個參數。
- 後果:S2 跨組截斷那一列只用不含空白的路徑,測不到這一點。
- 佐證:`file: scripts/lumos:94161` 的 `(choice-kill --only {_kill_esc(loc)} 補)` 同樣不加引號。
- 引句:「出口:調大 `--max-seconds`,或照提示用 `--only <檔>:<行>` 一次跑一行」

最嚴重等級:minor;blocking 共 0 條。
