severity: minor

## 四問

1. **讀獨立宣告檔:大致對得上,但讀法其實要拼三支。**
   - `_arch_legacy_at`(`scripts/lumos:79732`)只讀版本。它走 `_lumos_config_at_ref(..., strict=True, rel=...)`,分 ok、missing、unreadable、git-failed 四態,形狀不對一律算 unreadable。它不碰工作目錄,也不看大小。
   - `_residual_index_read_at`(`:81285`)的 `rev=None` 讀工作目錄。它的狀態字是 ok、missing、bad、unreadable,不是四態那一套。工作目錄那條用 `lexists` 加 `read_bytes`,會跟著符號連結走。
   - 設計要的「一支函式、版本給空值讀工作目錄、先看大小、不跟符號連結」,是這兩支各取一半,再加兩樣兩者都沒有的東西:`cat-file -s` 的大小預檢,和符號連結的判法。
   - 這不是第二種做法,也沒有跨層直呼。但〈依據來源〉說「既有的 `_arch_legacy_at` 與 `_residual_index_read_at`」已經是這個形狀,這句說過頭了(見 a1)。

2. **可信版本:這個加法最小,不會分出兩種做法。**
   - `_lens_trusted_ref`(`:79676`)只被 `_trusted_decl_ref`(`:79699`)呼叫。既有七個呼叫端(`:49619`、`:80022`、`:81862`、`:88044`、`:89615`、`:95945`、`:96075`)全都走 `_trusted_decl_ref`。
   - 所以加選填參數、預設關閉,不會讓既有呼叫端變成跟直接叫底層的兩種做法。
   - 把 `no-commit` 的判斷留在新呼叫端是對的。若併進 `_lens_trusted_ref`,既有呼叫端靠 `.get(why)` 取說明,`no-commit` 會讓它們原本「git-failed」那句說明變成無聲。
   - 小代價:新呼叫端要自己先判空樹再判提交存不存在,跟 `_lens_trusted_ref` 開頭的 `base == _EMPTY_TREE_SHA` 判斷重複了一份。

3. **分級:形狀對得上,抽共用函式也不改目標架構行為,但有一處文字要守住。**
   - `_residual_tier_hits`(`:81491`)回 dict,沒有的鍵不放。`_residual_tier_reasons`(`:81162`)把 dict 轉成理由句清單。設計「一支算結果、一支轉理由句」照這個形狀。
   - 現在的 `_pitfall_tier`(`:81246`)已經半個「收齊」:殘留命中時,會在理由句後面接「;另命中風險型樣或新告警」。只是殘留命中後提早回傳,不會再往下算。
   - 設計改成先收齊再一起回,方向相容。
   - `_arch_targets_config`(`:79619`)那行條件是 `_path_special_chars(pat) or "/" not in pat or 第一段含 *?[`,三件事併成一則警告。
   - 設計只抽「斜線與第一段」那一半。只要 arch 那邊仍把 `_path_special_chars` 用 or 接上、警告句不變,行為就不變,S23 也守得住。
   - `_pitfall_tier` 只有兩個呼叫點(`:81877`、`:81946`)。設計說「把物件一起回給呼叫端」,等於改回傳形狀(見 a2)。

4. **簽名:沿用了既有路徑,只有一處另立判法。**
   - `_anchor_files_for`(`:45745`)回靜態的 `ANCHOR_FILES`,在消費專案是它跟 `_VENDORED_ALL` 的交集。「宣告檔存在才多回一支」是第一個動態項,但不另立機制。
   - `cmd_anchor_verify`(`:48226`)的名單對不上,現在只對 `scripts/hooks` 收集,收進 `_extra_msgs`,JSON 欄位叫 `roster`。設計重用同一個收集器和欄位,另寫訊息。這是沿用,而且理由成立(既有訊息叫人改程式裡的名單,對資料檔不對)。
   - `cmd_anchor_approve`(`:48325`)對 `_anchor_files_for` 的清單逐檔算雜湊,不存在的只提醒。多一道讀不懂拒絕核可,是在既有路徑前面加檢查。
   - 沒有基準線檔時,verify 現在在開頭就 `return 0`。設計要在那條早退前先查宣告檔,這是行為改動,但設計已經明寫。
   - 另立判法的是「基準線檔在版控裡」那一查(見 a3)。

