# code-證據包產生與派工注入 r5 收貨紀錄

- 範圍:1e944cd3f3d196f46a28f488237dcc9fc2e36be5..9290fca3f90ec97625d6805a8e66bd46d527a9a1(凍結 r5-snapshot.patch,3254 行;排除 governance/、docs/.*.jsonl 帳、計劃 B、計劃 C、證據先行代碼審_計劃)。r4 之後把主線 1e944cd3f(部署後驗收 PR #300)合進來,分岔點改成 1e944cd3f,主線帶進的改動不屬這次。派工前 fetch 主線仍在 1e944cd3f;派工後另一個會談通知主線前進到 034a9323(代碼審留痕的等級要相符),不影響這輪審查範圍,收尾前再合主線。
- 第五輪是 AI 代裁加開(cap-decision extra-round,依使用者「通告所有工作區,進入無人值守模式,可簽署、裁決、超過三輪的審查開始上網收最佳解」);跑滿回顧已記(cap-retro.json)。
- 拆包:r5-pkg-src.patch(1267 行)、r5-pkg-docs.patch(774 行)、r5-pkg-tests.patch(1213 行)、資安席拿整份;三包檔案合起來 14 支,跟凍結 patch 一致。
- 修補鏡頭:r5-repair.patch(1a5a96ad→0cdf553ff,單一修補提交);供審的是 r5-repair-src.patch、r5-repair-tests.patch、r5-repair-docs.patch;修正關卡 r4 合主線後重跑 ✓ 全部通過(455.6s,修正前 1a5a96ad → 修正後 9290fca3),殺傷力配方 259cf76bb8ae 重跑仍殺得掉;寫在 r5-repair-binding.json。
- 席位編制:正確性、資源、通才、架構對齊、邊界、整合、資安,另加世界-sonnet(超過三輪每輪加一席世界鏡頭)。外家席沒派:單家族視角下未發現重大問題。
- 派工前機械查:lint-new 同範圍 rc0、狀態 clean;pitfalls 只留 1 筆 pitfalls-builtin(scripts/lumos `os.open`),回報的席都判誤報。
- 圖譜鏡頭:掛鉤在這台機器忙時仍算不完、不寫快取(cache_hit 仍是 False);手跑 `dispatch-lens --json` 存成 r5-lens.txt(5297 字、固定席 8 篇,篇目跟 r4 相同、只換順序),派工詞寫明必讀。各席都逐條答了固定席;「這次新增的殘留」段各席自己翻 diff,沒有動殘留索引。
- 收貨四道:八份 report-normalize 都已正規化;quote-check:正確性、架構對齊、整合、資安全錨;邊界 #1(引句跨三行)、#2 與世界 #1(引的是修補沒改到的 docstring 原句,不在差異裡)錨不到,見重現表;資源、通才兩席乾淨、沒有引句;refcheck 只有 `governance/residual-index.json` 不存在(席位說它沒變動);seat-check 只有「manifest 沒提到」觀測。
- 臨時目錄:世界席自承沒清自己那一層,收貨後由編排者確認沒有程序開著再用字面路徑刪;整合席自承留下兩個認不出名字的 gctl-run-* 現場沒刪,系統暫存區的 gctl-run-* 由多個會談共用,認不出是哪個就不刪。

## 先查世界

- PRIOR-ART:子程序繼承被擋的訊號遮罩(f57、f59、f64、f67)——glibc 手冊與 FreeBSD 核心說明:新程序繼承父程序的訊號遮罩,fork 時複製、exec 後仍保留;CPython 舊討論(2003 python-dev)與 gh-127586(multiprocessing 的資源追蹤程序開子程序前擋訊號)、D 語言 spawnProcess bug 21575 都踩過同一件事,修法是在子程序那一側(fork 後、exec 前)解除遮罩,或用 posix_spawn 的 setsigmask 直接指定子程序遮罩。這輪判放行:我們收工具一律用 SIGKILL,收尾不受影響;實害只在檢查工具自己靠 SIGINT、SIGHUP 收它的孩子,目前沒有實例。後續修法採「子程序那側解除」(`_lint_spawn` 已有開程序前執行的 `cap()`),記進工單。來源 https://ftp.gnu.org/old-gnu/Manuals/glibc/html_node/Process-Signal-Mask.html 、https://github.com/python/cpython/issues/127586 、https://issues.dlang.org/bugs/21575/ 、https://mail.python.org/pipermail/python-dev/2003-December/041326.html 。
- 方向:對 — 「開程序前擋、登記完解除」本身各席都驗過守得住(改壞即紅);新冒出的是它的已知副作用(遮罩傳給子程序),世界上的對應做法是在子程序側補一步解除,不是換掉擋訊號這個形狀。來源同上兩個網址(glibc 手冊、gh-127586)。
- f60、f61、f62(測試缺口):同 r3、r4 的做法(逐處改壞補案例),這輪是放行、記進工單,不另查。
- f58、f63、f65、f66(設定讀取、文件貼法、工單序號、開關讀被審工作樹):照程式實際行為判,查無需外部做法。

## 修補因果

- 由上一輪修補(1a5a96ad→0cdf553ff)造成:
  - f57、f59、f64、f67(同一根因):r4 折入 f41 讓 `_lint_spawn_mask` 多擋 SIGINT、SIGHUP,遮罩跟著傳給檢查工具子程序;修前子程序只被擋 SIGTERM,修後擋 SIGHUP、SIGINT、SIGTERM(重現表)。`_lint_spawn` docstring 的誠實邊界句沒跟著改。
  - f63:r4 折入 f54 在派工範本加的 `LUMOS-EVIDENCE:` 行要人貼「冒號後的值」,跟 06 速查、lumos-code-loop 說明要人「整行原樣貼」相反。
  - f65:r4 補工單時把新的第 5 項插在第 4 項前面。
- 不是修補造成:f58、f60、f61、f66 修補前就存在;f62 是 r4 新改的訊息字樣沒有測試守(同 r4 對 f56 的判法:修補新加的東西沒有守衛,不是既有行為退步)。
- `--regression-set f57,f59,f63,f64,f65,f67`。

## 重現表

| id | 席 | 重現 | 結果 |
|---|---|---|---|
| f57 | 正確性 F1 | 同 f59 的遮罩對照(scratchpad/r5work/inh.py,處理器都設成丟例外、`_lint_wt_begin(handler=False)` 後用 `_lint_spawn` 參數清單版開 python 印自己的遮罩) | HIT |
| f58 | 架構對齊 F1 | 讀 `_evidence_pack_config` 與 `_note_lint_config`、`_lint_new_config`、`_fix_check_config`:各自讀 .lumos/config.json,沒有共用函式 | HIT |
| f59 | 邊界 F1 | inh.py 對修後 scripts/lumos → `childmask ['SIGHUP', 'SIGINT', 'SIGTERM']`;對修前 1a5a96ad → `childmask ['SIGTERM']` | HIT |
| f60 | 邊界 F2 | 隔離複本拿掉 `_lens_evidence_read` 的「沒有 # 或 sha 不是 64 碼」兩行,跑 `-k t_lens_evidence_pack_missing_note` → 39 passed, 0 failed;`-k t_lens_evidence` → 128 passed, 0 failed | HIT |
| f61 | 邊界 F3 | 隔離複本把撞號尾碼改成固定 `-2`,跑 `-k t_evidence_pack_stable_ids` → 21 passed, 0 failed;`-k t_evidence_pack` → 134 passed, 0 failed | HIT |
| f62 | 邊界 F4 | 隔離複本把 `_EVIDENCE_PACK_FORCE` 的「與系統暫存區的 lumos-lint-*.sarif 」拿掉,跑 `-k t_evidence_pack` → 134 passed, 0 failed | HIT |
| f63 | 整合 F1 | `grep LUMOS-EVIDENCE`:templates.md 第 180 行寫「印的那一行冒號後的值」;06 速查第 7 行寫「把它印的 `LUMOS-EVIDENCE:` 那一行原樣貼進」;指令印的是整行 `LUMOS-EVIDENCE: <路徑>#<sha256>` | HIT |
| f64 | 整合 F2 | 同 f59 對照;`_lint_spawn` docstring 只寫「檢查工具因此收不到 SIGTERM」 | HIT |
| f65 | 整合 F3 | 工單條列行首依序是 1、2、3、5、4 | HIT |
| f66 | 資安 F1 | 讀 `_dispatch_lens_evidence`:`_evidence_pack_config` 讀工作樹 .lumos/config.json,off 時讀檔前就回空 | HIT |
| f67 | 世界 F1 | 同 f59 對照 | HIT |

## 處置

這輪八席都沒有 major 以上,全部 minor;第五輪已超過上限兩輪,折入程式就要再開一輪全新席看修正差異,這輪全部附理由放行,修補併進範圍 6 那條分支(工單已列)。

- f57、f59、f64、f67 minor(正確性 F1、邊界 F1、整合 F2、世界 F1):放行。理由:收工具一律用 SIGKILL,收尾不受影響;實害只在檢查工具自己用 SIGINT、SIGHUP 收它的孩子,四席都沒有實例。改法(子程序側解除遮罩、docstring 照實寫三個訊號、補驗子程序遮罩乾淨的案例)已記進工單第 6 項。
- f58 minor(架構對齊 F1):放行。理由:鄰居本來就各抄一份、沒有共用函式可對,抽共用是純改寫;已記進工單第 3 項同一批。
- f60、f61、f62 minor(邊界 F2、F3、F4):放行。理由:三處都是補案例(缺 # 的標記行、第三筆撞號、強制結束訊息新字樣),行為本身照計劃寫的做;已記進工單第 2 項。
- f63 minor(整合 F1):放行。理由:貼錯時不是靜默失敗,派工附加段會印「證據包沒附上:路徑要是 repo 根起算…」;範本與說明統一成同一種貼法已記進工單第 7 項。
- f65 minor(整合 F3):放行。理由:純序號,內容與修好條件都對;改序號會讓這輪已引用的「第 4、5 項」對錯,下次改工單一併重排。
- f66 minor(資安 F1):放行。理由:要刻意改設定檔才成立,屬威脅模型外的刻意偽造;開關改讀分岔點版本已記進工單第 8 項,跟新增告警閘同一做法。
