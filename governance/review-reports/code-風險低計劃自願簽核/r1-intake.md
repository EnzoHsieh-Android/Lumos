# code-風險低計劃自願簽核 r1 收貨

- 範圍:67cf80d52b2152ac6685ac8f7c2ad029666bca52..81c83abc0f5db28d66d13221a8fbc669f52575a6(凍結 r1-snapshot.patch,976 行,sha256 f3ed44b6c754b1b4df5b82ce0860f996b6f238522d87a2b24126e0409fa0b0f8)
- 編制:high,同門 sonnet 7 席(正確性、邊界、整合、資源、通才、架構對齊、資安);外家未派(預設不派),收斂結論只代表單家族視角。
- 派審前:lint-new 原本點名 `_cmd_signoff_expected` 複雜度 11>10,抽出 `_expected_sign_table` 後 rc0 clean;表態 0 題(沒觸發任何棧別檢核題)。
- 收貨:七席全部交回後才一次存檔(從逐字稿取最後一則回答,未改字);`git reflog -5` 只有編排者自己的三次提交,席位沒動 git;席位工作目錄已刪。
- quote-check:整合席兩句引句不在凍結快照(引的是 diff 沒改到的行:高風險測試證據加嚴_計劃 第 187 行、`scripts/lumos` 的 `--expected` help),編排者用 grep 在 81c83abc 版機械重現兩句都在原檔(HIT),撈回採信;通才、資安兩席 clean 無引句。

## 首輪派審前自己變異(新寫的判斷函式)

在 git archive 出來的副本上逐條改壞一處,跑 `-k voluntary`、`-k low_no_table`、`-k signoff_expected_refuse`(M9 另跑 `-k push_check_expected`):

| 變異 | 結果 |
|---|---|
| M1 規格閘門判低改成非低才印 | 殺掉 |
| M3 沒簽也印 | 殺掉 |
| M4 計劃比對反過來 | 殺掉 |
| M5 表格式不過的判斷反過來 | 殺掉 |
| M6 簽核相符判斷反過來 | 殺掉 |
| M8 指紋比對反過來 | 殺掉 |
| M9 `_expected_sign_hits` 不比計劃 | 殺掉(push_check_expected 3 支紅) |
| M11 沒有新行為條款不擋 | 殺掉 |
| M12 沒有預期值表節不擋 | 殺掉 |
| M13 不附一般簽核提示 | 殺掉 |
| M14 自願旗標回 False | 殺掉 |
| M15 必簽/自願分流反過來 | 殺掉 |
| M16 事件不帶 voluntary | 殺掉 |
| M17 成功訊息對調 | 殺掉 |
| M18 必簽數含自願 | 殺掉 |
| M19 只有自願簽時整段不印 | 殺掉 |
| M20 自願那一行判斷反過來 | 殺掉 |
| M21 gov 統計列不帶 voluntary | 殺掉 |
| M22 欄位型別表拿掉 voluntary | 殺掉 |
| M23 自願數改認 truthy | 存活,等價:`_gov_row` 已把 voluntary 規整成 `is True` 的布林,統計讀到的只有 True/False |

殺掉 21、等價 1。席位另抓到兩處改壞照綠(c1 預篩拿掉計劃比對、b2/c2 拿掉 NFC),見下。

## 重現表(席位宣稱的問題,編排者機械重現)

| id | 席 | 原報 | 重現 | 去向 |
|---|---|---|---|---|
| c1 | 正確性-sonnet | minor | HIT:規格閘那一行 `mine` 拿掉計劃比對,帳裡只有別份計劃的簽也會印「表改過」,`-k voluntary` 照綠(編排者自己的 M4 是反向比對、會被殺,拿掉比對這一型沒涵蓋) | 放行 |
| c2 | 正確性-sonnet | minor | HIT:`_expected_sign_hits` 拿掉 nfc,`-k expected` 132 支照綠 | 放行 |
| c3 | 正確性-sonnet | minor | HIT:議題 `規格閘判不到演算法密集的計劃` 寫使用者裁不做,status 卻是 resolved;lumos 的議題狀態有 wontfix | 折入 |
| b1 | 邊界-sonnet | minor | HIT:成功訊息與 03-寫回圖譜、reference.md 說「之後規格閘印一行」,但規格閘只在門判低時印;生效日前或已人裁的門判高計劃也收自願簽,那一行不會出現 | 折入 |
| b2 | 邊界-sonnet | minor | HIT:同 c2(NFC 比對無測試守) | 放行 |
| b3 | 邊界-sonnet | minor | HIT:r1-repro.txt,只覆蓋 S1、缺 S3 的表,修前問題清單 3 條(2 條真問題+1 句提示),「N 處」多算一處 | 折入 |
| i1 | 整合-sonnet | minor | HIT:高風險測試證據加嚴_計劃 做法 4 的資格句還寫不合資格 rc2,跟同檔 S6 與 d14 打架 | 折入 |
| i2 | 整合-sonnet | minor | HIT:`--expected` 的 help、指令描述、指令參考與手冊的 spec-gate 那一行都沒提自願簽與規格閘多的一行 | 折入 |
| r1 | 資源-sonnet | minor | HIT:門判低的規格閘每次多讀一次整本治理帳;席位量 0.45 秒、尖峰 52MB(23MB 帳),其他三席量 0.04–0.18 秒 | 放行 |
| a1 | 架構對齊-sonnet | minor | HIT:預篩與 `_expected_sign_hits` 都比計劃 | 放行 |

