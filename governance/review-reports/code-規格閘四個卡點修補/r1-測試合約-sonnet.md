severity: minor

我在臨時複本上跑了 `-k sgfix`(34 項全綠),也逐條做了改壞實驗。下面三條都是 minor,沒有 blocker 或 major。

## T1 提示句改印到 stdout,測試照綠
severity: minor
blocking: 否
file: `/Users/enzo/harness/lumos-specgate-fixes/scripts/test_lumos.py:127790`(新測試 `t_sgfix_new_code_missing_teaches_order` 與 `t_sgfix_append_code_missing_teaches_order`)

1. 計劃預期值表 S1 寫的是「stderr 含『先別登記這支檔』與 lumos new system X 重下指令」。
2. 我把 `_append_about_code_value` 與 `cmd_new` 裡三處印提示句和重下指令的 `file=sys.stderr` 拿掉,改成印到 stdout。
3. `-k t_sgfix_new_code` 是 12 項全過,`-k t_sgfix_append_code` 是 5 項全過。
4. 原因是兩支測試都用 `err = r.stdout + r.stderr` 把兩個串流合併再比對,串流不同也不會紅。
5. 擋下訊息本體走 stderr,提示句卻跑到 stdout,擋下理由和教學會被拆到兩條管線。
6. 受保護的是預期值表明寫的 stderr,不是修補要擋的錯,所以降為 minor。

引句:「err = r.stdout + r.stderr」

## T2 Issue「修法」段宣稱寫進每輪修補差異派工,實際沒改
severity: minor
blocking: 否
file: `/Users/enzo/harness/lumos-specgate-fixes/docs/lumos-toolchain-knowledge/Systems/每輪修補差異派工.md:9`(`about_code` 列了 `skills/lumos-design-loop/templates.md`)

1. Issue〈規格閘先紅證據的補跑說明太繞〉的「修法」段寫「說明寫在 [[Systems/規格閘]]、[[Systems/每輪修補差異派工]]、[[Systems/design-loop]]」。
2. 計劃〈落點〉也把 templates.md §5 派給每輪修補差異派工。
3. 但 notes patch 裡沒有任何針對 `Systems/每輪修補差異派工.md` 的 hunk。
4. templates.md 的家只有每輪修補差異派工。design-loop 的 `about_code` 只有 `scripts/lumos`。
5. 結果是:接手的人照 Issue 去每輪修補差異派工找 §5 停點,找不到。`lumos impact --file templates.md` 推出來的家也沒有這條 WHY。
6. 這個偏差在筆記裡沒有照實寫。design-loop 的 WHY 只用括號補了「家是 [[Systems/每輪修補差異派工]]」。Issue 裡那句仍是錯的。
7. 計劃本身這輪不能改,只能報;Issue 的那句要改成「design-loop」,或把 WHY 補到每輪修補差異派工。

引句:「說明寫在 [[Systems/規格閘]]、[[Systems/每輪修補差異派工]]、[[Systems/design-loop]]。」

## T3 實作偏差沒寫進筆記;「一次講完」只限全是「找不到」
severity: minor
blocking: 否
file: `/Users/enzo/harness/lumos-specgate-fixes/scripts/lumos:34755`(`_about_code_path_kind`)與 `/Users/enzo/harness/lumos-specgate-fixes/scripts/lumos:36400`(`cmd_new` 迴圈)

1. 計劃寫理由代碼是六個:`missing`、`dir`、`abs`、`outside`、`vault`、`case`,本體還在 `_about_code_path`。
2. 實作多了 `empty`、`unreadable`,本體抽成 `_about_code_path_kind`。這兩點只寫在程式 docstring。
3. lumos-cli-write 的新 WHY 只講「with_kind 回理由代碼 missing」,Issue「修法」段也沒提。三個月後照計劃的六個代碼去對程式,會對不上。
4. `new` 的「多個 --code 一次講完」只在全是 missing 時成立。
   - 輸入是 `new system X --code app/Fee.kt --code src`。
   - Fee.kt 先被收進 `missing`,接著 `src` 是 `dir`,在 `if err:` 那行直接 `return 2`。
   - 結果只印目錄的錯,沒有 Fee.kt 的理由,也沒有重下指令。
