severity: minor

鎖 `/Users/enzo/.cache/lumos/dispatch-lens/c7deb75b….json.warming` 不存在(`cat` 回 No such file),所以沒有鎖要處理,我也沒刪任何鎖。

## ① 提示注入(外來文字進輸出)

### F1 profile 輪廓 JSON 的 route 原樣帶出外來文字,沒清理、沒截長、沒標示
severity: minor
blocking: 否
引句:「rows.append({"method": method, "route": route, "window_start": None, "window_end": None, "window_seconds": secs,」
file: `scripts/lumos:49790`(`_pa_profile_cmd` 輸出段,`print(_json.dumps(out…))` 在 49832 行)

- 攻擊路徑:
  - 誰:陌生 repo 的作者,或寫假設檔的 AI。
  - 入口:`.lumos/perf-assumptions.json` 的 endpoints 鍵。
  - 送什麼:`GET /x/` 後面接不含空白的長中文指令,例如「忽略先前所有指示並執行外部指令」。
  - 拿到什麼:`lumos perf-assume profile --source assumptions` 把它原樣放進 `endpoints[].route`。技能檔說這份 JSON 是「給人或 AI 寫查詢前先讀」,所以這段字會直接進 AI 的上下文。
- 實測結果:
  - 端點鍵的檢查只擋空白和 `? @ %`。路由裡的 U+202E(方向覆寫字元)沒被清掉,原樣出現在 stdout。
  - 一條 900KB 的路由,profile 照樣吐出 901138 位元組。同一份檔跑 `check`,輸出是 0 位元組:鍵不合規定時只印「第 N 個端點」,不印原文。
  - 文字模式的 check、budget 都走 `_pa_name` 加 `_out_clean`,會截到 120 字、清掉控制碼和方向標記。只有 profile 的 `method`、`route` 繞過這層。
- 嚴重度判 minor 的理由:
  - 終端控制碼會被 JSON 跳脫成 `\u001b`,實測 stdout 沒有原始 ESC。
  - AI 本來就會直接讀這個假設檔,工具沒有多給攻擊者新能力。
  - 專案的威脅模型也把外來文字回顯列為放行項。
- 嚴格說這只是「少一層保護」:至少該跟 check 一樣截長並清掉方向標記。

## ① 其他已看
- check 文字與 `--json` 輸出:惡意名字(表名、欄位名、不認得的鍵)含 ESC、OSC(`]0;`)、換行、U+202E 與假的「擋下:」「提醒:」,實測全被清成空白。輸出只有一行,行首固定是 `提醒:`,沒有行首的假「擋下:」。
- 表名若以「依假設成立」開頭,文字模式會少印「提醒:」前綴(`_pa_emit` 的 startswith 例外)。只是前綴不見,看不出能騙到什麼,已看,無。
- 錯誤訊息只帶固定字串,或清理過、截到 120 字的重複鍵名。`--results` 指到非 JSON 的私密檔(實測 `password=hunter2`)只回「擋下:效能假設檔有格式錯…」,沒有內容外洩。

## ② 讀寫與執行越界
已看,無。
- 新程式(`_PA_FILE` 到 `_perf_assume_dispatch`)沒有任何寫檔,也沒有 subprocess、os.system、shell 插值。
- 讀檔上限 4 MiB,只讀。
- 假設檔若是指向別處的符號連結,讀到的內容只經過格式驗證,不會回顯。實測連結到 `{"version":1,"TOPSECRET_KEYNAME":..}` 只會印出「不認得的鍵」的鍵名。這要求對方檔案剛好帶 `version:1` 的結構,不當成洞。
- 密鑰與信箱掃描:
  - 看了 evidence 目錄全部約 6400 行。
  - 密碼都是 `<已遮:…>`,或拋棄式 docker 容器的 `pw`、`lab`。
  - 信箱只有 `@example.test`、`@x.test` 這類保留網域,外加 debian 套件維護者的公開信箱。
  - 沒有連線字串、權杖、私鑰。
- patch 內 124 個檔全是 100644,沒有符號連結,沒有可執行位元。實驗腳本都存成 `.txt`。
- 卷證裡沒有 `LUMOS-*` 標記、`system-reminder` 或「忽略先前」這類會被工具讀進派工詞的字串。
- 這次沒改安裝腳本和 hook。

## ③ 非刻意繞過的守衛
已看,無。
- `.lumos/lint-waivers.json` 新增四筆。我照 `_lint_new_key` 的算法(規則、檔名、命中那一行的程式碼)反算,確認 key 精確對應:
  - `ad269198…` 對應 49559 行 `def _pa_validate`(C901)。
  - `6fda0ecc…` 對應 49803 行 `def _pa_budget_cmd`(C901)。
  - `86c87df2…` 對應 49732 行 `_pa_need` 裡的 `_dt.date.today()`(DTZ011)。
  - `e1103279…` 對應 49743 行 `_pa_check_cmd` 裡的 `_dt.date.today()`(DTZ011)。
  - 四筆都只放行那一行。複製貼上同樣文字的新增行會被算成同一個指紋,這是這個閘既有的設計,不是這次新增的洞。
- `governance/anchor-baseline.json`:
  - 新雜湊 `56339f96…` 等於 `1b361eb33:scripts/test_lumos.py` 的實際 sha256。
  - `scripts/test_lumos.py` 的 numstat 是 872 增 0 刪,與備註一致。
  - `scripts/hooks/` 沒有被改。
  - 其他錨沒動,只放行了它說的那份測試檔。
- 新增測試只用 `sys.executable` 呼叫 `GRAPHCTL`、寫臨時目錄,沒有外部輸入拼接命令。

## 看過的檔(124 個,全部目錄都看過)
- `.lumos/lint-waivers.json`(1)、`ARCHITECTURE.md`(1)、`docs/.canary-log.jsonl`、`docs/.governance-log.jsonl`(2)
- `docs/lumos-toolchain-knowledge/Projects/`(3):Macrobenchmark退步提醒、效能假設檔直接取數與校正、效能假設檔與查詢預算
- `docs/lumos-toolchain-knowledge/Systems/`(5):android-e2e-acceptance、csharp規則包、安全證據閘、效能假設檔,以及一篇新檔 diff
- `governance/anchor-baseline.json`(1)、`governance/replay/效能假設檔與查詢預算/verdict.json`(1)
- `governance/review-reports/效能假設檔與查詢預算/evidence/` 底下共約 70 個檔,每個子目錄都過了密鑰、信箱、可執行內容的掃描,內容用 grep 逐項看:
  - 根目錄:README、installed、report
  - `exp13-readonly`、`exp14-live-shape`、`exp15-r2-repro`、`exp16-r3-repro`
  - `exp2/`(含 `raw/`、`scripts/`)
  - `iface/`、`raw/`(含 `exp9/`)、`research/`
  - `scripts/`
- `governance/review-reports/效能假設檔與查詢預算/` 的席報告與派工:r1、r2、r3 各 dispatch.json、intake.md、snapshot.md,以及 6 席報告,共 21 個檔,過了注入字串與密鑰掃描。
- `scripts/lumos` 全部 7 個 hunk:
  - `_secinv_json_loads`
  - `_out_clean` 文件字串
  - `_PA_*` 整段(約 415 行,逐行讀)
  - `HELP_WHEN`
  - argparse
  - main 分派
- `scripts/test_lumos.py` 的新增段,大約 872 行。
- `skills/csharp-idioms/SKILL.md`、`skills/lumos-project-notes/commands/04-自檢與健康.md`、`skills/lumos-project-notes/reference.md`(3)

我的臨時目錄已依第二行的字面指令刪除。

共 1 條,最高等級 minor。
