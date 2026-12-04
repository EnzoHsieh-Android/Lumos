severity: minor

我只用唯讀方式讀了 `r2-pack-code.patch`(scripts/lumos 與 scripts/hooks/pre-push)和修補差異,再對照 scripts/lumos 與掛鉤的鄰居函式。結構上沒有第二種做法,也沒有跨層直呼;只有一條 minor。

## 三問

**1. 分層與依賴方向:對齊。**
- `pp_block_range_for` 在 `scripts/hooks/pre-push:68-80` 仍只問 lumos 的 `push-range`,沒有在掛鉤裡自己算範圍。這對齊既有的「起點只在 `_push_range_start` 算一處」規則(`scripts/lumos:73178`)。
- 本機的 code-loop check、pass、盲判樣板走新的 `_codeloop_default_range`(`scripts/lumos:86693`),也呼叫同一支 `_push_range_start`。它只多傳 `extra_mainlines`,並把本機遠端舊值包成 `_codeloop_local_push_old`。我沒有找到另一套 `@{push}` 或 `refs/remotes` 的推導,所以本機與推送閘是同源。
- 本機 main/master 的收集抽成 `_local_mainline_extras`(`scripts/lumos:73532`),原本 `_lens_default_base` 裡的內嵌迴圈改呼叫它,沒有出現兩份。
- `_codeloop_default_range` 改回三元組,三個呼叫端(`scripts/lumos:79828`、`:86877`,以及它自身)都同步改了。
- `_codeloop_bookkeeping_code` 變成薄包裝,轉呼叫 `_codeloop_bookkeeping_code_files`。布林版沒有被複製成第二套。
- 掛鉤的 `_PP_HEAD` 與被推版本不同的提醒,是只提醒不擋,沒有碰 `pp_record_block`,也沒有另開閘。
- 掛鉤裡 `_range`、`_brange` 與每支檔有家那道的範圍是三套,已有註解與 Issues 登記。這份 diff 是把 `_brange` 往推送閘的起點收斂,不是新增一套。

**2. 命名與錯誤處理:對齊。**
- 私有函式加 `_` 前綴,常數全大寫(`_FINISH_ORDER`、`_RECORD_BLAME_MAX`、`_FIX_TEST_ONLY_HINT`、`_KT_SIT_SHIFT_NOTE`),都跟鄰居一致。
- 擋下訊息一律走 `print(..., file=sys.stderr)` 加 `return 2`(`_disp_carried_from_apply`、`cmd_note_audit_reread_record`)。
- 檔名進訊息用 `_kill_esc`(`scripts/lumos:78687` 一帶、`_dispositions_template` 的 `where`),跟鄰居一致。分支名用 `_esc_clean(x, 80)`,與既有的 `_esc_clean` 用法一致。
- `_fix_changed_tests` 的 `except Exception` 把失敗當成「沒有」,並在 docstring 寫明保守語意。這檔裡同類寫法有 293 處,不算偏離。
- 掛鉤用 `echo ... >&2`、`read -r`、`${_PP_LINES+"${_PP_LINES[@]}"}`,都是 bash 3.2 相容寫法,跟既有迴圈一樣。
- 掛鉤的閘名全部從「新分支首推起點」改成「推送範圍起點」,列舉註解與 `pp_stop_if_signaled` 的字串一起改了,沒有漏改。

**3. 第二種做法:只有一處接近,見 F1。**
- `_finish_order_hint` 已經是單一來源,五處呼叫共用它。
- 預設報告路徑集中在 `_note_reread_default_report`,reread-prepare 與 reread-record 都呼叫它。
- `_kt_sit_shift_evidence` 是新功能,鄰居沒有同功能的函式。
- `_kt_bj_read` 的 `fallback` 參數是在既有函式上加參數,沒有另寫一支。

### F1 carried_from 的讀取在三處各自內嵌
severity: minor
blocking: 否
引句:「_cf = (((_rec or {}).get("dispositions") or {}).get(_KT_SIT_QID) or {}).get("carried_from")」
佐證 file: `scripts/lumos:79868`
- 情境題的 `carried_from` 有三處各自取值:
  - `_kt_sit_verdict_one` 直接用 `ent.get("carried_from")`(`scripts/lumos:79166`)。
  - 盲判樣板自己讀 `_codeloop_read_dispositions` 再層層取(`scripts/lumos:79868`)。
  - `_dispositions_template` 與 `_disp_carried_from_apply` 又各取一次(`scripts/lumos:86664`、`:87450`)。
- 驗證條件「必須是非空字串」也寫成三種形式(`isinstance(_cf, str) and _cf`、`isinstance(_cf, str)`、`not isinstance(cf, str) or not cf.strip()`)。
- 目前結構上只有一個讀法,但將來要改這欄的語意要改三處。可以抽一支 `_kt_sit_carried_from(rec_or_ent)`。這是 minor,不擋推送。
- 歸因:有證據的原有漏查。`carried_from` 是這個計劃範圍 4 新加的欄位,不在修補差異的修復點。修前版本還沒有這欄,所以沒有「修前」的對照結果。

## 修補鏡頭(只回答架構對齊的部分)
- 修補差異裡的程式部分有兩處:`_codeloop_default_range` 拿掉恆假子句、盲判樣板補讀 `carried_from`。兩處都走既有的 `_kt_bj_read`(加參數)與 `_codeloop_read_dispositions`,沒有新增第二種做法。
- 我沒有跑任何測試或兩版比對。這份審查只看一致性,所以不判斷行為是否真的修好,那部分未判定,也不構成「無回歸保證」。
- 圖譜鏡頭補充:我沒有讀 `r2-impact.txt` 的八篇固定席合約行,所以「這份 diff 會不會破壞它們」的逐條回答沒有做,這是未驗範圍,需要編排者另派或補做。

不對齊共 1 條,其中 major 0 條
