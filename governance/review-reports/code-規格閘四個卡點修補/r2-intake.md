# code-規格閘四個卡點修補 代碼審 r2 收貨紀錄

preflight-4: ran

## 派審前

- 審材:`r2-snapshot.patch`(merge-base 7e73b4fda → e7db3e69c,排除審查卷證與治理帳,1178 行);分包 `r2-pack-code.patch`(357)、`r2-pack-test.patch`(244)、`r2-pack-notes.patch`(577);修補差異 `r2-repair.patch`(完整,2431062dd → e7db3e69c)與 `r2-repair-review.patch`(去掉卷證與帳本,280 行);來源 `r2-repair-binding.json`;待驗案例 `r2-behavior-cases.md`。`--reviewed` 一律填 `r2-snapshot.patch` 的指紋。
- r1 的 fix-check 全過(`r1-fixcheck.txt`,修正前 2431062d → 修正後 383b5ec8,後一個提交 e7db3e69c 只加帳本)。它提醒的殺傷力配方 `lumos guard kill Systems/canary-audit --id 259cf76bb8ae` 重跑,killed(綁定測試咬得住)。
- 表態重跑(--carry),仍是 0 題;lint-new rc0 clean。
- 圖譜鏡頭:上輪掛鉤超時,這輪派工詞直接貼手跑的固定席(八篇,與 r1 相同),各席都逐篇答了不影響。
- 本輪派七席:五鏡頭(正確性、邊界、資源、測試合約、通才)加架構對齊、資安;規格符合是條件席,r1 已逐條對過驗收條款,這輪只審修補差異,不派。

## 收貨(2026-12-05)

七席全部交回後才存檔:正確性 1(major)、邊界 1、測試合約 2(其中 1 major、blocking)、通才 1,架構對齊、資源、資安 0。存檔取自逐字稿最後一則回覆;七份都不用正規化、引句全數錨定(資源、架構對齊零發現沒有引句)。收貨時 `git status` 只有我自己的檔、`reflog -3` 沒有席位的提交;席位臨時目錄確認沒有程序開著後用字面路徑刪除。

## 機械重現

| 條目 | 重現 | 結果 |
|---|---|---|
| C1、G1、T1 | 三席各自在複本把 `_sh_quote(str(x))` 改成 `str(x)`,`-k sgfix_new_code` 照綠;測試的節點名、路徑、responsibility 都沒有空白。編排者補 ⑤f 後同一變異紅 | HIT |
| E1 | 測試 ⑤d2:找不到混目錄時,重下指令保留 `--code=src`,前一句卻寫「先建節點」;修前紅(stderr 沒有「改好」) | HIT |
| T2 | 席位把 `gone` 改成全部擋下的 --code,測試照綠;編排者補 ⑤d2 後同一變異紅 | HIT |

## 修補因果(regression)

- C1、G1、T1:修前 2431062dd 已用 `_shlex.quote`,修前的測試也只用無空白的值(通才、測試合約兩席都用修前複本驗過同一變異存活)→ 原有漏查,不是 r1 修補造成。
- T2:「找不到混其他理由」的路徑是 r1 修補才有的,行為本身沒錯,是 r1 新測試沒釘重下指令內容 → 原有漏查(r1 修補的測試缺口),不算行為回歸。
- E1:修前遇到目錄就直接回傳、不印重下指令;r1 修補後混合理由時印出照貼仍會被擋、卻寫「先建節點」的那一行 → 有證據的修復回歸,列 regression-set。

## 根因分組與處置(5 條全折;本輪有 major,minor 一律折)

| 組 | 條目 | 折法 |
|---|---|---|
| 引號沒有測試守 | C1、G1、T1 | 加 ⑤f:節點名 `S B`、路徑 `src/sp ace.py`、responsibility 含空白、雙引號、`$HOME`、反引號,照 shell 規則切開重下指令重跑 → rc 0、三者原樣 |
| 混合理由的重下指令 | E1、T2 | 有其他理由被擋的 --code 時,前一句改講「上面其他被擋的 --code 改好後再建節點」;加 ⑤d2 釘重下指令保留目錄那支、拿掉找不到的、有「改好」;加 ③c 同一支找不到給兩次照講「先建節點」 |

先列出處:重下指令只在 `_cmd_new_code_blocked` 一處組;前一句只有一處印;筆記說法出處是 Systems/lumos-cli-write 的 WHY(已補)與 `_cmd_new_code_blocked` 的 docstring(原本就寫其他理由照留)。

## 先查世界

PRIOR-ART:shlex 官方文件寫 `join` 是 `split` 的反函式,引號處理要拿含空白與引號的字串驗(文件的例子就是 `'Multiple words'`);採「照 shell 規則切開再真跑一次」當測試判準,值刻意放空白、雙引號、`$`、反引號。來源 https://docs.python.org/3/library/shlex.html
方向:對 — 印給人照貼的指令用 shlex.quote 逐項加引號、值寫成 `--旗標=值` 是官方文件與 argparse 已知行為的標準做法,這輪的缺口在測試輸入太窄,不在做法;來源 https://docs.python.org/3/library/shlex.html 、 https://bugs.python.org/issue9334
PRIOR-ART:混合理由時的提示措辭是本工具自己的訊息,沒有外部規格可照。

## 修補結果

- 先紅:⑤d2 修前紅、修後綠;⑤f 修前就綠(它是守引號的測試),拿掉引號的變異下紅。原始輸出見 `r2-repro.txt`。
- 修補行與新測試的變異 5 個:拿掉引號、前一句永遠「先建節點」、永遠「改好」、改回用 `len(gone) < len(bad)` 判(同一支找不到給兩次會誤判)、重下指令拿掉全部擋下的 --code;5 個全殺。
- 子集:sgfix 41、about_code 109、new_system 13、restore_sop 12,全部 0 failed;lint-new clean。
- 修補改到 `scripts/test_lumos.py`(t_sgfix_new_code_missing_teaches_order 加 ③c、⑤d2、⑤f),要使用者簽名。
