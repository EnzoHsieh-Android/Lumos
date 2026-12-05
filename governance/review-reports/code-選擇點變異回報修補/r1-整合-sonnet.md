severity: major

審的是文件包(Issue、計劃、Systems 筆記、型錄)。筆記講的函式名、常數、字樣和測試名,我都到 repo 程式裡對過。主要問題是預期值表簽核失效,推送會被擋下。這次只改了第 2、3 條的引句格式,其餘內容、等級、條數沒動。

另外,九篇有動的筆記我都跑過 `lumos lint`,全部 0 問題。

**1. S9 預期值表改過但沒重簽,推送閘會擋(major,blocking 是)**

severity: major
blocking: 是

- 位置:`docs/lumos-toolchain-knowledge/Projects/改動選擇點都要有需求守住_計劃.md:273`(S9 那列)。
- 那份計劃 status 是 doing、風險高,治理帳在 2026-11-14 有一筆 expected-signed,表指紋是 `f6d27112d344e4f2`。
- 這次 S9 預期欄與來源欄的字樣改了,指紋變成 `e819624831a4e4dd`。
- 重現:我用 `_expected_table_sha` 對三個版本的表各算一次。`7e73b4fda` 與 `e03edb587~1` 都是 `f6d27112…`,`0596675213` 是 `e8196248…`。再 `git show 0596675213:docs/.governance-log.jsonl | grep -c e819624831a4` 得 0,也就是沒有對新指紋的簽核。
- 後果:推送閘 `_expected_push_one` 對「這次改到的 doing 計劃」查簽核,指紋對不上就寫 `expected-unsigned`(hard=True)擋下。
- 這個閘我是讀程式推的,沒有真跑推送。程式裡 `_spec_gate_push_scan` 的候選就是挑到的 doing 計劃,所以會走到這一步。
- 這次 diff 的治理帳新增行裡沒有任何 expected-signed。選擇點變異回報修補計劃第 88 行寫了「實作時照擋下訊息重簽」,但目前沒有簽。
- 處置:`lumos signoff 改動選擇點都要有需求守住_計劃 --expected --note …`,簽核事件跟功能一起提交。要先有使用者核可或代簽授權,席位不替它簽。
- 引句:「| S9 | 假平台:壞法逾時 | no_result、reason 壞版測試跑超過時限 | 〈用詞〉殺掉判定;字樣 2026-12-05 由 [[Projects/選擇點變異回報修補_計劃]] 改(原「測試掛住」) |」

**2. 同一份計劃還有兩處舊字樣,建議跟重簽同一個提交一起改(minor,blocking 否)**

severity: minor
blocking: 否

- 位置:同一份計劃的第 103 行(〈用詞〉殺掉判定,「逾時記「測試掛住」」)與第 210 行(S9 條款句,「…壞法編不過、測試掛住或缺結果…」)。
- 這兩處不會讓簽核或閘擋下。指紋只算預期值表的資料列(`_expected_table_sha`)。條款句有改字也不影響:這份計劃沒有 spec-gate 留痕,`_clause_block_sha` 的過期檢查只對風險低的留痕做。S9 也不是人裁寫回的條款。
- 照做的人會被誤導:第 103 行說 reason 是「測試掛住」,但程式現在是 `_CHOICE_TIMEOUT_WHY` 開頭的「壞版測試跑超過時限:上限 N 秒:…」。
- 它跟同一份計劃自己的 S9 表格列矛盾,也跟已改過的測試 `t_choice_kill_no_result` 不一致。測試現在斷言 `startswith("壞版測試跑超過時限")`。
- 第 210 行的「測試掛住」比較像類別描述,不是字面 reason,誤導程度較輕。
- 處置:因為不管怎樣都要重簽,這兩處改字不增加任何成本。建議先改這兩處再簽,免得簽完又改一次。
- file: `docs/lumos-toolchain-knowledge/Projects/改動選擇點都要有需求守住_計劃.md:103`,殺掉判定段的 no_result 原因描述仍是舊字樣。
- file: `docs/lumos-toolchain-knowledge/Projects/改動選擇點都要有需求守住_計劃.md:210`,S9 條款句仍寫「測試掛住」。
- 引句:「| S9 | 假平台:壞法逾時 | no_result、reason 壞版測試跑超過時限 |」

**3. 其他計劃還留著「現在的 reason 是測試掛住」的說法(minor,blocking 否)**

