# r3 收貨紀錄(2026-12-04)

材料:`r3-snapshot.patch`(1784 行,範圍 afa167a5..40a011ec,排除卷證目錄、兩本帳與設計審凍結判定;sha256 5f6a7c7e38291847a30863b5efbfb2c917be05576aa8b71e445f6a5c1450afee)、修補鏡頭 `r3-repair.patch`(424 行,dc25635b → 40a011ec)與 `r3-repair-binding.json`。修正關卡 r2 全部通過(`r2-fixcheck.txt`);殺傷力配方 259cf76bb8ae 重跑 killed。

七席(皆 sonnet,本迴圈最後一輪):正確性、邊界、資源、整合、通才五席讀修補差異,架構對齊與資安兩席讀完整快照。報告數:正確性 2、邊界 0(clean)、資源 1、整合 2、通才 1、架構對齊 4、資安 1。

編號:正確性 c1–c2、資源 r1、整合 i1–i2、通才 g1、架構對齊 a1–a4、資安 s1(照報告內出現順序)。

## 機械三道

- report-normalize:七份都已是正規化格式。
- quote-check:正確性、資源、通才、架構對齊、資安全錨;邊界 clean、0 條,沒有引句可抽;整合 #2 引句錨不到(抄到的是派工詞的字),同一件事 c2、g1 引句全錨,機械重現見下表,採信。
- refcheck:六份有發現的報告引的位置全部對得上(0 missing、0 out_of_range)。

## 重現表

| id | 觀察 | 重現指令/讀法 | 結果 |
|---|---|---|---|
| r1 | 工具副本那步(`_vendored_skip` → `_vendored_state` 對起點、終點各跑每支工具檔一次 `git show`)不吃共用截止時間,慢 git 下遠超 20 秒 | 讀 `_vendored_state`:`_lens_git(root, "show", …)` 走預設 20 秒上限;新測試用慢 git 替身(每支 0.3 秒、預算 1.5 秒),修前的寫法(變異「工具副本不傳截止時間」)單次上限 20、次數超過預算 | HIT |
| a1 | 選擇點那格的 skip_dirs 讀工作目錄設定,選擇點本身讀可信版本(`_choice_skip_dirs_at`) | 讀 `_unseen_prep` 與 `_choice_changed`;新測試起點沒有 skip_dirs、分支自己加,修前的寫法(變異「skip_dirs 讀工作目錄」)把 gen 底下的 .cs 扣掉 | HIT |
| c1 | `_sc_numstat` 的「剩下 ≤0 不呼叫」沒有測試 | 變異把那個判斷換成 `if False`,新案例(截止時間已過、記 subprocess 呼叫)翻紅 | HIT |
| c2 g1 i2 | `_tg_rb_entry` 判斷讀 `_TG_SRC_EXTS`,錯誤訊息與說明仍寫死 .kt/.java | 讀 `_tg_rb_entry`;三個提交各數一次 `tpath.endswith(_TG_SRC_EXTS` 與寫死訊息:51c9ab21 是 0/1、dc25635b 是 1/1、40a011ec 是 1/1 | HIT |
| i1 | 預期值表沒有 r2 補的三個案例(頂端在主線、skip_dirs、剛好 20 支) | 讀計劃〈預期值表〉 | HIT |
| a2 | `_unseen_decl_cfg` 加 `_unseen_decl` 是第六種讀設定外殼 | 讀 `_kill_cfg_load` 與五支 `*_load_config` | HIT(放行,見處置) |
| a3 | 逾時偵測兩種:`_sc_numstat` 接例外、`_unseen_prep` 事後看剩餘秒數 | 讀兩處;`_nodehome_list` 逾時時回 None、不丟例外 | HIT(放行,見處置) |
| a4 | 沒看提醒行印 stdout,choice-points 其他提醒印 stderr | 讀 `cmd_choice_points` | HIT(放行,見處置) |
| s1 | test-guard 逐行列檔名只經 `_kill_esc`,可印字的外來檔名原樣回顯 | 讀 `_unseen_guard_lines` | HIT(放行,見處置) |

## 根因分組

- G1 共用截止時間沒傳到每一層 git:r1、c1
- G2 選擇點那格的 skip_dirs 跟選擇點讀不同版本:a1
- G3 常數改成單一來源後文字沒跟上:c2 g1 i2、i1
- 放行:a2 a3 a4 s1