## a1 宣告檔讀法的依據句說過頭,版本路徑與大小預檢沒說接哪一支既有函式
severity: minor
blocking: 否 讀法本身可實作,只是依據與落腳點沒寫清楚,不改變架構
引句:「版本給空值就讀工作目錄(殘留索引的讀法 `_residual_index_read_at` 已經是這個形狀)」
- 既有做法:`_arch_legacy_at` 只讀版本,走 `_lumos_config_at_ref`,四態(file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79732`)。`_residual_index_read_at` 才有工作目錄那條,但狀態字是 bad 而不是 unreadable,而且跟符號連結(file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81285`)。
- 兩支都沒有大小預檢,`_json_at_ref`(`:86781`)也是整份讀進來。設計的大小上限和符號連結拒絕,等於替這一支宣告檔另立了一套讀法。
- 建議:在〈做法〉1 明寫版本路徑是「`cat-file -s` 預檢加 `_lumos_config_at_ref(strict=True, rel=...)`」,工作目錄路徑才是新寫的一段。〈依據來源〉把「同一支」改成「狀態字沿用 `_arch_legacy_at`、工作目錄形狀沿用 `_residual_index_read_at`」。這樣不會有人以為整支可以照抄,也不會多長出第四種狀態詞。

## a2 `_pitfall_tier` 改成多回一個物件,同一次要守住兩種既有理由句的寫法
severity: minor
blocking: 否 兩個呼叫點都在同一個函式裡,改動範圍小,只要條款把既有文字釘住
引句:「`_pitfall_tier` 改成先收齊殘留、敏感路徑、風險型樣三種理由再一起回,任一種有就是 high,理由用分號串起來」
- 既有做法:殘留命中時是 `";".join(why) + ";另命中風險型樣或新告警"`。只有風險型樣時,理由句是「命中風險型樣或新告警」,兩種寫法不同(file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81246`)。回傳是 `(tier, why)` 二元組,兩個呼叫點在 `:81877` 和 `:81946`。
- 設計把它改成統一收集後,S16 要求「沒有宣告檔時既有欄位的值相同」。若統一用分號串,殘留加風險型樣、單獨風險型樣這兩種字串會悄悄變掉。
- 另外,回傳形狀改了(多一個物件),測試或其他程式若直接解二元組會壞。
- 建議:在 S16 或做法 4 補一句「無宣告檔時,理由句逐字不變,含『另命中風險型樣或新告警』那一尾」。回傳形狀也寫明是三元組,或是新增一個輔助函式(例如 `_pitfall_risk_paths`)讓 `_pitfall_tier` 維持二元組,物件由呼叫點另取一次。

## a3 「基準線檔在版控裡」放進 verify,另立了一個靠 git 的判法,而既有的同類檢查在推送前掛鉤
severity: minor
blocking: 否 設計寫了理由(掛鉤那條指令看不到新檔),但沒說為什麼不就近擴充掛鉤那一條
引句:「`lumos anchor verify` 在宣告檔存在時多查一件:基準線檔已經在版控裡」
- 既有做法:「簽名檔改過了但沒提交」這一道在 `scripts/hooks/pre-push` 438–451 行,用 `git diff --quiet -- $_BASELINE`,所以只看得到已追蹤的檔。`cmd_anchor_verify` 內有一段刻意的註解:「用檔案系統當真相來源,不是版控」。第一版寫成 `git ls-files`,混用兩個來源會互相打架(file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:48251`)。
- 設計的缺口(新建檔看不到)真實存在。但補洞最直接的位置是掛鉤那一段,例如加一個 `git ls-files --error-unmatch` 的判斷。掛鉤本來就因 S25 要改、也要重新核可。
- 放在 verify 裡,等於同一個問題有兩個守點,而且在 verify 裡引進它自己註解警告過的檔案系統加版控混用。CI 也會跑 verify。
- 建議:把這一查移到掛鉤現有那一段。若要留在 verify,就在做法 9 寫明為什麼不放掛鉤,以及這跟 verify 現有「不混用版控」的註解怎麼並存。
