severity: minor

## A1 括號深度另寫一套(_tg_depth),同檔已有 `_rg_bracket_map`
severity: minor
blocking: 否

`_tg_const_cond` 判「最外層」時呼叫新加的 `_tg_depth`。`_tg_depth` 對每個 `||` 位置都重數前綴的括號個數,不查配對。同檔的 `_tg_mock_stubs` 在同一批改動裡已用 `_rg_bracket_map` 查配對。同一個 patch 裡的 `_tg_not_run` 也自己寫了 `seg.count(c) for c in "([{"` 的平衡判斷。三處各做一種括號判斷,沒有共用小工具。這是小工具重複,沒有改變行為,所以列 minor。
引句:「return name == "assertTrue" or not any(c.startswith("||", i) and not _tg_depth(c, i) for i in range(m.start()))」
佐證:既有做法 file: `scripts/lumos:55143`(`_rg_bracket_map` 的 docstring 寫明「測試防竄改比對的函式、斷言、try」都用它),以及 file: `scripts/lumos:55157`(`_rg_split_args` 的括號深度處理)。

## A2 `_tg_const_cond` 的「尾端 || true / && false」判法,與既有 `_tg_tautology` 重複
severity: minor
blocking: 否

既有的 `_tg_tautology` 已有 `tail = r"\|\|\s*true" if name == "assertTrue" else r"&&\s*false"` 這段尾端判斷。新加的 `_tg_const_cond` 用同樣的 regex 另寫一份,再加上「最外層沒有 `||`」的限制。計劃文件說明了為什麼不能直接用 `_tg_tautology`:它會把 `assertTrue(false)` 這種必紅的也當恆真。所以理由成立,這是有意分開的。問題是 `_tg_self_compare` 裡「訊息參數時取條件」的那行原樣複製了 `_tg_const_stmt` 的 `cond = args[0] if (kt or len(args)==1 or not _lazy_re(_TG_LIT_PAT)...) else args[-1]`。同樣的取條件規則現在有兩份,以後改其中一份容易漏另一份。
引句:「cond = args[0] if (kt or len(args) == 1 or not _lazy_re(_TG_LIT_PAT).fullmatch(args[0].strip())) else args[-1]」
佐證:file: `scripts/lumos:56295`(`_tg_const_stmt` 內的同一行取條件)與 file: `scripts/lumos:56310`(`_tg_tautology` 的尾端判法)。

## A3 `_tg_value_end` 自己掃括號深度,而且和呼叫它的 `_tg_mock_stubs` 已有的 `br` 並存
severity: minor
blocking: 否

`_tg_mock_stubs` 一開頭就算了 `br = _rg_bracket_map(sb)`,用它找 `every { … }` 的右括號。接著卻呼叫自帶 `depth` 掃描的 `_tg_value_end` 找 returns 值的終點。同一個函式裡有兩種括號判斷。專案裡其他「取值終點」的小工具(`_slot_value_end`)是另一個領域的自帶掃描,沒有被這裡沿用,所以沒有證據顯示 `_tg_value_end` 抄了某個既有 `_tg_` 函式。因此這條只列 minor。
引句:「end = _tg_value_end(sb, mm.end(), nl) if mm else None」
佐證:file: `scripts/lumos:55143`(`_rg_bracket_map`,已在 `_tg_mock_stubs` 內使用)。

## 對照過、沒有發現的部分
- `_tg_eq_sides` 把訊息與容差的位置交給既有的 `_tg_split_first_arg`,沒有另寫一套訊息或容差判斷。它事先去掉具名 `message =`。它用 `re.sub(r"\|(?:tol|delta)=.*\Z", ...)` 去掉容差,依賴 `_tg_split_first_arg` 回傳字串裡的 `|tol=`、`|delta=` 格式。這是耦合,但格式是既有函式自己產生的。
- 「斷言切一次往下傳」沿用既有慣例。`_tg_fn_cands` 先算 `spans = _tg_statement_spans(f)`,再傳給 `_tg_fn_findings(path, k, f, kt, spans)` 並在後面算 `sn`。`_tg_fn_findings` 的 `spans=None` 預設值,與既有 `_tg_expected_cands(..., so=None, sn=None)` 的「沒給就自己算」寫法一致。`_tg_self_compare`、`_tg_mock_echo`、`_tg_not_run` 都接收 `spans`,沒有跨層重切。
引句:「spans = _tg_statement_spans(f)                 # 切一次:單一測試判讀與下面的斷言變弱共用」

最嚴重 severity:minor;blocking 共 0 條
