severity: minor

## C1 選擇點清單與 `--reach-only` 兩個呼叫端傳 new_sha 改壞了,沒有任何測試會紅
severity: minor
blocking: 否 目前程式行為正確,只是計劃宣稱「四處一致」的守衛缺兩處。
引句:「        disp = _choice_disposition(evs, key in waived, bound, new_sha=_choice_x_new_sha(x))」

1. 輸入:帳上最新一筆是 survived、不是依覆蓋判的,帳上 new_sha 是舊挑法的運算子壞法。新挑法挑到 API 壞法。
2. `t_choice_disposition_survived_new_pick` 只走 `_choice_disposition`、`_choice_kill_pick`、`_choice_push_judge`、`_choice_layer_survivors` 四處。`_choice_ledger_status`(choice-points 印帳上狀態,傳 `new_sha=(new_sha_of or {}).get(k)`)和 `_choice_reach_only`(`new_sha=_choice_x_new_sha(x)`)沒有案例。
3. 我已重現。在複本裡把這兩處的 new_sha 拿掉,這些改壞後分別跑 `-k choice_reach_only`(7 passed, 0 failed)和 `-k choice_disposition`(15 passed, 0 failed),全綠。
4. 改壞後的後果:
   - choice-points 會把舊壞法的存活印成「存活」,畫面顯示的卻是新壞法。這正是計劃第二條 WHY 要消除的錯位。
   - `--reach-only` 會替「其實判成沒紀錄」的行補覆蓋分類。
5. 怎麼補:
   - 對 `_choice_ledger_status` 傳 `new_sha_of` 給同一組三種帳(舊壞法、缺欄位、相同),斷言輸出字樣。
   - 對 `_choice_reach_only` 同理,至少斷言 `want` 不含舊壞法的行。
6. `-k choice` 整組在複本裡跑了超過 30 分鐘沒跑完,我手動中止,所以只驗了上面兩個子集。作者自報的 1232 綠我沒有重驗。

## 已讀,無 finding(照資料狀態五問,追到最後挑到哪個壞法、帳上判成什麼)

- **① 新舊互讀**
  - 舊帳存活沒有 `new_sha`:`last.get("new_sha") != new_sha` 為 True,判成 None(沒紀錄)。`t_choice_disposition_survived_new_pick` 的「帳上缺 new_sha 欄位」有案例。
  - 舊型錄或舊規則包沒有 `tiers` 鍵:`tables.get("tiers")` 回 None,走不分級舊挑法。`t_choice_pick_no_tiers_unchanged` 有案例。
  - 舊呼叫端不傳 tiers 或傳 `{}`:`if tiers:` 為假,整個當一級。同級內的洗牌用同一份 `categories` 順序、同一個種子,逐項等於改之前。
  - 殺掉、放行、過期、no_result、依覆蓋判的存活都不看 new_sha,符合計劃。
  - 依覆蓋判的存活不看 new_sha,在 `_choice_disposition` 裡仍回 survived。`_choice_kill_pick` 靠 cov_sha(含壞法內容)擋住沿用。推送前閘會把它當存活,不是缺紀錄。覆蓋分類是整行的屬性,所以這是計劃明寫的取捨,不算錯判。
- **② 寫一半**
  - `_choice_tier_problems()` 是純函式,每次 `choice_tables` 都對模組常數重算,沒有半讀狀態。
  - 少鍵、多鍵、`True`(`type(v) is not int`)、`"1"`、0、4 都會回報,`lumos` 讀表整張判壞。
  - 如果 `CHOICE_TIERS` 被換成非字典,`mod.choice_tables` 拋例外,`lumos` 轉成「讀表失敗」。
- **③ 衍生資料**
  - new_sha 在 `_choice_identity` 算一次,是 `sha256(new)[:16]`。
  - 五個呼叫端的壞法都來自 `_choice_compute` → `_choice_file_points`,跳過集合一律是 `_choice_skip_here` 或 `_choice_skip_read`,所以挑到的壞法與 new_sha 相同。
  - 五個呼叫端是:選擇點清單、`_choice_kill_pick`、`_choice_layer_survivors`、`_choice_reach_only`、`_choice_push_judge`。
  - 選擇點清單的 keys 含 `not_unique`(identity 為 None)那行,不會進 `nsha`,所以不比壞法。`_choice_x_new_sha` 對 `not_unique` 也回 None,兩邊一致。
  - 推送閘在帳為空時 skip 是 `{}`,跟其他呼叫端等價。
- **④ 時間**
  - 主線改等級後,只有「非覆蓋、未放行、最新是存活、挑到的壞法換了」的行會被重跑一次,方向是多跑、不漏判。殺掉與放行不受影響。
  - 計劃〈實務隱患〉已寫明,版本錯位也有 REVISIT。
  - S7 驗證紀錄顯示實驗專案上這條一行都不觸發,所以只有單元測試守著它。
- **⑤ 不可逆**
  - 只讀帳,不改寫帳。`git revert` 即回到原挑法,重跑只多花時間。
- **釘值測試 S10、S11**
  - 8 行的新列號(C-18、C-20、C-22、C-23、C-28、C-29、C-30、C-31)與〈預期值表〉相符,類別等級的先後(API 第 1 級、SBR 第 2 級、運算子第 3 級)也合理。new_sha 是實跑值,我沒獨立算,沒有發現矛盾。
- **be-api-compat**
  - `_choice_disposition(..., new_sha=None)` 與 `_choice_pick(..., tiers=None)` 都是新增的選用參數,舊呼叫端不受影響。
  - 表多一個 `tiers` 鍵,舊版 `lumos` 讀新規則包時直接忽略。
  - 治理帳的欄位沒有改。
- **be-authz**
  - 本次沒有新增或改動的端點或授權路徑,不適用。

最嚴重:minor
blocking 條數:0
