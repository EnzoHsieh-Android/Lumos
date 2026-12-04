severity: minor

我先檢查了鎖 `.warming`,該檔不存在,所以沒有鎖要處理。

## 三問

**問 1 分層與依賴方向:對齊。**
- 新加的 `deadline=None` 選填參數沿著 `_lens_git_dl`(`scripts/lumos:72939`)那條鏈往下傳:`_lens_trusted_ref`(`scripts/lumos:67939`)、`_trusted_decl_ref`(`scripts/lumos:67947`)、`_lumos_config_at_ref`(`scripts/lumos:67906`)、`_mainline_ref`(`scripts/lumos:73437`)、`_lens_full_sha`(`scripts/lumos:73418`)。
- 這跟 `_push_rev`(`scripts/lumos:72947`)、`_push_mainline_full` 已有的寫法一樣。
- 我逐層追過,`_trusted_decl_ref` 到 `_lens_git` 之間沒有漏傳 `deadline` 的 git 呼叫。
- `_unseen_prep` 改呼叫 `_choice_skip_dirs_at`,依賴方向是「推送前提醒 → 選擇點的讀法」,沒有反向,也沒有跨層直呼。
- 唯一的例外是 `_diff_range_ends`,見發現 4。

**問 2 命名與錯誤處理:大致對齊,有一處不一致。**
- 逾時一律回 `None`,再由呼叫端轉成 `{"error": "逾時"}`,跟 `_unseen_prep` 原有的寫法一樣。
- 測試替身補 `**_k` 與現有慣例相容(`scripts/test_lumos.py` 裡 `**k:` 有 153 處、`**_k` 有 34 處)。
- 不一致的是 `_json_at_ref` 自己手寫截止時間,見發現 1。

**問 3 第二種做法:有 1 處手寫截止時間、1 處讀設定的條件跟選擇點不同。**
- 發現 1 是手寫截止時間。
- 發現 2 是讀設定的條件跟選擇點不同。
- `memo` dict 這個寫法本身是專案原有做法的變形,不算全新機制,見發現 3。

## 發現

1. `_json_at_ref` 自己手寫剩餘預算,而且連帶改變了 `deadline=None` 的行為
severity: minor
blocking: 否
引句:「timeout = min(timeout, _git_timeout(deadline))」
佐證:`scripts/lumos:72931`(`_git_timeout(deadline, cap=20)`)、`scripts/lumos:9988`、`scripts/lumos:52180`(都是 `_git_timeout(deadline, cap=timeout)`)、`scripts/lumos:72939`(`_lens_git_dl`)
- 說明一:鄰居要「給 timeout 又吃截止時間」時,寫法是 `_git_timeout(deadline, cap=…)`,或用 `_lens_git_dl`。這裡改成自己算 `min(...)` 再判 `<=0`。接手的人會在兩套寫法之間猜哪一套才是標準。
- 說明二:原本 `_lens_git(..., binary=strict)` 沒傳 `timeout`,實際單次上限是預設的 20 秒,`timeout=10` 這個參數一直是死的。現在無條件傳 `timeout=timeout`(`scripts/lumos` 約 74025–74036 行)。
- 結果:`deadline=None` 的既有呼叫端(`scripts/lumos:74096`、`scripts/lumos:74097`、`_arch_targets_at`,以及經 `_lumos_config_at_ref` 的各條路徑)上限從 20 秒變 10 秒。
- 這跟 docstring 與計劃筆記「None 時行為不變」的說法對不上。這是結構上的不一致,不是我判的 bug。

2. `_unseen_prep` 讀 skip_dirs 前多了一道工作目錄的條件,選擇點本身沒有
severity: minor
blocking: 否
引句:「dirs = _choice_skip_dirs_at(rr, rng, deadline=deadline)[0] if _choice_skip_dirs_in_worktree(rr) else []」
佐證:`scripts/lumos:80912`(選擇點本身 `skip_dirs, warns = _choice_skip_dirs_at(repo_root, rng)`,無條件讀可信版本)、`scripts/lumos:80852`(`_choice_skip_dirs_in_worktree` 原本只用來決定要不要印警告)
- 說明:修補的目標是「提醒的支數跟選擇點實際略過的一致」,但讀的條件變成兩套。
  - 選擇點:一律讀可信版本。
  - 提醒:只在工作目錄原文提到 `skip_dirs` 才讀。
- 可信版本有 `skip_dirs`、工作目錄刪掉時,兩邊結果會不同。docstring 已承認這一點,說是「只提醒、方向安全」。
- 接手的人要記住「兩邊取同一份設定,但觸發條件不同」。這是為了省 git 呼叫而做的取捨,屬於鄰居本身沒有現成對照的判斷。

3. ⚠ 交編排者:跨函式共用的 dict 參數叫 `memo`,專案既有的同類做法叫 `cache`
severity: minor
blocking: 否
引句:「任何例外 → error「例外 <類名>」,不往外丟。memo(選填 dict):推送判定算三格時同一個 dict 傳三次,宣告與共用材料只算一次;」
佐證:`scripts/lumos:81598`(`_choice_changed_cached` 的 `cache=None`,key 帶 `("changed", rng, at_sha)`)、`scripts/lumos:81979`(`_choice_spec_calc` 的 `cache=None`,「給一個 dict 時同一輪只算一次」)、`scripts/lumos:81993`(`_choice_guard`)
- 說明:專案內「同一輪判定只算一次」的選填 dict,慣例名是 `cache`。
  - 這裡的 key 是 `"decl"`、`"prep"` 這種固定字串,沒帶範圍,所以不能跨範圍共用。
  - `memo` 在專案裡只有遞迴內部記憶化的先例,例如 `_tg_class_has_body(..., memo=None)`(`scripts/lumos:56590`)。
- 結構是對的(同樣是選填 dict、`None` 時不快取),所以是命名與 key 形狀的問題,不是新機制。
- 我標 ⚠ 是因為專案裡 `cache` 的 key 形狀本身也不統一,不硬判。這條不在這輪修補的差異裡,是前幾輪留下的,只依派工單的要求順帶列出。

4. 「截止時間一路傳到每一層」還有一處漏傳:`_diff_range_ends`
severity: minor
blocking: 否
引句:「ref, note = _trusted_decl_ref(root, base, no_mainline_reads_base=False, why_text=_TRUSTED_REF_WHY_SKIP, deadline=deadline)」
佐證:`scripts/lumos:37609`(`_diff_range_ends` 遇 `A...B` 會跑 `git merge-base`,上限是固定的 `_disp_git_timeout()`,不吃截止時間)
- 說明:`_choice_skip_dirs_at` 開頭先呼叫 `_diff_range_ends(root, rng)`,沒傳 `deadline`。`_unseen_prep` 自己更早就呼叫同一支,也沒傳。
- 這輪新增的計劃筆記依據表寫「截止時間一路傳到每一層」,這一處不符。
- 實際影響只限範圍字串用 `...` 的情形。我讀到的 `_codeloop_disp_range` 產出多半是 `..`,所以風險低。
- 接手的人會猜「為什麼這支不吃預算」。這支是鄰居既有的函式,屬既有缺口,不是這輪新引入的。

## 總結

不對齊共 4 條,其中 major 0 條
