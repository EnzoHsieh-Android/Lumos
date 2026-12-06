# r1 收貨紀錄(code-新專案骨架首推正規路)

- 範圍:46bc14c54a5a66469da08b8364d77708b3c3451a..f0741ba72da284b0d19bca23a4a1f0f1c38d4ad7(standard;一位審查員+架構對齊)
- 凍結快照 r1-snapshot.patch(2118 行,sha256 93be1c5e7fd7730919171d992522f456809a24598ba1ea77a666bbf24dbc0d9b);兩席審 r1-review.patch(1366 行,扣掉 governance/review-reports 與兩本帳這些簿記檔,sha256 2d1d329ab4a1fbefcb7e3b42a7d6699ec82330281f75544c51eda8b141501aac)
- 派審前編排者自我變異見 r1-premutation.txt:22 個變異,第一次存活 9 個(1 個等價),補 2 支測試與 2 行樣本後 8 個都翻紅;因此派審前重建了規則包與程式兩個提交(b734610d2 → f0741ba72)
- 機械檢查:lint-new rc0 clean;兩份報告 report-normalize 已正規化、quote-check 全數錨定、refcheck 全 ok;seat-check 只觀測(兩席都沒提到樣本與計劃檔名,不擋)
- 收貨核對:git reflog 只有編排者自己的重建;工作樹沒被動過
- 圖譜鏡頭:dispatch-lens 一次 71 秒,hook 附不上,改存材料檔讓席位讀;正確性席回報沒讀到那份檔,固定席由編排者自己逐條答(見下)

## 發現與處置

| id | 席 | 原報 | 處置 | 理由 |
|---|---|---|---|---|
| C1 | 正確性-sonnet | minor | 折入 | 建置腳本路徑含空白,印出的 `lumos new system 建置設定 --code …` 照抄會被切成兩個參數、rc2 建不成家;計劃 S11 的目標是照抄就能跑。同族四處(建置組 new 與 append、資料夾組 new 與 append)一起改成用既有 `_sh_quote` |
| C2 | 正確性-sonnet | minor | 放行 | 已有同名節點「建置設定」但不是候選時,印出的新開指令會被拒建;計劃〈實務隱患〉已裁「專案已有同名節點時 lumos new system 會拒建,訊息照現行由 new 自己講;不另判」,這是設計審定過的取捨,不在這次改 |
| A1 | 架構對齊-sonnet | minor | 放行 | 建置腳本判定用正則而鄰居用 endswith:計劃〈做法〉範圍 3 指定單一來源常數 `_NODEHOME_BUILD_SCRIPT_RE`(要同時認 gradlew 與 .gradle.kts);鄰居 57549 那處同樣分大小寫,行為一致 |
| A2 | 架構對齊-sonnet | minor | 放行 | 建置組候選家顯示短名、資料夾組顯示 Systems/名:計劃預期值表 S12 寫死「候選家:建置」,改成完整路徑要改預期值表、重簽;只影響顯示,append 指令用的是完整節點路徑 |
| A3 | 架構對齊-sonnet | minor | 放行 | 測試另寫 `_skp_env`:既有 `_ck_env` 第一個參數必填假 PATH,首推到空遠端情境用不上;只在測試檔,沒有產品行為 |

架構席另標 ⚠:A-4 乾節點列已讓 SBR 不刪 delay,C-18 名稱式不刪清單是同一效果的第二個放處。該席自判不算 major;型錄〈乾節點規則〉分工段已寫明兩種乾的範圍(整個呼叫判乾/只停用刪除),A-4 是「內部也不值得變異」那類,歸類一致。不另開條。

## 圖譜固定席(編排者自答)

- Systems/kotlin規則包:這次就是它的改動,WHY 已寫回、樣本逐行釘,不違反。
- Systems/bound-tests-gate、guard-kill、lumos-cli-lifecycle、lumos-cli-read、design-loop:diff 沒碰 code-loop check、guard kill、re-inject、search、處置閘這些函式,不影響。
- Systems/測試假綠形態(修 bug 的翻紅釘要配前置斷言):S1 測試斷言 stdout 含「選擇點 2 行都已逐行放行」,證明走到新分支;S3 第二段斷言「只能人驗」,證明走到沒有可守測試那條路;新單元測試斷言事件清單,符合。
- Systems/pitfalls-code-loop:沒改 pitfalls 判級,不影響。
- 新增殘留:治理帳新增列沒有 residual-ask,沒改 governance/residual-index.json。

## 先查世界

PRIOR-ART:(C1 印給人照抄的指令加引號)Python 官方 shlex.quote 就是為「把檔名安全放進 shell 指令」而設,含空白的名字會被包成單引號;只適用 POSIX shell(本工具本來就只支援 macOS/Linux)。repo 內已有 `_sh_quote`(包 shlex.quote)32 處在用,照「補防護工具先找既有」重用,不另寫。來源:https://docs.python.org/3.11/library/shlex.html 、https://bugs.python.org/issue9723
排除:自己在外面再包一層引號(shlex.quote 已加,外包會壞);節點名(如 Systems/建置)不加引號——shlex.quote 會把中文也包起來,預期值表 S12 的 `lumos append Systems/建置 about_code …` 字樣會變,且既有訊息的節點名也都沒加。

## 先列出處清單(C1 同族)

- `_nodehome_render_build`:`lumos new system 建置設定 --code <檔>…`、`lumos append <第一候選> about_code <檔>`(每支一行)
- `_nodehome_render` 資料夾組:`lumos new system <名> --code <檔>…`、`lumos append <節點> about_code <第一支檔>`
- 同一函式其他段(home-removed、route、foreign)的指令用 `<檔>` 佔位、沒有真路徑,不在族內
- 反向案例:一般 ASCII 路徑照原樣印(S10、S12、S13 的字樣不變)

## 修補案例(repair / preserve)

- repair:路徑含空白的建置腳本與一般程式檔,印出的 new 指令 shlex.split 後每支檔是一個參數,照抄執行 rc0、home check 放行(新測試 t_skelpush_nodehome_paths_with_spaces_quoted,修前紅、修後綠)
- preserve:S10/S11/S12/S13 綁定測試(ASCII 路徑字樣不變)

## 帳

- regression_set:第一輪,不適用
