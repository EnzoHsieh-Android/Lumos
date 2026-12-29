severity: major

架構對齊審查,範圍 `b4a267210..68b066de1`。行號以目前工作樹的檔案為準。

## 三問

**1. 分層與依賴方向:對齊**
- `scripts/review_cover.py` 不匯入主程式,只用 `hashlib`、`itertools`、`re`、`time`。它跑 git、讀卷證都經由主程式交進來的 `host`,跟 `scripts/evidence_sparse.py` 的寫法一致(git 與開鎖檔由主程式傳入)。
- 用 `SimpleNamespace` 交工具箱,跟 `scripts/lumos:48439` 的 `_new_project_core` 相同。
- 載入走既有的 `_paired_module` 加內容指紋(`scripts/lumos:101975-101987`,對照 `:120606-120643`)。
- git 呼叫重用 `_note_reread_git`(`:81054`),只多 `pre` 參數。主線查詢重用 `_push_mainlines` 與 `_local_mainline_extras`。
- 凍結指令重用 `_spec_freeze_fail`、`_spec_freeze_check_out`、`_review_reports_write`。
- 沒有看到跨層直呼。

**2. 命名與錯誤處理:大致對齊,一處小不一致(F4)**
- 模組內的 `Stop`、`Refuse` 例外,跟 `cloud_run.py` 的 `Stop`、`evidence_sparse.py` 的 `Unavailable` 是同一種做法。
- 凍結指令成功回 0、擋下回 2,CLI 的 `dest` 前綴用 `cl_`,都跟鄰居一致。
- 函式前綴 `_review_cover_*` 命名一致。

**3. 第二種做法:不對齊**
- 席名比對多了一套規則(F1)。
- 擋下訊息與 git 版本判讀各有一份重複(F2、F3)。

**表態記錄 py-hotpath(tension):四欄查無不實**
- `existing`:`cloud_run.py:127` 確實是直接迭代(`enumerate`)。
- `chosen`:跟 diff 一致,`Judge.run` 與 `_chained` 用 `range` 索引往前找。
- `hazard`、`suggestion`:作者已說明輪次通常不到十個,不另開發現。

## F1
severity: major
blocking: 是
引句:「if any(n in name for n in aside if "-" in n) or any(seg.strip().startswith(n) for seg in name.split("-") for n in aside):」
依據:`scripts/lumos:49171-49179` 的 `_auditor_matches_slot` 是專案認席名的既有做法。它的說明寫明「整段相等,不是子字串」,並點名「資安審-sonnet」「非資安-sonnet」不算。計劃 `docs/lumos-toolchain-knowledge/Projects/記通過認看過的內容_計劃.md:42` 也寫「不算人數的席位用 `_auditor_matches_slot` 認出來」。新的 `_review_cover_seat`(`scripts/lumos:102178-102189`)只有資安走這支,其他不算人數的席改用自己的規則:每一段做前綴比對,帶連字號的名稱做子字串比對。

失敗情境:同一個席名,兩套規則給出不同答案。接手的人改席位命名或別名時,只改 `_auditor_matches_slot` 與 `_GATED_SEAT_ALIASES`,這裡不會跟著變。

重現(用 `python3.14 -I` 載入工作樹的 `scripts/lumos`,直接呼叫兩支函式):

| 席名 | `_review_cover_seat` | `_auditor_matches_slot` |
|---|---|---|
| `資安審-sonnet` | `None`(兩種人數都不算) | 不是資安 |
| `架構對齊席-sonnet` | `None` | 不是架構對齊 |
| `架構對齊-sonnet` | `None` | 是架構對齊 |

`spec-conformance` 本身帶連字號,既有函式切段後認不出來,所以需要補這個能力。建議補在 `_auditor_matches_slot` 那一支裡,讓兩邊共用一套規則。

## F2
severity: minor
blocking: 否
引句:「return code, [f"擋下:{why}", "  在意的原因:記通過時要知道審查員看的是哪一版,才看得出之後有沒有又改", "  接下來:", *("    " + x for x in steps)]」
依據:`_review_cover_no` 回的結構與排版,跟同檔既有的 `_codeloop_refusal(code, why, care, *steps)`(`scripts/lumos:102643` 附近)逐字相同,只差 `care` 是固定句。它可以寫成一行轉呼叫。

失敗情境:之後改擋下訊息的三段格式時,只改到一支,記帳擋下與記通過擋下的樣子就分岔。

⚠ 交編排者:派工詞把「自創鄰居已有的工具函式」列在第二種做法。但這裡兩支輸出完全一樣,接手的人不需要在兩種寫法之間猜,所以我判 minor。

## F3
severity: minor
blocking: 否
引句:「old = (int(m.group(1)), int(m.group(2))) < (2, 38)」
依據:同一份 diff 裡有兩份「跑 `git version`、用 `(\d+)\.(\d+)` 解析」:`_enforcement_git_line`(`scripts/lumos:51372-51379`)與 `_review_cover_host` 裡的 `git_version`。版本門檻 2.38 在前者寫死,`scripts/review_cover.py:24` 另有 `GIT_NEED = (2, 38)`。

失敗情境:門檻提高時只改 `GIT_NEED`,`lumos enforcement` 仍顯示版本沒問題,但記通過會擋下。建議抽一支解析函式,門檻留一個來源。

## F4
severity: minor
blocking: 否
引句:「"written_at": datetime.datetime.fromtimestamp(now, datetime.timezone(datetime.timedelta(hours=8))).isoformat(timespec="seconds")}」
依據:治理帳裡同名欄位 `written_at` 的既有寫法是 `datetime.now().astimezone().isoformat(timespec="microseconds")`(`scripts/lumos:105354`、`:119130`)。鑑別事件時用的就是它(`:24853` 附近的說明寫「事件時間,微秒」)。新的「審過的內容」那一格固定用 +08:00、只到秒。

失敗情境:讀帳的人會以為同名欄位格式相同。判生效日走 `_loop_ts_key`,不受時區影響,所以目前沒有功能問題。

不對齊共 4 條,其中 major 1 條。

本席沒有改任何檔案,沒有跑測試套件,也沒有建臨時目錄(`/tmp/lumos-seat-work/code-記通過認看過的內容/架構對齊-sonnet` 不存在),所以沒有東西要刪。
