severity: minor

## A1 `_scope_rows` 的錯誤字串格式跟同型輔助函式不同
severity: minor
blocking: 否
file: `scripts/lumos:16370-16380`(`_clause_bindings_for`)對照 `scripts/lumos:15563`(patch 新增的 `_scope_rows`)

做法本身一致。專案裡既有「讀不了就照實講」的寫法是回傳 `(值, err)` 這種二元組,`_clause_bindings_for` 就是這樣。`_scope_rows` 也回 `(rows, err)`,呼叫端用 `if not rows:` 照實印出原因。這不是第二種做法。

差異只有兩點。既有函式的 err 是 `類名: 訊息`,新函式只放 `e.__class__.__name__`。既有函式 catch `(ValueError, OSError)`,新函式只 catch `ValueError`。`_scope_rows` 的輸入是已讀進記憶體的 `text`,沒有 I/O,所以只 catch `ValueError` 合理。err 只有類名,使用者看不到是哪個條款號超長,這會讓除錯資訊比同型函式少。

我講不出具體的失敗行為,所以只列 minor,不要求改。

引句:「    except ValueError as e:        return [], e.__class__.__name__」

## 條款號排序:全檔已只剩一種寫法
- patch 新增的三處排序都是 `key=lambda c: int(c[1:])`:`_scope_cover`(patch 779 行)、`_spec_trace_scope`(1190 行)、`_choice_scope_route1`(1687 行)。
- 全檔既有的條款號排序也都是 `key=lambda x: int(x[1:])`,只差 lambda 的參數名,例如 `scripts/lumos:14903`、`15681`、`16602`、`82052`。
- 只有 `scripts/lumos:14774` 多了 `if x[1:].isdigit() else 0`。那是 r6 之前就有的舊行(patch 沒動它),守的是人裁資料可能壞掉的情況,跟本次範圍無關。
- 新增的 `sorted(by_no)`、`sorted(vals)` 排的是範圍項號整數,不是條款號,不算第二種寫法。
- 結論:沒有引入第二種做法,不列問題。

## 手冊 `skills/lumos-code-loop/SKILL.md` 新補的兩句
- 位置:接在「首輪派審前先自己變異」之後,放在「一輪怎麼跑」第 1 步裡。這一步內有幾段並列、縮排相同、以粗體開頭的段落(首輪先變異、先表態、Android 盲判、修訂輪先準備修補鏡頭、派審查員前先機械查),新增這段與它們同形,位置合理。
- 寫法:沿用「粗體標題句。條件,做法(出處卷證路徑)」的格式,出處也寫到卷證,跟既有段落一致。
- 長度:新段落是一整句長文,中間多層括號和分號,比隔壁幾段都長。但「先表態」「Android 情境題要盲判」兩段本來就更長,所以不算已長到該拆。
- 整個檔 86 行,「一輪怎麼跑」是密度最高的一節。這一段再加幾次,才值得把「變異補測試」整段搬進 `commands/` 或獨立小節。現在不構成維護風險,不列 finding。

最嚴重 severity:minor;blocking 共 0 條
