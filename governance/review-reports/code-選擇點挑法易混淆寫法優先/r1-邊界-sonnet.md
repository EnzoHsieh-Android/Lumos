severity: minor

## B1 分級表的防呆分支(值非 int 1 到 3 的類別當第 3 級)沒有任何測試守得住
severity: minor
blocking: 否(行為目前正確:正式路徑上 `_choice_tier_problems` 已把壞值擋成整張表判壞,防呆分支走不到;只是計劃〈做法〉寫了這條行為而測試抓不到)
引句:「lv = {c: (tiers.get(c) if type(tiers.get(c)) is int and tiers.get(c) in (1, 2, 3) else 3) for c in cats}」

1. 輸入:直接呼叫 `_choice_pick_iter` 或 `_choice_pick`,傳 `tiers={"API": True}`(布林當 1)或傳一個少列類別的 tiers(例 `{"API": 1}`,其餘類別查不到)。
2. 在複本實驗,兩種改壞都跑 `python3.14 scripts/test_lumos.py -k choice_pick`,結果都是 21 passed, 0 failed:
   - 改壞 A:拿掉 `type(...) is int`,讓 `True` 通過 `in (1, 2, 3)`。
   - 改壞 B:查不到或值壞的類別預設從 3 改成 1。
3. 為什麼抓不到:`t_choice_pick_tier_*` 系列只用正式的 `tables["tiers"]` 與 None、`{}`,沒有案例餵壞值或缺類別的 tiers 進挑法函式。
4. 怎麼補:加一案傳 `tiers={"API": True}` 或 `{"API": 1}`,斷言挑到的壞法與運算子類(第 3 級)的預期相同。
5. 影響:只要以後有人動這段防呆,沒有測試會紅。

## 已讀,無 finding(附實測)

- **`_choice_tier_problems`(`configs/ast-grep/kotlin-android/check.py`)**:在複本把 `CHOICE_TIERS["API"]` 分別改成 True、"1"、0、4、1.0、None,每一個都回報問題。缺類別、多類別兩個方向都讀過,沒問題。
- **`_choice_disposition` 的 new_sha 比較**,實際呼叫結果如下:
  - 帳上 new_sha 相同 → survived。
  - 帳上 new_sha 不同 → None。
  - 帳上缺欄位 → None。
  - via 是 cov → 不比,照舊 survived。
  - 最新一筆是 no_result 或 killed → 不看 new_sha。
  - 呼叫端沒傳 new_sha(None)→ 不比,照舊。
- **`_choice_x_new_sha`**:只在 status 是 mutant 時取值。not_unique 的行在 `_choice_kill_pick` 與 `_choice_push_judge` 傳 None,不會誤判;`mutant` 行的 identity 一定存在,所以不會炸。
- **`_choice_pick_iter` 分級**:
  - `tiers=None` 與 `{}` 走舊路徑。
  - 每級各自照 `categories` 順序取出再用同一種子打亂,同一級行為與舊版相同。
  - 上一級產不出壞法時產生器自然往下一級走。
  - 只有 `_choice_file_points` 一處呼叫 `_choice_pick`,`more` 與合批換候選都經過同一個 partial,沒有繞過分級的路徑。
- **身分不唯一的候選不會退到下一級**:挑到的第一個候選身分是 None 時,`_choice_pick` 直接回傳,不往下一級走。這跟加等級之前一致,也符合計劃〈做法〉的退級條件(全被排除、產不出編輯、全在跳過集合);不唯一是行層級判定,各候選通常一樣,所以不列 finding。
- **`_choice_kill_pick`**:存活但 new_sha 不同的行現在落進 `first`(原本落進 `again`),順序只影響先後,不影響是否重跑。
- **`_choice_ledger_status` 與 choice-points 的 `nsha`**:只收有 identity 的行,not_unique 的行不比壞法。這兩處與 `--reach-only` 沒有測試守,是作者已自報的範圍,這裡不再重列。
- **規則包版本錯位**:舊 check.py 沒有 `tiers` 鍵,`tables.get("tiers")` 得 None 而靜默退回舊挑法。計劃〈實務隱患〉與 REVISIT 已涵蓋,不列。
- **依覆蓋判的存活不比壞法**:這是計劃明文決策(覆蓋指紋含壞法內容),`_choice_seg_fill` 與 reach 有效性會用新 new_sha 另判,不列。

我跑過的複本已用字面路徑刪除,repo 本身沒動。

最嚴重:minor
blocking 條數:0
