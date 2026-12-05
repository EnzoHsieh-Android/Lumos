severity: minor

審查範圍:範圍 1、4 的程式、測試、手冊與筆記寫回。我跑了 `-k sgfix_new_code`、`sgfix_append_code`、`sgfix_empty_node`、`sgfix_low_not_red`、`sgfix_impl_template`、`lint_about_code_must_exist`,全過(12、5、4、8、5、5 項,0 失敗)。逐字句子與位置我對照計劃原文看過。沒有改 repo 的檔,也沒做改壞實驗。

## X1 實作者自報的偏差只有一部分寫進筆記,〈落點〉也沒照計劃走
severity: minor
blocking: 否
file: `scripts/lumos:34740`(`_about_code_path` 的 docstring 與 `_about_code_path_kind`)

偏差逐條判定如下,行為都沒變,缺的是筆記記錄:

1. 偏差②(理由代碼多了 empty、unreadable):行為沒變。這兩個代碼都不等於 `missing`,所以不會接那句。這個偏差只寫在程式 docstring。`Systems/lumos-cli-write` 的 WHY 只列了 missing 等五種,沒提這兩個,計劃〈做法〉也還是寫六種。
2. 偏差③(本體抽成 `_about_code_path_kind`):行為沒變。`_about_code_path(..., with_kind=False)` 仍回兩元組,lint 呼叫端 `scripts/lumos:13069` 沒動。筆記只記了 `_append_about_code_value` 的抽出,沒記這支。
3. 偏差①(說明落點改到 `Systems/design-loop`):`design-loop` 的 WHY 有寫 templates.md 的家是 `每輪修補差異派工`,但 `Systems/每輪修補差異派工` 這篇沒被改,計劃〈落點〉要求寫在那裡。`templates.md` 同時列在兩篇的 about_code,所以「每支檔有家」成立。偏差本身可接受,但沒有寫明為什麼沒寫進計劃指定的那篇。
4. 偏差④(`new` 多個 --code 找不到時一次講完):合乎計劃「只拿掉找不到的那幾個 `--code`」的複數寫法,行為在規格內。測試③b 守著。

具體失敗場景:⚠ 下一個 session 只讀 `lumos-cli-write` 的 WHY,不知道還有 empty、unreadable 兩個代碼。若有人把「不是 missing 就不接」改成白名單,筆記幫不上忙。

引句:「同一次把 templates.md(家是 [[Systems/每輪修補差異派工]])§5 實作派工範本第 1 點的 TDD 改成」

## X2 pitfalls 的 `lint:ruff` 那條(新增註解含 EN DASH)判誤報
severity: minor
blocking: 否
file: `scripts/test_lumos.py:162584`

1. 那行註解的 `S1–S3` 確實含 EN DASH,選 RUF003 跑會被點到。
2. 但同一支檔用 RUF003 掃有 122 筆既有命中,例如 `scripts/test_lumos.py:4556` 的 `S1–S9`。新增這行沒有多出新類型的隱患。
3. 它在註解裡,不影響執行。
4. 主題是 lint-new 已經 rc0 clean,所以這條按誤報放行。

引句:「# 判準來源:計劃〈做法〉範圍 1 寫死的整句(逐字抄在這裡,不從程式讀,免得程式改了字測試跟著改)與預期值表 S1–S3 列。」

## 逐條驗收判定

| 條款 | 判定 | 說明 |
|---|---|---|
| S1 | 做到 | 不存在的檔 rc 2、不建檔,整句與重下指令都有。兩個 --code(一存在一不存在)時保留存在的和 --responsibility。dir、abs、outside、vault、case 與 `new issue` 不印這句,測試①到⑨都守著。 |
| S2 | 做到 | append 系統節點找不到時印同一個常數,檔案位元組不變。`type` 不是 system 的節點與目錄不印。 |
| S3 | 做到 | 不帶 --code 建成時多一行,且排在 append 指令的下一行;帶存在的檔不印。字句含計劃那句,另外多了一個括號補充,測試用子字串比對,可接受。 |
| S4 | 做到 | lint 呼叫端沒動,`t_lint_about_code_must_exist` 通過。 |
| S16 | 做到 | 空殼那行在第 3 步與第 4 步之間,與計劃逐字相同。「先查是不是空殼值…」那句在第 4 步之後(排在 `git restore --source=HEAD` 那行後面,位置略繞,測試只要求在第 4 步之後)。事件 gate=spec-gate、kind=low-after-impl、hard 為真、nodes 是這份計劃,記在 `if greens:` 區塊內。弱證據擋下和已有相符留痕的 rc 0 都不記,記帳失敗不改判定。 |
| S17 | 做到 | `templates.md` §5 的「TDD:…」整句與計劃逐字相同,「測試品質先讀」那句保留。`SKILL.md` 先判門段補了「派實作代理時,範本 §5 已含這個停點」。 |
| S18、S19 | 沒被破壞 | `_spec_gate_low_not_red` 提早回 0 的路徑與紅燈版邏輯沒動。這兩條的綁定測試我沒另外跑,只看了 diff。 |

做法與〈不做〉的對照:

- 共用常數 `_ABOUT_CODE_SPEC_FIRST_HINT` 的全文與計劃逐字相同。
- 理由代碼靠 `with_kind` 分辨,沒有比對訊息字串。
- `_STUB_VALUE_HINT` 由本地補法與推送前補法共用。推送前那份有斷言守(`t_spec_gate_record_keeps_platform`)。
- 〈不做〉沒有被違反:沒放寬 about_code,沒碰門判定,沒做自動換空殼,也沒存紅燈版。
- 計劃要求 `SKILL.md` 補「同一句」,實作補的是簡縮版,少了「看預期值表」「布林換不出就改 plan_risk: high」那兩段。計劃寫的是「補同一句」,這算措辭精度,不當缺陷。

## 與範圍 2、3 的相容性

沒有衝突。`_STUB_VALUE_HINT` 與 `_ABOUT_CODE_SPEC_FIRST_HINT` 是獨立常數。事件走 `_gate_event_or_warn`,它包著計劃範圍 2 寫的 `_gate_event`。`low-after-impl` 這個 kind 與範圍 2 的 `dense-review-missing` 互不干涉。`templates.md` 預留給範圍 2 的〈規則密集指定的完整設計審〉段沒被佔用。

## 同步點

「空殼」在計劃列的各同步點檔案裡沒有其他需要同步的敘述,只有 `docs/methodology/圖譜即合約.md` 的無關用法。

## 固定席

這次沒附固定席節點(鏡頭計算超時),無節點可逐條判。我只能就這份 diff 本身判斷:沒有破壞已讀到的 `Systems/lumos-cli-write`、`Systems/規格閘`、`Systems/design-loop` 既有行為與合約的跡象。殘留段沒有附加,本分支沒改 `governance/residual-index.json`,殘留的編號與問答我看不到有變動。

最嚴重 severity:minor;blocking 共 0 條
