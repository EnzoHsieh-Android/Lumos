severity: clean

沒有找到跟既有做法不一樣的地方。

## ① 分層與依賴方向

這次修補沒有跨層。
- `_so_own_words` 取代 `_so_undelegated`。它只用同一組 `_so_` 函式:`_so_no_consent`、`_so_atoms`、`_lazy_re`、`_SO_DELEGATE_PAT`。依賴方向跟原本一樣(判一列舉證的函式往下呼叫判句子的函式)。
- 依據: file: `scripts/lumos:19199`
- 呼叫端 `_so_claim_judge` 只改了呼叫的名字和參數。依據: file: `scripts/lumos:19233`
- `_so_own_words` 內用 `quotes[qid]` 查回覆原文,沒有新增 `_SoSource` 以外的資料路徑。「人說的」這類不接受 P 編號,所以 `qid` 不會是 None,查表安全。
- `_so_confirmed_clauses` 的結構沒動,只在 `except` 裡多了一行輸出。

## ② 命名與錯誤處理

- 新名字 `_so_own_words` 跟鄰居一致:`_so_` 前綴、動詞或名詞片語、docstring 寫一句。
- 出錯時改成往 stderr 印「⚠ …」再回空集合,跟 repo 裡其他「降級但不擋」的處理同一個形狀。
  - 對照: file: `scripts/lumos:6742`(「⚠ … 解析失敗,用預設」)、`scripts/lumos:30196`(「⚠ 守衛節點已建好…」)
  - 本處: file: `scripts/lumos:20097`
- 訊息用 `e.__class__.__name__`,不印整段例外內文。這比 `scripts/lumos:6742` 直接印 `{e}` 更保守,不算不一致。
- `_SO_YES_PAT` 與 `_so_no_consent` 的改動只動字面和結構。`_lazy_re` 懶編譯與 `*+`(3.11 才有的寫法)的用法跟 `_SO_DELEGATE_PAT` 一致。
  - 對照: file: `scripts/lumos:7458`

## ③ 有沒有第二種做法或自創工具

- 沒有新增工具函式。「同意」判定仍只有 `_so_no_consent` 一處,新的 `_so_own_words` 是重用它,沒有另寫一套。
- `_SO_YES_PAT` 內的標點字元類(`[\s,、。!~;]|\.(?!\.)`)出現兩次,沒有抽成共用常數。它跟 `_SO_PUNCT`(`scripts/lumos:18829`)用途不同:`_SO_PUNCT` 是拆值時要去掉的字元,這個是同意句頭尾可容許的標點,而且要排除「...」。這屬風格,不列。
- 測試端沒有自創輔助。
  - 新增的 `import contextlib`、`import io` 寫在測試函式內,跟 `scripts/test_lumos.py` 裡 10206、21870 等處的函式內匯入一致。
  - `contextlib.redirect_stderr` 的用法跟 `scripts/test_lumos.py:2417`、`15758` 一致。
  - 新案例沿用既有的 `_so_plan_text`、`_so_repo`、`_so_json`、`check` 這組輔助函式。

## 固定席

這次沒附固定席節點,沒有可答的項目。

總結:最高等級為 clean。