5. 這是可接受的行為,但 WHY 與測試 ③b 都只寫全是 missing 的情況,筆記沒講混合理由會分兩次報。

引句:「(append 那段擋下與提醒在 _append_about_code_value,append 主體不超過複雜度門檻)」

## 測試逐支判定
- **判準來源**:判準都逐字抄自計劃。`_SGFIX_SPEC_FIRST`、`_SGFIX_EMPTY_HINT`、`_SGFIX_STUB_VALUE`、`_SGFIX_STUB_CHECK` 與計劃〈做法〉和預期值表一致,不是從程式讀的。
- **前置斷言**:S3 ① 先確認「about_code 是空的」。S16 有 `★前置★` 先確認實作前跑是紅。S17 有 `★前置★` 確認找得到 §5 第 1 點。
- **改壞實驗**:
  - 把 `low-after-impl` 事件移到 `if greens:` 外面,t_sgfix_low_not_red 的 ⑥ 翻紅。
  - 推送前那句拿掉 `_STUB_VALUE_HINT`,t_spec_gate_record_keeps_platform 翻紅。
  - 其餘改壞(hint 對 dir 也印、issue 節點也印、重下指令漏 `--responsibility`)被 S1/S2 的對應斷言接住。
- **S4、S18、S19 的 keeps 測試**:這三支都存在。
  - `-k t_spec_gate_low` 14 項全過。
  - `t_spec_gate_redbase_skips_after_green` 6 項全過。
  - `-k about_code` 有 2 項紅(`t_about_code_to_rater_format`、`refresh_labels`),原因是我的臨時複本缺 `governance/eval`,不是這份 diff 造成的。
- **S1–S4、S16–S19 與預期值表對應列**:都有測試守,判準一致。
- **散落同步點**:屬於範圍 1、4 的我沒找到漏改的。
  - 範本與 SKILL.md 兩處已改。
  - `commands/*.md` 與 docs 裡沒有講「new --code 找不到」或補法空殼的過期說法。
  - 「先寫測試跑紅 → 實作」整句在 repo 內已無殘留。

## 圖譜鏡頭(固定席沒附,不逐條答)
- **規格閘 WHY**:`[test:t_sgfix_low_not_red_stub_value_hint]` 與 `[test:t_spec_gate_record_keeps_platform]` 真的守著它宣稱的行為,上面已用改壞實驗驗證。
- **design-loop WHY**:`[test:t_sgfix_impl_template_has_spec_gate_stop]` 守著 §5 停點排在「→ 實作」之前、SKILL.md 有「§5」與「停點」。舊版先判門段兩個詞都沒有,不會誤綠。
- **lumos-cli-write WHY**:三個 `[test:]` 守著訊息分支。
- **前綴與鍵**:三條 WHY 都帶 `[出處:]` 與 `[因:]`,反引號只寫自己家的檔。
- **範圍 2、3**:看不出範圍 1、4 的實作或筆記與計劃 2、3 的未來形狀衝突。Issue 兩篇只加了「進度」指標,沒有宣稱已修。

## pitfalls manifest(1 條,source "lint:ruff")
- **判定:誤報**。
- **範圍**:新增的註解 `# 判準來源:計劃〈做法〉範圍 1 …與預期值表 S1–S3 列` 含 EN DASH(RUF003 類的樣式提示)。
- **理由**:
  1. 只是樣式提示,沒有行為影響。
  2. 同檔已有 94 處 EN DASH(例如 `scripts/test_lumos.py:128727` 的「S1–S3」),RUF003 整檔 122 筆都是同一類。
  3. 機械檢查 `lintnew` 已跑、rc0、clean。

我已用字面路徑刪掉自己的臨時目錄 `/tmp/lumos-seat-work/code-規格閘四個卡點修補/測試合約-sonnet`。

最嚴重 severity:minor;blocking 共 0 條
