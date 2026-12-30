severity: major
## 架構對齊審查結果(code-端到端驗收推送時照判 r1)

### 問 1:分層與依賴方向 — 對齊

- 身分判斷的傳遞路徑是 CLI `--keep-going` → `_codeloop_guard_verdict(keep_going=…)` → `_codeloop_e2e_step(hook=…)` → `_e2e_gate_evaluate` → `_e2e_gate_body` → `_e2e_gate_escape`。參數逐層往下傳,沒有跨層直呼,底層也沒有自己去讀 argv 或環境來認掛鉤(`scripts/lumos:120072`、`scripts/lumos:67005`)。
- 單獨跑的 `android-e2e check` 不帶 `hook`,走預設值(`scripts/lumos:67573`),跟原本的呼叫關係一樣。
- 雲端判斷仍然只有 `_in_ci` 一份,改值的規則改在這個單一來源裡(`scripts/lumos:228-232`),其他呼叫端(`scripts/lumos:84570`、`84747`)跟著一致。

### 問 2:命名與錯誤處理 — 結構對齊,命名有一處不一致

訊息與記帳方式對齊:`ci` 出口沿用 `rep["ledger"]` 加 `_skip_env_note(ok, done)` 的既有寫法(`scripts/lumos:3244`、`121166`)。結果仍用 `_e2e_gate_out` 回傳。

**F2**
severity: minor
- 引句:「def _e2e_gate_escape(hook=False):」
- 依據: file: `scripts/lumos:68846`
- 說明:同一支檔裡 `hook=` 這個參數名已經有固定意思,是「哪支掛鉤」的字串標記(`hook=_NOTELINES_PRECOMMIT`,另見 `68857`、`69866`、`81925`)。這裡拿它當布林值,表示「是不是掛鉤叫的」。鄰居表示這件事用的是 `pushed` 或 `gate`(`scripts/lumos:84565` 的 `_note_reread_print(root, res, gate, hard, pushed)`)。

### 問 3:第二種做法 — 不對齊

**F1**
severity: major
- 引句:「hook:推送前掛鉤叫的(認法是掛鉤一定帶、雲端流程檔從來不帶的 --keep-going),環境看起來像雲端也照判。」
- 依據: file: `scripts/lumos:124002`
- 對照:專案已經有兩種認掛鉤的方式。
  - 專用旗標 `--gate`,說明寫明「推送前掛鉤帶;CI 不帶」(`scripts/lumos:124002-124003`,掛鉤端在 `scripts/hooks/pre-push:1005`)。
  - `_push_attempt()`,docstring 是「推送前掛鉤給這次推送的編號;不是掛鉤叫的回空字串」(`scripts/lumos:1965-1967`)。
- 這份 diff 另起第三種:拿一個控制輸出行為的旗標(「六道都跑完、印 LUMOS-BLOCKS」)兼當身分記號。之後接手的人看到「這是不是掛鉤叫的」,得知道不同的閘看不同的東西;替雲端流程檔加 `--keep-going` 想一次看全部擋下的人,也會意外改掉端到端那道的判定。
- ⚠ 交編排者裁:計劃筆記有寫理由。推送編號與 `--strict` 兩個方案寫了否決原因;「不加新旗標」寫在 PRIOR-ART。借用 `--keep-going` 的實際好處是 2026-10-14 起的舊掛鉤不用更新就生效,新旗標做不到。旗標說明與 `t_keep_going_marks_hook` 也守住了兩端。但依嚴重度錨,這仍是第二種做法,所以我標 major。計劃的否決清單沒有直接回答「為什麼不照 `--gate` 的樣子開專用旗標、舊掛鉤再退回看 `--keep-going`」。

**F3**
severity: minor
- 引句:「def _ql_call(fn, **env):」
- 依據: file: `scripts/lumos_tests/test_070_events_reader.py:257`
- 說明:新分檔自造了幾支鄰居已有的輔助函式。
  - `_ql_call` 的換環境變數,鄰居是 `_with_env(env, fn, drop=…)`,用 `mock.patch.dict` 還原。新的只多了抓 stdout 和 stderr。
  - `_ql_events` 對應 `_e2eg_events`(`scripts/lumos_tests/test_015_spec_path.py:120`)。
  - `_ql_env` 的 git 設定隔離對應 `_e2e_isolated_env`(`scripts/lumos_tests/test_014_android_native.py:847`)。
- `_ql_repo` 與 `_ql_push` 要真的 `git push` 加真掛鉤,現有的 `_e2eg_proj` 不提供遠端和掛鉤,另寫有理由,不算在內。同一檔其他地方有正常沿用 `_e2eg_proj`、`_e2eg_check`、`_e2e_run`、`_e2eg_runs`。新測試另開不帶編號的 `test_<主題>.py`,符合檔頭慣例。

### 總結

不對齊共 3 條,其中 major 1 條(F1)。max severity:**major**。

本席只讀 repo,沒有寫任何檔,也沒有建立 `/tmp` 下的臨時目錄,所以沒有東西要清。沒有跑任何測試。
