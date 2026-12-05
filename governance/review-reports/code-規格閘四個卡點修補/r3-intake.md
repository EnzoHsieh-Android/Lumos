# code-規格閘四個卡點修補 代碼審 r3 收貨紀錄

preflight-4: ran

## 派審前

- 審材:`r3-snapshot.patch`(merge-base 7e73b4fda → 9a1d01e6f,排除審查卷證與治理帳,1196 行);分包 `r3-pack-code.patch`(359)、`r3-pack-test.patch`(260)、`r3-pack-notes.patch`(577);修補差異 `r3-repair.patch`(完整)與 `r3-repair-review.patch`(118 行);來源 `r3-repair-binding.json`;案例 `r3-behavior-cases.md`。`--reviewed` 一律填 `r3-snapshot.patch` 的指紋。
- r2 fix-check 第一次因 G1 是上一輪同類(test-gap)又有 major,要補 prior 兩欄;補上後全過(`r2-fixcheck.txt`)。殺傷力配方 canary-audit 259cf76bb8ae 重跑仍 killed。
- 表態重跑(--carry)0 題;lint-new clean。固定席照手跑結果貼進派工詞。
- 本輪是上限輪(high 上限 3 輪),派七席:五鏡頭加架構對齊、資安。

## 收貨(2026-12-05)

七席全部交回後才存檔:正確性 2(minor),邊界、資源、測試合約、通才、架構對齊、資安 0。存檔取自逐字稿最後一則回覆;七份都不用正規化,有引句的全數錨定。收貨時 `git status` 只有我自己的檔、`reflog` 沒有席位的提交;席位臨時目錄確認沒有程序開著後用字面路徑刪除。

## 機械重現

| 條目 | 重現 | 結果 |
|---|---|---|
| C1 | 複本把重下指令的引號改成「有特殊字元就包雙引號」(雙引號內 `$` 與反引號照樣會被 shell 展開),`-k sgfix_new` 照綠 | HIT |
| C2 | 複本把前一句判法改成只看目錄(`k == "dir"`),`-k sgfix_new` 照綠 | HIT |

## 修補因果(regression)

C1、C2 都是 r2 新加測試的覆蓋面缺口,產品碼的行為正確(正確性席手跑混大小寫、絕對路徑、跑出 repo 三種都印「改好後再建」;重下指令用的是 `shlex.quote`,單引號包住,`$` 與反引號不展開)→ 原有漏查,不是 r2 修補造成的行為回歸。regression-set 填 none。

## 處置(2 條放行;本輪沒有 major)

| 條目 | 處置 | 理由 |
|---|---|---|
| C1 | 放行 | 產品碼正確:重下指令走既有 `_sh_quote`(`shlex.quote`,單引號包住,`$` 與反引號不展開);缺的是 ⑤f 用 `shlex.split` 驗看不出「改成雙引號」這種退化。這是上限輪,再改測試就沒有全新席能複審;回頭條件記在 Systems/lumos-cli-write 的 REVISIT |
| C2 | 放行 | 產品碼正確:判法是「理由不是 missing」,席位手跑混大小寫、絕對路徑、跑出 repo 都印「改好後再建」;缺的是 ⑤d2 只測目錄一種。同上,回頭條件記在 REVISIT |

## 先查世界

PRIOR-ART:shlex 官方文件寫 `quote` 用單引號包住、POSIX shell 裡單引號內不做任何展開,所以引號正確性要拿「真的交給 sh 執行」驗才看得出雙引號退化;只用 `shlex.split` 驗不出展開。這是 C1 的回頭條件要補的做法。來源 https://docs.python.org/3/library/shlex.html
方向:對 — 兩條都是測試輸入不夠廣,做法不用換;補法是測試改用 `sh -c` 執行重下指令、⑤d2 補大小寫與絕對路徑兩種理由。來源 https://docs.python.org/3/library/shlex.html 、 https://pubs.opengroup.org/onlinepubs/9699919799/utilities/V3_chap02.html(單引號內字元一律照字面)

## 結論

本輪沒有 major、沒有修補;C1、C2 附理由放行並在筆記立回頭條件。
