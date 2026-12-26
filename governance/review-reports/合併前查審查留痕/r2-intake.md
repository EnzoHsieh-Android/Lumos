# 第二輪收貨

四席同輪交回才存檔。引句全部錨定,引用位置全部對得上。

## 去重與重現

| id | 來源 | 等級 | 重現 | 處置 |
|---|---|---|---|---|
| b1 | 正確性-sonnet F1、邊界-sonnet F2 | major | HIT:讀 `_codeloop_merge_side` 與 `_merge_side_caught_up`,只比第一個母等於起點,沒看它是不是主線;正確性席用臨時專案跑過同一形狀 | 折 |
| b2 | 邊界-sonnet F1、整合-sonnet F1 | major | HIT:兩席各自實跑離開碼 1、範圍從空樹算;`_mainline_ref` 只認 main、master | 折 |
| b3 | 正確性-sonnet F2 | major | HIT:臨時專案實跑,宣告正常時擋下(離開碼 1),宣告檔多一個逗號後 `lint-new` 與 `code-loop check` 都是離開碼 0、說「沒有宣告任何檢查工具」 | 折 |
| b4 | 整合-sonnet F2 | major | HIT:`shutil.which("{LUMOS}")` 回 None;`(npx` 也回 None。本機 `cd` 找得到,沒在 Linux 上試 | 折 |
| b5 | 邊界-sonnet F3 | major | HIT:`_merge_side_ledger` 只讀第二個母那棵樹的帳 | 折 |
| m1 | 正確性-sonnet F3 | minor | HIT:分類表沒分級 | 折 |
| m2 | 正確性-sonnet F4 | minor | HIT:計劃沒寫主線名從哪來 | 折 |
| m3 | 正確性-sonnet F5、邊界-sonnet F5、整合-sonnet F6 | minor | HIT:讀〈回退〉 | 折 |
| m4 | 邊界-sonnet F4 | minor | HIT:`rev-list -n 20` 含頂端自己 | 折 |
| m5 | 架構對齊-sonnet F1、整合-sonnet F3 | minor | HIT:`_CL_KIND_SAY` 與指令總數都有測試核對 | 折 |
| m6 | 架構對齊-sonnet F2 | minor | HIT:既有做法是判定層算好、印的那層只排版 | 折 |
| m7 | 整合-sonnet F4、F5 | minor | HIT:認合併側要剛好兩個母;漂移範本有寫 Python 3.14 | 折 |

重現不到的:0 條。

## 依根因分組

- 範本跑在本專案沒有的形狀上(b1、b2、m2):不逐點補,範本縮成跟本專案同一種形狀,`ci-range` 不收別的分支。
- 沒能檢查卻放行(b3、b4):三支宣告檔一起看;沒裝改成一條規則,只有確定沒裝才算。
- 訊息漏講或多講(b5、m1、m4):所有種類統一收尾「提交帳本再推」,步驟照分級印。
- 說明漏列(m3、m5、m6、m7)。

## 先查世界

- PRIOR-ART: 範本什麼時候跑 → 常見做法是推送只限主線、其他交給合併請求那趟 https://adamj.eu/tech/2025/05/14/github-actions-avoid-simple-on/ 、https://github.com/orgs/community/discussions/26276 。採用。排除:在推功能分支時另算起點與主線名(多一套判法)。
- PRIOR-ART: 工具有沒有裝 → 標準的 `command -v` 有定義離開碼、認得殼層內建 https://man7.org/linux/man-pages/man1/command.1p.html 、https://mywiki.wooledge.org/BashFAQ/081 。採用。排除:看離開碼 127,自己實跑接管線後變 0,本專案的宣告結尾又是 `|| true`。
- PRIOR-ART: 設定檔壞掉 → ESLint 的離開碼 2 專指設定有問題或內部錯誤 https://eslint.org/docs/latest/use/command-line-interface ,Bun 的檢查指令也是 2 https://bun.com/docs/runtime/lint (都只讀到搜尋摘要)。採用:不當成過。
  方向:對 — 沒能檢查跟查出問題分開講、兩種都不算過,是同類工具的共同做法;變的是判法收成一條,來源同上兩個網址。
- PRIOR-ART: 紅燈講原因與下一步 → Gerrit 的設計文件把「講清楚為什麼不能合、要怎麼辦」列為目標 https://gerrit.googlesource.com/homepage/+/master/pages/design-docs/ci-reboot/solution-composable-submit-requirements.md ,條件一條一條列狀態 https://gerrit-review.googlesource.com/Documentation/config-submit-requirements.html (只讀到搜尋摘要)。採用。
  方向:對 — 分類講原因是既有平台的做法;判定不靠分類,講錯也不會放行。

## 新增機制的最小解

這輪沒有新增指令或旗標。新增一個紀錄欄位「缺哪支程式」:不加的話,判的地方只剩截斷過的命令可看,會判錯。

機檢:exit-code 正確性-sonnet#F2,整合-sonnet#F2

## 折入後核對

乾淨代理只看折入差異與四席報告,回 7 條(重大 2、次要 5),全部折入:

- 重大:`unchecked_kind` 在有命令沒跑完時不會寫,建置失敗會被「沒裝」蓋掉。讀 `_lint_new_classify` 屬實。改成直接看原始紀錄。
- 重大:`lint.json` 命令忘了中括號一樣會放行。讀 `_lintcheck_validate` 屬實。改成既有驗證有任何問題就算讀不懂。
- 次要:`config.json` 壞掉時有兩個鍵會退回較鬆的預設;帶路徑的命令;包裝寫法;只改文件也紅的例外;develop 首推與強制推送。
