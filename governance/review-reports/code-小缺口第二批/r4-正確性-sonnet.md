severity: major

第四輪複看的結論:拿掉②的修補本身是乾淨的,沒看到它弄壞別的行為。唯一要處理的是一個推送會被擋的舊問題,與這次修補無關。

## F1 — 改了另一份已簽核計劃的預期值表,推送前檢查會擋(與這次修補無關)
severity: major
blocking: 是

引句:「Kotlin 整套通過時的輸出形狀 | stdout 恰好兩行」

依據: repro: `python3.14 -B scripts/lumos spec-gate --push-check 49acc21a3..61b4e76d3 --repo .`
```
[spec-gate 推送前] ✗ — 2 份計劃沒過(風險低計劃的留痕與測試、風險高計劃的預期值表簽核):
    • [預期值表] Projects/CSharp規則包地基與回合結束檢查_計劃.md:預期值表(指紋 c3e1e0624962)還沒簽,或簽完又改過表——lumos signoff 'CSharp規則包地基與回合結束檢查_計劃' --expected --note "<確認了什麼>"(簽核事件寫進治理帳,跟功能一起提交)
    • [預期值表] Projects/小缺口第二批_計劃.md:預期值表(指紋 7ad1614696e3)還沒簽,或簽完又改過表——lumos signoff '小缺口第二批_計劃' --expected --note "<確認了什麼>"(簽核事件寫進治理帳,跟功能一起提交)
```

file: `docs/lumos-toolchain-knowledge/Projects/CSharp規則包地基與回合結束檢查_計劃.md:396`

- **發生什麼:** 範圍 4 刪掉「只提醒,不影響退出碼」那句時,順手改了這份舊計劃預期值表裡 S21 的一列。表的指紋一變,原本的簽核就對不上。
- **修前修後:** 在 49acc21a3 上,這份表的指紋是 `ce88f34678d7`,跟治理帳 2026-12-08 那筆 `expected-signed` 一致。在 61b4e76d3 上是 `c3e1e0624962`。工作目錄裡未提交的治理帳也沒有新的簽核。
- **第二筆:** 小缺口第二批自己那筆是正常的「推送前要簽」步驟,不算缺陷。容易漏掉的是 CSharp 那一份。
- **怎麼修:** 推送前把兩份都簽好;或把那一列改回原文(它是 2026-12-07 的實測紀錄),改用另一行註記現況。
- **歸因:** 有證據的原有漏查。這個改動在 5d7c395cd 就進來了;`git diff --stat 9605df01d 61b4e76d3 -- '*CSharp規則包地基*'` 是空的,所以不是這次修補造成的。

## 三個問題

**① 原問題修好了沒:** 修法是整段拿掉,三類症狀所在的程式都不在了。
- `git diff 49acc21a3 61b4e76d3 -- scripts/lumos` 在規格閘那一段沒有任何改動區塊,跟主線逐字相同。`_test_in_tree` 也回到原樣。
- `_spec_gate_high_keeps`、`_keeps_seek_refs`、`_keeps_missing`、`_test_pathspec`、`_test_rev_state`、`_spec_gate_repo_rel` 等,在 scripts、skills、configs、docs 裡都查不到殘留引用。
- `scripts/test_lumos.py` 相對主線的差異裡沒有規格閘的改動。
- 我沒有替各個症狀逐一建小 repo 重跑。行為證據是「程式與主線相同」加上下面的測試。風險高走回主線行為(不驗),屬派工詞說的預期結果。

**② 正常、錯誤與相鄰路徑:** 成立。以下子集在 61b4e76d3 全綠:

| `-k` 關鍵字 | 通過數(失敗 0) |
|---|---|
| `t_spec_gate` | 649 |
| `t_csharp_lab_fixes2_keeps` | 4 |
| `t_canary_scope_lines` | 49 |
| `t_drift_ack` | 62 |
| `t_kt_catalog` | 326 |
| `t_disposition` | 113 |

問題單與本計劃的 `lint` 都是 0 問題。

**③ 新發現的同一案例修前修後:** F1 在修前(9605df01d)與修後都存在,主線上不存在。

## 其他核對

- **②有沒有被講成已上線:** 計劃寫的是「拆出去另開計劃,這批不做」。問題單寫「風險高的計劃:規格閘完全不驗」,跟程式一致。手冊與系統筆記的差異裡,沒看到宣稱②已上線的句子。
- **舊帳抽樣(行數核對,這次修補沒動它):** 審查帳裡行數超過 1800 的有 1019 筆,用現在的 `_scope_lines_dispatch_block` 回算有 126 筆會擋,沒有丟例外。這包含全部歷史,我沒有逐筆判斷是否誤擋。
- **證據 E7947f19bd62f(資源,`scripts/lumos:28755`):** 誤報: E7947f19bd62f 理由:`open` 在 `with` 裡,例外路徑也會關檔,開之前還先擋了非一般檔。
- **新增殘留:** `governance/residual-index.json` 在這個範圍沒有改動,治理帳新增列裡也沒有 residual 類。所以沒有換編號或改字重問的問答,也沒有第二個代理要核。
- **固定席筆記:**

| 筆記 | 判定與理由 |
|---|---|
| design-loop、guard-kill、lumos-cli-read、lumos-cli-lifecycle | 不影響。這次修補只把規格閘與 `_test_in_tree` 還原成主線,沒碰處置閘、殺傷力回傳碼、search 或 re-inject。 |
| bound-tests-gate | 不影響。沒有改合約測試閘;被刪的測試名沒有任何筆記綁著。 |
| pitfalls-code-loop | 不影響。這次修補沒碰分級與代碼審閘。 |
| loop-convergence-recording、kotlin規則包 | 這次修補沒動相關程式,筆記新增的敘述與上面跑過的測試一致。 |
| 只列名的其餘節點 | 這次修補是還原,沒看到影響;沒有逐篇打開讀。 |

臨時目錄 `/tmp/lumos-seat-work/code-小缺口第二批/正確性-sonnet` 已刪除;被審工作目錄沒有寫入。
