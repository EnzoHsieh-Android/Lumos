severity: major

## 發現

### 1. 等待上限沒有任何測試從下限釘住:改成只等二十分之一,全部測試照綠
severity: major
blocking: 是
引句:「return box.get(timeout=max(total, 0))」
file: `scripts/lumos:48164`
歸因:有證據的原有漏查(修前 b520d6d 的 `th.join(max(total, 0))` 同樣沒被釘住,本輪改寫那一行時沒補上)

1. 輸入:Prometheus 或管理介面對方 3 秒才回 200,整段上限 10 秒。對的行為是收下。
2. 我在副本把這行改成 `box.get(timeout=max(total, 0) / 20)`(只等 0.5 秒)。
   - `-k deploy_observe_http` 17 個案例全綠。
   - `-k mgmt` 9 個案例全綠。
   - `-k deploy_observe` 215 個案例全綠。
   - `-k deploy_verify` 175 個案例全綠。
3. 直接呼叫 `_dv_http_get(url, {}, 10, 4096, False)`,對方 3 秒後回 `{}`。
   - 修後原版:`('ok', 200, b'{}')`,3.0 秒。
   - 改壞版:`('fail', None, '逾時(超過 10 秒還沒送完)')`,0.5 秒。
   - 後果:正常但稍慢的 Prometheus 查詢會被判成「驗不了」(結束碼 2),管理介面慢回也一樣。
4. 修前版同樣有這個洞:`th.join(max(total, 0) / 20)` 在 b520d6d 副本也是 16 個案例全綠,探針同樣回 0.5 秒逾時。
5. 原因:測試裡只有「對方比上限慢、必須逾時」(A、B、G),沒有「對方慢但在上限內、必須收下」。其餘案例的假伺服器都是立刻回。
6. 建議:加一條案例,上限 4 秒、假伺服器 1.5 秒後回 200,要求分類是 ok。

### 2. S10 條款句「結果在等待到點後才交回時應照樣收下」跟程式相反,測試 L 也已經測不到東西
severity: major
blocking: 是
引句:「結果在等待到點後才交回時應照樣收下」
file: `docs/lumos-toolchain-knowledge/Projects/部署後驗收第二批_計劃.md:175`
歸因:有證據的修復回歸(這句和預期值表 S10 的 L 列是本輪新寫的,對應的程式機制也是本輪換掉的)

1. 本輪把等待改成 `box.get(timeout=...)`,等到點就丟 `queue.Empty` 並回「逾時」。到點之後才交回的結果一律被丟掉,這句寫的是相反的行為。
2. 同一條 S10 的 G 案例也跟這句衝突:上限 1 秒、對方 1.5 秒後才回,預期是分類失敗、說「逾時」。這個測試在修後是綠的。同一條條款的兩句話互相矛盾,照字面實作會做錯。
3. 預期值表 L 列寫的是「主執行緒的等待先返回、讀取之後才交回 200」,新程式不可能出現這個狀況。
4. 測試 L(`scripts/test_lumos.py` 的 `t_deploy_observe_http_total_deadline` 裡)把 `threading.Thread.join` 和 `is_alive` 換掉。新的 `_dv_http_get` 完全不呼叫這兩個函式,所以替換沒有作用,L 只剩「正常請求回 200」。
5. 這個測試只能擋住「改回舊的 join 加 is_alive 寫法」。現在綠不代表「結果交回的時機」被驗過。
6. 建議:把句子改成「結果在上限內交回時收下;到點才交回算逾時」,L 改成可實際重現的案例,見發現 1 的建議。

## 無發現的項目

- 修補 ①(`_dv_wait_left`):
  - 變異還原成 `int(x + 0.999)` 後,S2 C 與 S5 G 翻紅。
  - 整數秒案例(30、175、1 秒)沒變。
- 修補 ②(佇列)的各條路:
  - 每條路徑恰好 `put` 一次。
  - 對方回 404、204、302、本文過大、例外、底層逾時、連線被拒,主執行緒拿到的都是該路徑那一筆。
  - 被放棄的執行緒事後丟例外,只進佇列、不印到錯誤輸出。
- 新測試的殺傷力(逐道改壞):
  - 拿掉 `AADSTS`、`ResourceGroupNotFound`、`Forbidden` 任一個,S6 ⑯⑰⑱ 各自翻紅。
  - 把「權杖只拿一次」改成每次都拿,S7 D 兩條翻紅。
- 管理介面(`_dv_mgmt_get`)走共用讀取函式後:
  - 404、非 200、逾時、過大、壞 JSON,對外說法跟第一批相同,既有 `-k mgmt` 回歸全綠。
  - 一個極小差異:連線階段逾時以前印「連不上或回應不完整(URLError…)」,現在印「回應太慢」。這是 r1 K 條款的明文規定,兩者都是結束碼 2,不當發現。

## manifest 判定

- claim 1(`scripts/lumos` 約 48138,`open(`):誤報。實際行是 `with urllib.request.build_opener(*handlers).open(req, ...) as resp:`,離開區塊就關連線,HTTPError 路徑也有 `e.close()`。
- claim 2(約 48156,`threading.`):誤報。屬併發題,這個 repo 判範圍外。

## 圖譜鏡頭

- 固定席節點:`Systems/部署後驗收` 是這批的家,`bound-tests-gate`、`guard-kill`、`lumos-cli-lifecycle`、`測試假綠形態`、`lumos-cli-read`、`design-loop` 這幾個帶 INVARIANT 的節點,都不涉及深度驗收的程式碼。
  - 這份 diff 沒有動它們各自綁定的行為(綁定測試、guard kill 的 rc、reinject sentinel、search 排除規則、處置閘第五步),判不影響。
  - `pitfalls-code-loop`(RISK)只是被審的對象,不受影響。
- 家節點宣稱「請求放在背景執行緒、主執行緒最多等整段秒數」,跟程式一致。
- 筆記裡的 `[test:]` 綁定:`t_deploy_observe_http_total_deadline` 存在,但見發現 2,綁定測試的 L 案例不具殺傷力。
- 其餘「超出上限只列名」的節點,這份 diff 沒碰到它們的檔,判不影響。
- 殘留題:`git diff 44174e3..2d8ecdf --stat -- governance/residual-index.json` 輸出為空,沒有改這個檔。這次沒有新增殘留,沒有問答換編號或換 checker 的情形。

## 三問

1. **原問題修了沒:**
   - 「還要等 0 秒」已修。
   - 結果被丟掉的那個縫已修:改成只從佇列拿結果,不再先 `join` 再看 `is_alive`。
   - 但發現 2 說明,聲稱驗這個縫的案例 L 現在是空的。
2. **修補處的正常、錯誤、相鄰路徑:**
   - 正常、404、204、302、過大、例外、底層逾時、代理與不走代理,都對。
   - 相鄰的 `_dv_mgmt_get` 回歸 9 個案例綠。
   - 唯一缺口是發現 1 的「慢但在上限內」。
3. **新發現在修前、修後的結果:** 見發現 1 的第 4 點。發現 1 兩版都有,發現 2 只在修後。

## 側記

- `AGENT` 的角色卡 `be-api-compat`:CLI 的結束碼語意、收據與基準檔格式沒變。新程式讀第一批留下的基準與收據沒問題。舊程式讀新清單會略過 `observe`,這點計劃書〈回退〉已寫明。
- `AGENT` 的角色卡 `be-authz`:這是 CLI、沒有端點,不適用。
- 權杖只會送到格式驗過的 `endpoint` 主機,不印出、不寫檔。

總結:最高等級 major
