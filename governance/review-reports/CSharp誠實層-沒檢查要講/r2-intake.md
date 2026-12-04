preflight-4: ran

# r2 收貨紀錄(2026-12-04)

r2 只看 r1 折入差異(`r2-delta.patch`)加全貌快照(`r2-snapshot.md`)。r1 第 1 輪前掃已做,本輪材料沿用,不重掃;上面那行是延續 r1 的前掃狀態(r1-intake.md 第一行)。

六席:正確性、邊界、整合、資源併發、回滾、架構對齊(皆 sonnet)。報告數(機器數 severity 行扣檔級行):正確性 11、邊界 8、整合 6、資源併發 3、回滾 6、架構對齊 7,共 41 條;blocking(各席總結句):3+3+1+1+2+1=11。

編號:正確性 c1–c11、邊界 b1–b8、整合 i1–i6、資源併發 r1–r3、回滾 rb1–rb6、架構對齊 a1–a7(照報告內出現順序)。

## 機械三道

- report-normalize:六份全過(正確性改 12 處、整合 7 處、邊界/資源/回滾各 1 處,架構已正規化)。
- quote-check:五份全錨;正確性 c3 的引句「整行不超過一百字」不到 10 字下限,判 MISS。機械重現:`grep -n "一百字" r2-snapshot.md` 命中第 53、64、81、109 行,原文存在;邊界 b2 用另一句長引句獨立報同一件事,錨定成功。c3 採信。
- refcheck:六份全部 ok,0 missing。
- seat-check:正確性未提 pre-push(它的鏡頭是函式語意,範圍 5 由回滾/架構/整合三席覆蓋);其餘五席未提 r2-delta.patch(都改讀全貌快照,差異內容含在快照內)。只觀測。

## 重現表

| id | 觀察 | 重現指令/讀法 | 結果 |
|---|---|---|---|
| c2 b1 i1 | `_codeloop_guard_verdict` 在 3.6 之前有多條放行早退,經單一出口 `_fin` | 讀 `scripts/lumos` 的 `_codeloop_guard_verdict`:`not marker_sha`、`mb == head_sha`、`not mb`、`_lens_push_base` 回 None、`pf_fail` 各自 `return _fin(...)` | HIT;另看到 1.5 安全證據一道明寫「排在所有放行早退之前」,單一出口是既有設計 |
| c1 i1 | 判定函式手上沒有遠端名,重現不了選擇點推送那道 `_push_range_start` 的範圍 | 讀 `_codeloop_guard_verdict` 簽名(沒有 remote 參數)與 `_choice_push_range` | HIT;既有 `_codeloop_disp_range` 給「本分支自己的改動」,表態與盲判共用 |
| c3 b2 | 「算不出來」原因帶兩個 40 碼 sha,`_cl_say_lint_ok` 的 `_bits` 無上限 | 讀 `_sc_changed_files` 原因字串 `範圍 {git_range} 算不出來`、`_cl_say_lint_ok` | HIT |
| b3 | S6 的 grep 改動前已命中 | `grep -c 沒看 skills/lumos-project-notes/commands/06-代碼審與推送.md` → 2(第 15 行「沒看過表態」) | HIT;改用 `unseen`、`沒看提醒`、`沒比過` 三個字樣,現況各 0 筆 |
| a4 | 副檔名是判斷式裡的字面值 | 讀 `_tg_kind`(`name.endswith((".kt", ".java"))`)、`_kt_sit_hunks`(`"*.kt"` 路徑篩選) | HIT |
| r1 | 範圍計算的 git 呼叫沒有整體截止時間 | 讀 `_tg_start`(呼叫 `_lens_fork_point`)、`_choice_range` | HIT;r2 改單一範圍後這些呼叫不再發生 |
| r2 | `_vendored_skip` 沒傳 `paths` 就走全部 | 讀 `_vendored_skip` 的 `paths` 提早回 | HIT |
| r3 rb4 | `_sc_changed_files` 只接 OSError | 讀該函式 `except OSError` | HIT |
| c4 | 空 `platforms` 加 `test_profile` 被工具當成 test_profile | `load_platforms(root, cfg={"platforms":{}, "test_profile":"kotlin-junit"})` → `{'kotlin-junit'}` | HIT |
| c9 b6 | `load_platforms` 自己印 ⚠ | 讀 `_apply_test_overrides`、root 不存在分支,都 `print(..., file=sys.stderr)` | HIT |
| i4 a6 c6 | `FooTest.cs`(單數)判成正式碼 | `_nodehome_is_test`/`_choice_is_test("Svc/FooTest.cs", layout)` → False/False;`Svc.Tests/Util.cs` → True/True | HIT |
| rb1 i3 | pre-push 是錨點檔 | 讀 `ANCHOR_FILES`(含 `scripts/hooks/pre-push`) | HIT |
| rb2 | 還原後計劃留 `[test:]` | 讀〈回退〉:沒寫計劃與功能同提交 | HIT(依提交規範,計劃、程式、卷證同一個功能提交,寫明後消失) |
| c5 b5 | 改名加改內容 la>0、`_sc_changed_files` 不帶 `-M` | 讀 `_sc_changed_files` 的 git 參數 | HIT |
| b4 | 二進位被刪看不出刪除 | 讀 `_sc_changed_files` 對 `-\t-` 的處理 | HIT |
| c7 | 列檔名沒跳脫 | 讀 S2 字面「照原樣列出」 | HIT |
| c8 | S1 第二列 `A.kt` 沒說改什麼 | 讀 `_choice_compute` 的 `if not changed: return res` | HIT |
| c10 b7 | 「自動放行」不是獨立狀態 | 讀 `_lint_new_autopass` 設 env-unavailable | HIT |
| c11 i2 | `_gate_failopen` 寫帳、`last_arch` 不寫 | 讀兩處 | HIT |
| a2 | 時限慣例是 `deadline` 加 `_..._BUDGET` | 讀 `_DISP_BUDGET`、`_tg_start(..., deadline=None)` | HIT |
| a3 | pre-push 另一處內嵌過濾 | 讀 `scripts/hooks/pre-push` 第 719 行 | HIT |
| a5 | profile 已是屬性字典 | 讀 `TEST_PROFILES` | HIT |
| a1 a7 i6 rb5 rb6 rb3 b8 i5 | 讀法/文件類 | 讀報告引的段落與檔 | HIT(各自處置見下) |

