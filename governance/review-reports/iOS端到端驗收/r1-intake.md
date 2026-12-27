# r1 收貨紀錄(2026-12-26)

preflight-4: ran

四席:正確性、邊界、整合、架構對齊。格式正規化、引句比對、引用路徑三道全過;席位沒有動過 repo。

## 前掃(凍結之前已改進計劃)

| 改前 | 改後 |
|---|---|
| 零檢查的流程會被擋 | 只有新流程、而且整套跑過才擋;舊流程只提醒,按功能跑時不判 |
| 預設排除對 iOS 的資料夾碰不到 | `App/src/testSupport/` 會被略過;iOS 整個不套用,加 S17 |
| 舊版 lumos 讀到 iOS 設定照樣擋 | 只在主線已經有驗收設定時 |
| 共用函式比原文 | 比語法樹(去掉說明文字),列出要比的函式,`Steps` 的開頭那段不比 |
| 三份雜湊比對沿用、不用改 | 比對邏輯不改,訊息要照平台給字 |
| 總表位置沿用 | 位置寫死 Android,要改成照設定決定 |
| 「放行」「開場掛鉤」等詞沒定義;S14 沒寫例外 | 補進〈名詞〉;S14 寫明指令名與環境變數名除外 |
| 不認模組的理由寫「太慢」 | 出處不支持,改寫成自己的取捨 |

## 重現

方法:讀被點名的程式;c2、b1、c8、b4、b6、b7、i5 另外實跑(臨時 repo、`simctl list devices -j`、截圖工具包原文)。

| id | 重現 | 看到什麼 | 處置 |
|---|---|---|---|
| c1 | HIT | 計劃的清單沒有 `Podfile.lock`、`project.yml`、`.icon`;指紋只含 `app_dirs` 與素材 | 折:改成認不得就擋(S15) |
| c2 | HIT | 臨時 repo 搬 `Legacy/`,差異清單有舊路徑 `Legacy/L.swift`;`_e2e_fingerprint` 對不存在的 `app_dirs` 項回錯 | 折:刪檔往上找還在的資料夾(S19) |
| c3 | HIT | `_e2e_feature_record` 只寫 run_id、ended、commit;按功能那條在比平台之前就回 | 折:S20、S21 |
| c4 | HIT | `pre-push` 那段逃生路是寫死的字 | 折:S24 |
| c5 | HIT | 體檢 AE 段與開場掛鉤的字樣 Android 專案也看得到 | 折:〈範圍〉第 1 點寫明例外;codex-harness 列入筆記落點 |
| c6 | HIT | `_e2e_runs_missing` 拿主線設定比;訊息走 `cfg_weakened` | 折:換平台就擋,照刪設定的先例(S23) |
| c7 | HIT | 計劃沒寫 Gradle 那兩條還跑不跑 | 折:寫明取代;S25 補 `android/` 一列 |
| c8 | HIT | 實跑 `stability: false` 加 `platform: ios`,印「stability 段:要是物件」 | 折:平台檢查排到最前面;S3 補一列 |
| b1 | HIT | 臨時 repo 更新子模組,差異清單只印 `Packages/Pay` | 折:S15 補一列 |
| b2 | HIT | 計劃的清單沒有 `.js`、`.json`、字型 | 折:同 c1 |
| b3 | HIT | 同 c1 | 折:同 c1 |
| b4 | HIT | `simctl` 的清單照系統分組;計劃沒寫只收 iOS(本機只裝了 iOS 系統,手錶那組沒有實際看到) | 折:只收 iOS;S22 |
| b5 | HIT | 計劃沒寫從哪裡列資料夾 | 折:從 git 追蹤的檔推;S5 |
| b6 | HIT | 字串比 `'2.9.0' >= '2.12'` 是真 | 折:拆數字比;S10 補一列 |
| b7 | HIT | 工具包範本沒收到 `DEVELOPER_DIR` 時固定用 `/Applications/Xcode.app` | 折:呼叫時帶上;S22 |
| b8 | HIT | 同 c5 | 折:同 c5 |
| i1 | HIT | 同 c4;既有測試斷言「Android 端到端驗收 →」 | 折:S24,測試一起改 |
| i2 | HIT | 同 c1;Kotlin、Dart、JS 共用碼也不在清單 | 折:同 c1 |
| i3 | HIT | `E2E_HISTORY_REL` 與 `evidence` 寫死;挑中模擬器的分支沒有條款 | 折:S20、S21、S22 |
| i4 | HIT | project-notes 三處只寫 Android 腳本;help 與指令索引寫 Android | 折:筆記落點補三處,說明另放一支檔 |
| i5 | HIT | 計劃沒有接入步驟;安裝參數確實是 `--platform`、`--device`、`--app-id` | 折:加〈第一次接入〉 |
| i6 | HIT | `load_config` 回 0 時不印東西 | 折:轉印提醒;S5 |
| i7 | HIT | 同 c2 | 折:S19 |
| a1 | HIT | `_gradle_module_of` 的說明寫明 Swift 套件共用;Android 的免除停在下一個模組 | 折:沿用同一條規則(S18)。它的第 4 點(專案檔要逐檔免除)不照搬,理由見下 |
| a2 | HIT | 印字的兩支函式靠清單鍵選分支 | 折:寫明清單鍵與兩個分支 |

a1 第 4 點:Android 要逐檔免除,是因為一行資料夾會把整個建置根的建置檔一次消音。iOS 這邊認不得就擋,專案檔第一次改到就會被點名;要消音得有人把包住它的資料夾明寫成「不進 App」。代價寫進〈實務隱患〉的漏擋。

## 先查世界

- 沒涵蓋的檔。PRIOR-ART:查了 Turborepo、Nx、Vercel、XcodeSelectiveTesting 怎麼處理對不到專案的檔。Turborepo 預設把不屬於任何套件的改動當成全部受影響(https://github.com/vercel/turborepo/pull/7549);Vercel 同樣,而且有人要求做成可調(https://community.vercel.com/t/skip-unaffected-projects-treats-all-non-workspace-changes-as-global-make-it-configurable/44061);Nx 鎖定檔一改就全部受影響、可調(https://nx.dev/docs/features/ci-features/affected)。採用:認不得就當有影響,讓專案明寫排除。XcodeSelectiveTesting 對不到目標的檔怎麼處理沒查到。列舉副檔名列為排除,這一輪已被三席各自打穿。
- 字樣、按功能跑、總表、換平台:都是把既有機制補到第二個平台,沒有外部做法可借;照鄰居的先例,沒有另外上網查。
- 版本比較與挑模擬器:照工具自己的輸出格式(實跑),沒有另外上網查。

## 成本

20 個開源專案的根層項目,扣掉點開頭與 `.md` 之後 8 到 46 項,多數 12 到 26 項。寫進計劃〈實測〉與〈實務隱患〉。
