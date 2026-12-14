severity: minor

審查對象:`D/r3-repair-code.patch`(`scripts/hooks/claude/deploy-verify-hook.py` 加兩份文件)。我讀了每個 hunk 與所在函式,也追了呼叫者。`_SPAWNING` 與 `_fb_carry` 沒有別的呼叫端,`scripts/test_lumos.py` 也沒有 monkeypatch 它們。`_fb_save` 只有 `_cluster_fallback` 一處呼叫,測試只直接呼叫 `m._fb_fit`。`_STATE` 在這支鉤子裡沒有撞名。鎖檔 `.warming` 不存在,沒東西要處理。

## 逐角度結論

- **1 逐行:** 只找到下面第 1 條。
- **2 被刪的行為:**
  - 舊的「這次有讀的 repo 修剪沒選到的目標」被刪掉,是有意的設計變更,文件有同步改。
  - 舊的「超過 2 MB 整份不寫」仍留著,但只在只剩這次讀到的目標還放不下時才發生。
  - 舊的讀不到目標沿用 `slot[key]=prev`,現在改由 `_fb_carry` 保留。差別只在 prev 超過 7 天或在未來時會被丟掉,這兩種本來就只寫不比,等價。
- **3 跨檔追蹤:** 見上方呼叫者結果。`_exit_on_signals` 的呼叫端(`_cluster_fallback` 與主程式)和 `_spawn_kubectl` 的兩個呼叫端(讀指令一處、`_fb_read` 一處)都沒被改名弄壞。
- **4 到 7:**
  - 沒找到可重用的既有函式:`_hookshared.py` 沒有「超過上限先丟最舊」這種東西。
  - 沒有可推導的重複狀態或死碼。
  - `_fb_save` 的 `fresh=frozenset()` 預設值若被漏傳,會讓全部目標都可被丟。目前只有一個呼叫端,所以講不出具體失敗情境,不列。
  - `_fb_fit` 每次存檔整份序列化一次,沒有重複讀寫。
- **8 慣例:** 沒有能逐字引出且指出違反那一行的規則。

## Findings

**1. `_fb_fit` 用估算值決定要不要重新整份確認,丟光舊目標後剛好放得下也會回 None**

引句:「over -= len(_fb_dump({k: repos[repo]["targets"].pop(k)}))」

- 丟掉一個目標後,估算的減少量只算 `{k: t}` 的長度。
- 那個 repo 被清空時,實際還少了 repo 鍵與 `{"targets": {}}` 外殼,所以估算偏少。
- 估算若到最後一個舊目標都還大於 0,迴圈就結束並 `return None`,沒有最後那次整份確認。
- 結果:丟光舊目標後其實放得下,卻整份不寫,基準卡住、同樣的變化每次收工重複補記。這正是 r2 要修的症狀,只是縮到一條邊界上。
- 觸發條件:這次讀到的部分距離上限不到約 30 到 40 位元組(外殼大小)。實務上極罕見,所以降為 minor。
- 同一案例:
  - claim:丟光舊目標後剛好放得下時應存檔。
  - input:`/A` 有這次讀到的 `c\tf`,`/B` 有舊的單一目標 `c\to`,`_FB_BASE_MAX` 設成只含 `/A` 的序列化長度(328)。
  - expected:`_fb_save` 回 None、檔案寫出。
  - case_source:我自造,不在 `D/r2-behavior-cases.json` 範圍內。
  - before(5eed1329,`hook_before.py`):`_fb_save(d,'S',repos)` 回「叢集基準超過 2 MB,整份沒寫」,檔案不存在。
  - after(b5415eed,`hook_after.py`):`_fb_save(d,'S',repos,{("/A","c\tf")})` 回「叢集基準只算這次讀到的就超過 2 MB,整份沒寫」,檔案不存在。直接呼叫 `m._fb_fit(repos,{...})` 回 None,實際只含 `/A` 的 body 長度正是 328,放得下。
  - comparison:修前也不寫,所以不是退步,是修補不完整。回的訊息「只算這次讀到的就超過」在此案例是錯的。
- 建議:迴圈結束後再整份序列化一次,長度夠就回 body。
- 歸因:有證據的原有漏查
severity: minor
- blocking: 否

## 三問

**① 原問題的修復效果有何行為證據?**

- **訊號被例外吞掉:**
  - 原問題:`_spawn_kubectl` 開程序期間記下的訊號,在開程序丟非 OSError 時被吞掉。
  - 現況:補收已移到 `finally`,讀程式可確認。
  - 實跑:`python3.14 scripts/test_lumos.py -k t_deploy_spawn_signal_window` 通過 2 項,其中一項是 ValueError 案例。
  - 限度:我沒有把 `finally` 改回去做變異驗證。
- **基準超過上限整份不寫:**
  - 實跑:`-k t_deploy_cluster_base_size_trim` 通過 5 項,含丟最舊、這次讀到的不丟,以及「只算這次讀到的就超過」才回 None。
  - 限度:除了上面第 1 條的邊界外,我沒找到其他漏洞。
- **被擠出前 6 個的目標基準被刪:** `-k t_deploy_cluster_unselected_kept` 通過 2 項(第 7 個目標的基準保留,下次補記)。

**② 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**

- **讀指令路徑(舊 `_SPAWNING` 的另一個呼叫端):** 只改了鍵名,語意不變。
- **讀不到、寫不成的路徑:** 分別由 `_fb_carry`(讀不到)與 `slot[key]=prev` 加 `fresh`(補記寫不成)保住舊基準。
- **新副作用:**
  - 清單拿掉的目標現在會留到 7 天才丟。
  - 在 7 天內加回清單時,會跟舊基準比較,可能補記一筆沒有收據的待驗收。
  - 文件已寫明這個設計,講不出比設計預期更糟的場景,不列為 finding。

**③ 新發現的同一案例在修前、修後各是什麼結果?**

只有第 1 條。修前與修後都是整份沒寫(見 finding 1 的 before/after),修後只是縮到更窄的條件。

總結:最高等級 minor,會擋下的 0 條

暫存目錄 `/tmp/lumos-seat-work/code-部署後驗收第三批/通才-sonnet` 由編排者依派工詞的字面指令收。