## 先查世界

- G1 計算位置與範圍:PRIOR-ART: 本檔 `_codeloop_guard_verdict` 自己的「單一出口 `_fin`」與 1.5 安全證據「排在所有放行早退之前」是既有做法;範圍沿用表態與盲判共用的 `_codeloop_disp_range`(本分支自己的改動),不新寫。外部沒有更合適的現成做法,屬本工具內部。
- G2 時間預算:PRIOR-ART: CPython subprocess 用絕對截止時間 `endtime`、每次算剩餘時間,剩餘 ≤0 視為逾時(https://chromium.googlesource.com/external/github.com/python/cpython/+/13ab4c2861442f3c558abdb5971716261bf15964/Lib/subprocess.py ;邊界 bug https://github.com/python/cpython/issues/142195 指出 `<0` 要寫成 `<=0`)。GitHub Enterprise 的 pre-receive 也是所有 hook 共享一個時間預算(https://docs.github.com/en/enterprise-server@3.21/admin/enforcing-policies/enforcing-policy-with-pre-receive-hooks/about-pre-receive-hooks)。採用:一個 `_UNSEEN_BUDGET` 截止時間,剩餘 ≤0 就不再呼叫 git。
- G3 副檔名單一來源:PRIOR-ART: 常數單一來源是一般做法;本檔已有 `_RG_SRC_EXTS` 這類具名常數先例。採用:各道的判斷改讀具名常數,誠實層讀同一個。
- G4 行長:不需外部依據;只對本計劃新加的兩種行設上限,原因字串由本計劃自己產生(不轉印 git 範圍)。
- G5–G9:讀程式即可裁,屬本工具內部行為,沒查外部。

## 新機制的最小解理由

- `_UNSEEN_BUDGET`(新常數):不加它的最小解是「每支 git 呼叫各自 20 秒」,r2 資源席已說明會疊加;改成單一範圍後只剩三支 git 呼叫(merge-base、numstat、ls-tree),共用一個截止時間是唯一不疊加的寫法。
- `_sc_changed_files(..., deadline=None)`(新參數,預設 None 不改既有呼叫端):最小解「不傳逾時」會讓 git 卡住時拖住整個推送。
- `_KT_SIT_EXTS`、`_TG_SRC_EXTS`(把現有字面值抽成常數,不新增行為):最小解「誠實層自抄一份」就是架構席 a4 指出的第二來源。
- profile 屬性 `test_tool`(取代 r1 的排除清單常數):不新增機制,只是把同一份資訊搬到 profile 字典裡。

## 處置

- 折入(G1 計算位置與範圍):c1 c2 c11 b1 i1 i2 r1
- 折入(G2 時間預算):r2 r3 rb4 a2 b8
- 折入(G3 副檔名單一來源):a4
- 折入(G4 行長與輸出字面):c3 c10 b2 b7 c7
- 折入(G5 宣告判定):c4 c9 b6 a5
- 折入(G6 口徑):c5 c6 b4 b5 i4 a6
- 折入(G7 文件與 S6):b3 i5
- 折入(G8 回退與錨點):rb1 rb2 rb3 i3
- 折入(G9 預期值表):c8
- 放行:a1(節點依賴方向反轉但函式層無循環,席位自判不構成 major)、a3(pre-push 第 719 行樣式含「沿用結果」,是 tag 路徑另一道,跟本計劃無關;寫進〈不做〉)、a7 i6(宣告讀工作目錄跟 `load_platforms` 與合約測試閘一致;選擇點讀 ref 版是防被推送的提交自己改 skip_dirs 繞過擋下,這裡只提醒不擋,沒有繞過動機)、rb5(新舊掛鉤混用轉印關鍵字不變,行為等價;`lumos update` 重裝掛鉤是既有流程)、rb6(席位自判無缺陷)
- refuted:none
