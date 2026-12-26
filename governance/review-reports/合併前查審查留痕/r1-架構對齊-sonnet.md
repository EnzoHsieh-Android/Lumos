severity: major

### F1 合併提交的核對與起點計算寫在流程檔殼層,還要在健檢範本再抄一份
severity: major
blocking: 是 — 起點與版本的判斷多出第二種實作位置,而專案已經把這類判斷從殼層收進 lumos。
引句:「專案的流程檔沒有任何一步呼叫 `code-loop check --diff` 時,印出一個可以直接貼的步驟:裡面照上面核對與算範圍,兩種事件都能用」
敘述與佐證:

規格的 `range` 步驟在 bash 裡做淺層複本、母的數目、第二個母等於分支頂端、第一個母是主線祖先等核對,健檢範本再帶一份。

- **lumos 已有同類判斷**:
  - file: `scripts/lumos:14596`(`_git_is_shallow`)
  - file: `scripts/lumos:103849`(`_merge_side_parents`)
  - file: `scripts/lumos:103869`(`_codeloop_merge_side`,含第一個母比對、淺層、祖先三項核對)
- **鄰居的做法是起點交給 lumos 算**:
  - file: `.github/workflows/ci.yml:285` 那一步的註解寫明,原本用 shell 補起點會算錯,改由 lumos 算。
  - file: `scripts/lumos:87711`(`_DRIFT_CI_STEP`)的註解同樣寫原本的 shell 補法算錯。範本只留呼叫指令,並由 `scripts/lumos_tests/test_055_prepush_summary.py:1152` 比對範本與 ci.yml 逐字相同。
- **規格沒沿用這兩點**:兩份殼層核對沒有要求逐字相同,S7 只要求「跑得動」。

對齊的寫法是把核對與起點做成 lumos 的子指令或旗標,流程檔與範本各呼叫一次。

⚠ 反面對照:`prep` 的 `suite` 步驟(`.github/workflows/ci.yml:87`)也在 bash 裡判起點,但只做零值與提交存在兩項,沒有身分核對。

### F2 嚴格旗標擋下時,治理帳仍記成「放行」,判不出另起一套收集
severity: minor
blocking: 否 — 結構仍在同一支判定式內,問題是記帳語意與鄰居不一致。
引句:「判定式每一個「判不出就放行」的出口,在回傳裡多記一筆判不出的原因;帶旗標時有這種紀錄就擋下」
敘述與佐證:

- **記帳語意衝突**:這些出口現在都呼叫 `_gate_failopen`(file: `scripts/lumos:103269`),它寫一筆 `fail-open`,定義是「放行了」。帶 `--strict` 時同一次判定會先記 fail-open,再記 code-loop blocked。規格沒講帳要怎麼記。
- **已有同義欄位**:「沒判」已經有 `not_judged`(file: `scripts/lumos:116631`,讀取端 `:101435`)。
- **已有收集器**:多道擋下的收集走 `_CodeloopKg`(file: `scripts/lumos:116441`)。規格沒講新紀錄是走它、走 `not_judged`,還是另一個清單。

### F3 擋下種類與用詞跟「判不清就擋」的鄰居不一致
severity: minor
blocking: 否 — 只是命名。
引句:「帶旗標時有這種紀錄就擋下,種類寫 `undecided`,印是哪一樣、原因是什麼」
敘述與佐證:

- **用詞**:同一支指令裡「判不清就擋」的既有兩道用的詞是「判不清」,代碼欄位是 `gate_code`(file: `scripts/lumos:13380`–`13389`、`:65352`)。規格用「判不出」與 `undecided`。
- **撞名**:`undecided` 在本檔已指改動選擇點的「未裁」(file: `scripts/lumos:114671`、`:114834`)。
- **種類命名**:既有 `reason_kind` 按哪一道命名(`bound_tests`、`dispositions`、`lint_new`、`security_evidence`、`review`、`ledger`),`undecided` 按狀態命名。
- **旗標名**:`--strict` 在 `doctor` 已指「有 finding 即 exit 1」(file: `scripts/lumos:119074`),語意方向一致,這一項對齊。