這一輪沒有 major,也沒有 blocker;原報 minor 可以附理由放行。

## 放行理由

- c1、b2、c2:現在的行為是對的,缺的是測試案例。補案例要改 `scripts/test_lumos.py`,這次指示不准代簽測試檔,延後到 [[Issues/自願簽比對缺兩個測試案例]]。NFC 那一處在抽成共用函式前就沒有測試;簽核與規格閘的計劃路徑都出自同一個 `env.find`,這次走不出會不一致的輸入。
- r1:讀帳走同檔既有的 `_gov_vc_gate_events`(同一個規格閘的 `_spec_gate_ruled_ids` 也這樣讀),四席量到 0.04–0.45 秒,不會逾時也不會擋下;改成先判有沒有簽要多一份讀帳路徑,不划算。
- a1:兩者語意不同,不算重複。`mine` 答「這份計劃有沒有任何簽」(沒簽就不印那一行),`_expected_sign_hits` 答「哪一筆跟現在的表相符」;拿掉預篩會讓沒簽的計劃也印「表改過」(就是 c1 那一型)。

## 先查世界

- PRIOR-ART:(b3 問題數混進提示)GCC 把 error、warning、note 分成不同種類,note 是附在主診斷後面的補充說明;計數照種類分開算(2002 年改名 diagnostic_count_diagnostic),而且 2005 年 PR 24577 正是補充說明被標成 error、讓數錯誤的腳本數錯。採用:提示另印一行、不算進「N 處」。來源:https://gcc.gnu.org/onlinedocs/gccint/Guidelines-for-Diagnostics.html 、https://gcc.gnu.org/ml/gcc-bugs/2005-10/msg03714.html 、https://gcc.gnu.org/pipermail/gcc-patches/2002-June/079940.html
- PRIOR-ART:(i1、i2、b1、c3 說法不一致)Command Line Interface Guidelines 主張每個指令都有完整 help,並從 help 連到網頁文件,help 與文件寫的是同一件事。採用:help、指令描述、兩份指令參考、兩份手冊、計劃與 Systems 筆記一次改成同一句;沒有查到現成工具能機械比對中文說法,所以靠下面這份出處清單。來源:https://clig.dev/ 、https://github.com/cli-guidelines/cli-guidelines

## 出處清單(修前先列,這一輪一次修完)

- 「規格閘印一行」只限門判低(b1):`scripts/lumos` 成功訊息、`docs/指令參考.md` signoff 列、`docs/command-reference.md` signoff 列、`skills/lumos-project-notes/commands/03-寫回圖譜.md`、`skills/lumos-project-notes/reference.md`。`Systems/規格閘.md` 與計劃範圍 3 本來就寫門判低,不用改。
- 自願簽與規格閘那一行沒寫進 help 與 spec-gate 說明(i2):`--expected` 的 argparse help、指令描述表的 signoff 那一格、兩份指令參考的 spec-gate 列、`commands/05-設計審查迴圈.md` 的 spec-gate 列。
- 資格句(i1):高風險測試證據加嚴_計劃 做法 4。全 repo `git grep` 找「不需要預期值表簽核」:程式碼與使用者文件已沒有,只剩計劃與議題的歷史描述。
- 議題狀態(c3):只有這一篇,用 `lumos set` 改成 wontfix。
- 問題數(b3):只有 `_cmd_signoff_expected` 這一個印「N 處」的地方;必簽路徑沒有附註,不受影響。
- 附帶(整合席回答裡提到、沒有列成發現):`Systems/規格閘.md` 的 WHY 補上分流在 `_expected_sign_table`。

## 修補驗證(修前紅、修後綠)

- b3:r1-repro.txt。修前 `_expected_voluntary_table` 回 3 條問題,修後回 2 條問題,提示另回;簽核指令先印「2 處」與兩條問題,再另印提示。
- 其他:`-k expected` 132、`-k voluntary` 25、`-k signoff` 56、`-k spec_gate_help` 3 全綠;讀手冊原文的 15 組測試(t_manuals_world_direction_sync、t_reference_audit_q3_rules、t_slim_gen、t_test_quality_standard 等)全綠;C901 複雜度門檻沒有新違規。
- 沒有補新測試:b3 的行為改動要補測試就得改 `scripts/test_lumos.py`,這次不准代簽;b3 的提示文字照舊由 `t_sgfix_signoff_expected_low_no_table` 守(M13 被它殺掉)。這一點交給使用者決定要不要簽一筆。

## 修補因果

r1 是首輪,沒有上一輪修補,不填 regression_set。
