severity: minor

## 三問

① 分層與依賴方向:沒有跨層直呼。`_so_own_words` 只多一個 `cache` 參數,`_so_claim_judge` 把同一份 `cache` 傳下去,跟 `_so_basis_atoms` 的傳法一致(`scripts/lumos:19205`、`scripts/lumos:19243`)。新常數 `_SO_BACK_PAT`、`_SO_CONSENT_WORD_PAT` 放在 `_so_` 區塊裡,跟 `_SO_DELEGATE_PAT` 並排,字串放常數、用時經 `_lazy_re` 編。這是 `_lazy_re` 一帶的既有做法(`scripts/lumos:7458`)。

② 命名與錯誤處理:`_so_` 前綴、`_PAT` 後綴、內部函式 `own` 都跟鄰居一致。塗白用 `" " * len(seg)` 保留位置,跟 `scripts/lumos:32946` 的 `masked = probe.replace(method, " " * len(method))` 同一種手法。`_so_own_words` 沒有自己的錯誤處理,依賴呼叫端先過 `_so_basis_atoms`,這跟 `_so_basis_atoms` 讓 `_so_claim_judge` 先擋掉壞引句的分工一致。

③ 有沒有第二種做法:沒有自創的平行工具。同意判斷重用 `_so_no_consent`,原子切法重用 `_so_atoms`,共用字判斷重用 `_so_shares_word`。測試端的 `mixed` 只是把鄰近幾行已有的 `_so_confirmed_clauses(_so_plan_text(...))` 組裝收成一個區域 helper,跟同一支測試上方的 `ok` 同型。不算第二種做法。下面兩條是結構正確但跟鄰居寫法不完全一致的地方。

### F1 共用 cache 多了一種 tuple 鍵,並且暗中依賴先前已經寫進去的字串鍵
severity: minor
blocking: no
引句:「a, b = cache[qid][0].span(quote)」
依據: file: `scripts/lumos:19217`
- 對照:`_so_basis_atoms` 用 `cache[qid or path]` 存 `(_SoText, err)`。鍵只有一種,字串的 Q 編號或路徑(`scripts/lumos:19187`)。
- 這次 `_so_own_words` 往同一個 dict 塞 `cache[qid, "own"]`(`scripts/lumos:19216`),一個 dict 裡出現兩種鍵形。
- 還有一個隱性順序:`cache[qid][0]` 沒有自己建,只在 `_so_basis_atoms` 先跑過時才存在。`_so_own_words` 單獨呼叫就會 KeyError。
- 鄰居的 `_so_basis_atoms` 是自己檢查 `not in cache` 才建。這裡沒有。
- 結構上不出錯,因為 `_so_claim_judge` 先跑完 `_so_basis_atoms`。要跟鄰居一致,可以另開一個區域 dict,或讓 `_SoText` 自己帶一個 `own` 欄位。

### F2 切段用的標點類別直接寫在函式裡,鄰居都是具名常數
severity: minor
blocking: no
引句:「cache[qid, "own"] = re.sub(r"[^,\uff0c。!\uff01?\uff1f;\uff1b\n]+", own, quotes[qid]["text"])」
依據: file: `scripts/lumos:19216`
- 對照:同檔的句尾與標點集合都是具名常數,例如 `_GIST_SENT_RE`(`scripts/lumos:27429`)、`_RESIDUAL_CLAIM_TAIL`(`scripts/lumos:35950`)、`_NS_PTR_PUNCT`(`scripts/lumos:61563`)、`_SO_BASIS_END_RE`(`scripts/lumos:19153`)。
- 這裡把切段的類別寫成行內字面,而且是 `re.sub` 直接用,沒走 `_lazy_re`。
- 這個 pattern 沒有佔有式量詞,所以不踩舊版 Python 載入問題。只是跟 `_SO_` 區塊「常數集中、用時才編」的慣例不同。
- `_SO_YES_PAT` 把 `、` 當分隔符,這個切段類別卻沒有 `、`。兩邊標點集合各自維護,日後容易飄開。

## 固定席

這次派工詞沒附固定席節點(鏡頭計算超時),所以沒有筆記要逐條回答。

最高等級:minor(兩條都不阻擋)。