### F4 紅燈分類在判定函式之外再判一次原因
severity: minor
blocking: 否 — 只影響訊息,判定不變,底層查找有沿用。
引句:「照這個順序判,印第一個成立的,各講下一步」
敘述與佐證:

- **鄰居做法**:原因句由判定的那一支交出來,印的一方接過來用。`_codeloop_review_block`(file: `scripts/lumos:116987`)把 `_codeloop_merge_side` 的 `why` 直接接在後面。`:116900` 一帶的註解也寫「把判有效性那支講的原因接過來」。
- **規格做法**:另立一張六類的判別表。其中「沒跟上主線」「審過後程式又改」「記完後只接了主線」,跟 `_codeloop_merge_side` 與 `_codeloop_merge_side_cand_valid` 已在判的條件重疊。
- **三態要分清**:`_merge_side_caught_up`(file: `scripts/lumos:103858`)的「不是祖先」與「git 出錯」都只回字串。表裡要分開這兩類,應讓該函式回三態,像 `_codeloop_record_valid_ex`(`:104050`)的 `(ok, why, unsure)`,不要靠比字串。

### F5 健檢三份線上步驟範本的事件範圍變得不一致,漂移那篇筆記沒列進落點
severity: minor
blocking: 否 — 範本與說明的一致性問題,不改結構。
引句:「四步的 `if` 拿掉,`BEFORE`、`SHA`、`BRANCH` 改從 `range` 拿,指令其他部分不動。」
敘述與佐證:

- **範本**:本 repo 的筆記形狀與漂移兩步改成合併請求也跑。給消費專案的範本仍是只在推送跑,分別在 file: `scripts/lumos:87711` 與 `:70011`(後者還寫「pull_request 沒有前一版」)。規格第 5 項只補審查留痕。
- **筆記**:`Systems/存量漂移守衛.md:134` 寫明 ci.yml「在 push 事件」跑漂移,改完就過期。那篇的 `about_code` 有 ci.yml,但不在 `lands_in`。

## 四問

**1. 分層與依賴方向:部分不對齊。**
- 對齊:嚴格判定與紅燈訊息放在 `scripts/lumos` 的 code-loop check 內;流程檔只呼叫指令;找紀錄沿用合併側候選;`all-green` 接線不動(`scripts/ci_all_green.py`)。
- 不對齊:起點與身分核對放在流程檔殼層(F1)。

**2. 命名與錯誤處理:部分不對齊。**
- 對齊:步驟 id `range` 加 `$GITHUB_OUTPUT`,跟 `suite` 步驟(`ci.yml:87`–`101`)同型;離開碼 1 配 `::error::`、其他照原碼的接法不動;`--strict` 的名字不撞意思。
- 不對齊:記帳(F2)、種類與用詞(F3)。

**3. 第二種做法:有。**
- F1 是主要的一條。F2、F4 是同一判斷多一條路。
- 「不用 GitHub 核可、沿用自家指令」與健檢只提醒,跟 `_secev_doctor_lines`(`scripts/lumos:87757`)、`_drift_doctor_lines`(`:87573`)一致。

**4. 落點:大致合理,不必另開新篇。**
- `Systems/bound-tests-gate` 的 `about_code` 有 ci.yml,負責範圍含 CI 的閘順序,接線寫這裡對齊。
- `Systems/pitfalls-code-loop` 管 code-loop check,嚴格旗標與紅燈訊息寫這裡對齊。前例 `Projects/合併進主線認合進來那側的留痕_計劃` 也落在這篇。
- 缺口是 `Systems/存量漂移守衛` 那句「push 事件」要一起改(F5)。

我沒有建任何臨時目錄或 repo,所以沒有可刪的東西。

不對齊共 5 條,其中 major 1 條