## 先查世界

- G1 截止時間:PRIOR-ART: Go context 的衍生期限只會縮短、不准下層重新起算(https://go.dev/src/context/context.go);gRPC 把截止時間換成剩餘秒數一路傳給下游,不給新的較長期限(https://grpc.io/docs/guides/deadlines/);CPython subprocess 用絕對截止時間算剩餘時間(https://github.com/python/cpython/issues/142195)。採用:本檔既有 `_lens_git_dl(…, deadline=)` 與 `_push_rev(…, deadline=None)` 的選填參數寫法,沿工具副本與讀可信版本兩條鏈一路傳下去,None 時行為不變。
  方向:對 — 這組在 r2(minor,放行)與 r3(major)連兩輪出現;上一輪放行的理由是「要改共用簽名」,而業界(Go context、gRPC)正是把同一個截止時間沿每一層傳下去,本檔也已有同形狀的選填參數,不用新機制(https://go.dev/src/context/context.go 、https://grpc.io/docs/guides/deadlines/)。
- G2 skip_dirs:PRIOR-ART: 本檔既有 `_choice_skip_dirs_at`(讀範圍起點與主線分叉點那一版,不讀被審分支自己寫的),直接重用;工作目錄沒提到 skip_dirs 就不讀,沿用 `_choice_skip_dirs_in_worktree` 的既有判法。
- G3:讀程式即可裁,屬本工具內部,沒查外部。

## 新機制的最小解理由

- 沒有新機制:截止時間參數照既有 `_lens_git_dl`、`_push_rev` 的選填寫法,只是往下傳;skip_dirs 改叫既有函式。

## 修補後變異表(以最後一次程式改動之後為準)

對這輪新加的判斷逐一改壞,跑 `-k t_honest_unseen_prep_deadline`:工具副本不傳截止時間、算完不看截止時間、skip_dirs 讀工作目錄、工具副本讀版本不吃截止、範圍兩端不傳、清單讀檔不吃截止、json 讀檔忽略截止、主線找法不傳、分叉點不吃截止、解版本不吃截止、可信版本不傳、讀設定不傳、cat-file 不吃截止、嚴格讀不傳,共 14 道全部殺掉;另 `_sc_numstat` 剩餘秒數判斷改成 `if False` 也殺掉。第一次跑時「清單讀檔」與「cat-file」兩道存活,補案例(記錄全部 show、沒有設定檔那一版)後殺掉。

## 歸因(修補鏡頭)

- 有證據的修復回歸(上一輪修補造成):i1(r2 修補補了三個案例,沒同步預期值表;修前 dc25635b 的表跟當時的案例一致)。
- 有證據的原有漏查:r1(`_vendored_skip` 那行在 dc25635b 與 40a011ec 一字不差)、a1(`_choice_skip_dirs_config(cfg)` 在 dc25635b 已出現,r1 修補引入)、c2 g1 i2(`tpath.endswith(_TG_SRC_EXTS` 在 dc25635b 已出現,r1 修補引入)、c1、a2、a3、a4、s1。
- 未判定:無。

## 處置

- 折入(G1):r1 c1
- 折入(G2):a1
- 折入(G3):c2 g1 i2 i1
- 放行:a2(不修:席位自判 ⚠ 專案本身就有五種讀設定外殼、沒有唯一做法可對;這份多了「判有沒有宣告」與還原警告記號兩個需求,併進任一支都要改它的語意)、a3(不修:`_sc_numstat` 接例外是原函式既有寫法,`_nodehome_list` 逾時回 None 不丟例外,事後看剩餘秒數是唯一能分辨的辦法;截止時間的算法已統一走 `_git_timeout`)、a4(不修:沒看提醒行是結果的一部分,計劃 S1 與測試都寫在標準輸出;choice-points 印到 stderr 的是「這次沒檢查到」那類執行狀況,不同性質)、s1(不修:席位自判 minor;本工具威脅模型是單人在本機讓 AI 依序操作,外來文字回顯放行,同 r1 s1;控制字元已由 `_kill_esc` 擋)
- refuted:none

## 上限

本輪是第 3 輪(上限 3),仍有兩條 major 折入。照手冊:先查方向(見〈先查世界〉G1 方向行)、`loop cap-decision --decision extra-round`(無人值守,使用者授權代裁)、寫跑滿回顧,再派全新席只看這輪修補差異。