severity: minor
blocking: 否

- file: `docs/lumos-toolchain-knowledge/Projects/選擇點變異加速第四段_計劃.md:43`
  - 這是一條 FACT(confirmed 2026-11-26),寫「逐支流程遇到單支逾時就判「跑不出結果:測試掛住」」,還引 `t_choice_kill_merge_failed_first` S1 案 5 當釘子。
  - 這支測試現在斷言的是 `startswith("壞版測試跑超過時限")`(`scripts/test_lumos.py:149863`),所以這句 FACT 講的現況已經對不上。
- file: `docs/lumos-toolchain-knowledge/Projects/選擇點變異加速_計劃.md:185`
  - S17 的人工驗收寫「治理帳那個壞法的判定不是「測試掛住」」。
  - 新帳的 reason 已不含這個字樣,所以這個驗收永遠通過,檢查不出東西。
  - 同一份計劃第 233 行(已知差異)也寫「逾時記「測試掛住」」。
- 這些是否該改,要看那幾份計劃有沒有綁帳、能不能動,我沒查,交編排者判。
- 引句:「同步改成新字樣(它綁的測試會一起改)」

**4. 其餘逐項查證,對得上**

- **四篇 Issue 的〈修法〉**
  - 提到的函式、常數都在程式裡:`_CHOICE_LAYER_READS`、`_choice_layer_mode_conflict`、`_kill_timeout_field`、`_CHOICE_TIMEOUT_WHY`、`_choice_kill_judge`、`_choice_kill_reason`、`_choice_timeout_gradle`、`CHOICE_FIRST_CAND`、`_choice_first_cand`。
  - 所有 `[test:]` 指的測試名都存在,共八支。
  - 「結果檔帶 `--redo`、`--template` 帶 `--reason` 都擋」跟 `_CHOICE_LAYER_READS` 一致。
  - 「取份另帶 `--diff`/`--branch`/`--redo` 時在標準錯誤明講」在 `cmd_choice_layer` 裡確實有 `print(..., file=sys.stderr)`。
- **逾時秒數**
  - 程式在 `scripts/lumos:29516` 用 `math.ceil` 進位,detail 以「逾時:壞版測試跑超過時限 N 秒」開頭。
  - `_kill_timeout_field` 有三個呼叫點(`:29560`、`:29633`、`:29671`),對應 on_row、result_out、殺傷力帳本。
  - verdict 仍是 `timed_out_weak`。
  - 所以 guard-kill 筆記「逾時仍是弱證據、訊息怎麼改都不動 verdict 與 rc」成立。
- **kotlin規則包 WHY**
  - 「自檢只對表裡有且類別是 ROR 的鍵驗值」跟 `_choice_first_cand` 一致。
  - 型錄 `skills/kotlin-idioms/checks-catalog.md:1679` 有指到常數。
- **Issue 4**
  - 〈根因〉段也包含 `ror.yml` 與計劃 WHY 的描述,內容對。
  - 計劃的 REVISIT 2027-02-28 存在,Issue 把殘留指給它。
- **Issue status 與連結**
  - 四篇 Issue 的 `status: done` 與 `updated: 2026-12-05` 一致,`status/done` 標籤也有跟著改。
  - 連結都指得到。
- **選擇點變異回報修補_計劃(已綁設計審帳,不建議改)**
  - 它的〈驗收條款〉S6 字樣與測試名跟程式對得上。
  - 「存活沒有測試守著」的舊句,現在只留在 Issue 的症狀描述與計劃的歷史描述裡,不是現行 reason。
- **圖譜鏡頭(IMPACT)**
  - hook 沒附固定席節點,所以我只答 diff 直接動到的節點。
  - guard-kill 節點的 KEY(逾時是弱證據、不算殺掉)不受影響:verdict 沒動,只多了 `timeout_s` 欄位與字樣。
  - 規格閘節點的新 WHY 四條,各自的函式與測試都存在。
  - 它們沒有破壞該節點既有的行為宣稱。
  - choice-layer 互斥是收緊,讓過去靜默忽略的組合改成 rc 2。
  - `--template` 的 `--diff`、`--branch`、`--redo`、取份帶出材料選項這些手冊文法仍然放行,跟選擇點存活回指條款計劃的文法一致。

整份最高 severity 是 major;blocking 共 1 條(第 1 條)。
