severity: minor

測試品質席(T)。做法:在 `--shared` 複本裡共跑 31 種改壞,每種都先清 `__pycache__`,再跑 `-k choice_pick`、`choice_tables`、`choice_disposition`、`batch2_stable`、`batch3_stable` 五個子集。沒翻紅的,另外用更廣的子集重跑:`choice_points`、`choice_reach`、`choice_layer`、`choice_survivor`、`choice_ledger`、`choice_push`、`choice_aux`(`choice_reach` 就含 `t_choice_reach_only`)。複本已用字面絕對路徑刪除,repo 本體未動(`git status` 只剩原本就有的 `docs/.governance-log.jsonl` 修改與審查目錄)。

## 結果總表
| 改壞 | 結果 |
|---|---|
| 分級順序反過來(1,2,3 改 3,2,1) | 紅:pick 4、disposition 6、batch2/3 各 1 |
| 同級不打亂 | 紅:pick 2、batch2/3 各 1 |
| 同級換種子 | 紅:pick 2、batch2/3 各 1 |
| `if tiers:` 永不進 | 紅:pick 3、disposition 6、batch2/3 |
| `_choice_pick` 不轉傳 tiers | 紅:pick 3、disposition 6、batch2/3 |
| `_choice_file_points` 不傳 tiers | 紅:pick 1、batch2/3 |
| 跳過集合(skip)不比 new_sha | 紅:pick 15、disposition 1 |
| 處置判斷不比 new_sha | 紅:disposition 5 |
| 比對反過來 | 紅:disposition 12 |
| 依覆蓋判的存活也比 new_sha | 紅:pick 2、disposition 1 |
| 缺欄位當相同 | 紅:disposition 4 |
| 殺掉也比 new_sha | 紅:disposition 1、push 2、pick 3 |
| 呼叫端不傳 new_sha:`_choice_kill_pick`、`_choice_push_judge`、`_choice_layer_survivors` | 各紅 2 條(disposition) |
| `_choice_x_new_sha` 恆回 None | 紅:disposition 6 |
| check.py 不報少鍵、不報多鍵、不驗型別(True)、放行 4、放行 0 | 紅:choice_tables 各 2 條 |
| check.py 把 3 判成非法 | 全面紅 |
| check.py 不接自檢 | 紅:choice_tables 12 |
| 型錄等級值改動(NUL 改第 3 級、SBR 改第 3 級、API 改第 2 級、UOI 改第 2 級) | 全紅(pick 1 到 2 條,SBR、API、UOI 另有 batch2/3 紅) |

## T1 `_choice_ledger_status`(選擇點清單帳上狀態)傳 new_sha 被改壞,測試不紅
severity: minor
blocking: 否——被改壞的只是 `choice-points` 清單上的文字標示,不會判錯殺掉或存活、也不會記錯帳。作者自報屬實,這裡補上重現。
引句:「disp_of = {k: _choice_disposition(idx.get(k) or [], k in wk, bound if bound is not None else {str(e.get("killing_test")) for e in idx.get(k) or []},」
1. 把 `new_sha=(new_sha_of or {}).get(k)` 改成 `new_sha=None`。
2. 跑上面五個子集加 `choice_points`(142)、`choice_layer`(62)、`choice_survivor`、`choice_ledger`、`choice_push`、`choice_reach`、`choice_aux`,全綠,零紅。
3. 現有測試沒有任何一支造出「帳上是舊挑法的存活、這次挑到新壞法」再走 `choice-points` 狀態,看它會不會被列成存活。
4. 要補的測試:帳上 new_sha 與新挑法不同的存活行,`_choice_ledger_status` 不能回存活文字。對應條款是 S9 的第五個呼叫端。

## T2 `--reach-only` 呼叫端傳 new_sha 被改壞,測試不紅
severity: minor
blocking: 否——只影響 `--reach-only` 補覆蓋分類時選哪些行。壞法換過的存活行會被多補一次或漏補,不是判決錯誤。作者自報屬實。
引句:「if x["status"] != "mutant" or _choice_disposition(idx.get(key) or [], key in waived, guard["bound"], new_sha=_choice_x_new_sha(x)) != "survived":」
1. 把這個呼叫改成不帶 `new_sha`。
2. 跑 `t_choice_reach_only` 及整個 `choice_reach`(15)、`choice_points`、`choice_layer` 等,全綠。
3. `t_choice_reach_only` 的帳上存活事件沒有帶「壞法已換」的情境。
4. 要補的測試:帳上存活的 new_sha 與現在挑到的不同,`--reach-only` 要把它當沒紀錄、不補 reach。

## T3 `_choice_pick_iter` 的「查不到或非 int 1 到 3 當第 3 級」防呆,沒有測試守
severity: minor
blocking: 否——正式路徑上 check.py 的 `_choice_tier_problems` 已擋掉少鍵與壞值,這段是第二道;擋住它的測試是 S3,所以目前行為正確。
引句:「lv = {c: (tiers.get(c) if type(tiers.get(c)) is int and tiers.get(c) in (1, 2, 3) else 3) for c in cats}」
1. 把 `else 3` 改成 `else 1`,或拿掉 `type(...) is int and`(True 會被當第 1 級),五個子集全綠。
2. 沒有一支測試給 `_choice_pick` 傳帶缺鍵或布林值的 tiers 字典。
3. `else 3` 改成「只認 1、2」是等價改壞(結果都落第 3 級),不算抓不到。
4. 要補的測試:給 `tiers={"API": True}` 且同行有 ROR 節點,斷言挑到 ROR 而不是 API。這能證明守的是 `_choice_pick_iter` 這一層,不是只靠 check.py。

## 已讀,無 finding
- **S1、S2、S4、S5、S8 的預期值來源**:S1 的列號 C-28 與 S4 的 C-32 照計劃預期值表;S2 與 S5 的期望值是主線 `702672534` 改之前跑出來寫死的獨立基準。這些預期值都不是呼叫新程式產生的。
- **S1、S4 的「改前會挑到運算子」前置斷言**:有前置斷言,這些測試分得出新舊挑法。
- **S8 退級路徑**:①型別前提排除、②API 候選進跳過集合、③全用盡三條都走真的 `_choice_file_points`。S8 ②③所用的候選 new_sha 清單來自 `_choice_pick_iter`(被測程式的輸出),是 fixture 取值,不當預期值用;因 ① 是行為斷言、不依賴 new_sha,可接受。
- **S9 的四個呼叫端**:`_choice_kill_pick`、`_choice_push_judge`、`_choice_layer_survivors` 與 `_choice_disposition` 本身,有「舊壞法」「缺欄位」「相同壞法」三種帳上狀態,加上依覆蓋判的存活與殺掉兩個對照組。拿掉任一呼叫端的 new_sha、缺欄位當相同、殺掉也比,都會紅。
- **S10、S11 的 8 行重釘值**:列號與樣板(C-18、20、22、23、28、29、30、31)照計劃〈做法〉,new_sha 是新程式實跑。重釘值本身不獨立,但同級順序、分級順序與 tiers 傳遞被改壞時,`batch2_stable`/`batch3_stable` 都會紅(分級順序反過來、同級不打亂、同級換種子、不傳 tiers、型錄等級值改動各至少一種),所以重釘的 8 行確實守得住。
- **check.py 自檢**:少鍵、多鍵、True、字串 `"1"`、0、4 各有測試,拿掉任一道檢查都會紅。

最嚴重:minor
blocking 條數:0
