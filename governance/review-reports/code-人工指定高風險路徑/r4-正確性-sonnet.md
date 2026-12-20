severity: major

## c1 主線不叫 main/master、遠端也沒設 HEAD 時,「遠端已有的提交」只讀到分岔那一版,主線在分岔之後才加的清單讀不到
severity: major
blocking: 是 判成 standard,但遠端主線頂端的清單明明罩住被改的付款檔,該過最高級審查的改動被放行,而這正是這段修補要補的情境。
引句:「shas = list(dict.fromkeys(ln[1:] for ln in r.stdout.split() if ln.startswith("-") and _LENS_SHA_RE.match(ln[1:])))」
- 這是這段修補造成的不完整:修補只併 `rev-list --boundary` 的邊界提交,那是遠端已收下的版本裡離分岔點最近的那個提交,不是遠端追蹤分支的頂端。
- 重現(臨時 repo,不用真推送):
  1. 主線叫 `trunk`,先提交 `src/Payments/a.cs` 與 `src/Other/b.cs`,再從這個提交開 `feat`。
  2. `trunk` 之後才提交 `.lumos/risk-paths.json`(內容 `{"paths":["src/Payments/**"]}`)。
  3. 用 `git update-ref refs/remotes/origin/trunk trunk` 讓遠端追蹤分支追到 `trunk` 頂端,再刪掉本機 `trunk`;`refs/remotes/origin/HEAD` 沒設。
  4. 在 `feat` 上改 `src/Payments/a.cs` 並提交。
  5. 執行 `python3.14 scripts/lumos pitfalls --diff 4b825dc642cb6eb9a060e54bf8d69288fbee4904..HEAD --no-lint --json --repo .`。
- 實際結果:`tier: standard`,`risk_paths: {state: missing, why: no-base, ref: HEAD, hits: [], hits_total: 0, list_changed: false}`。
- 原因:`_risk_paths_mainline_tips` 只列 main、master、`*/HEAD`、`*/main`、`*/master`,列不到 `origin/trunk`。`_risk_paths_pushed_boundary` 只給出 `feat` 的分岔提交,那一版還沒有清單。
- 同樣的缺口也在起點不是空樹的範圍:`base` 是分岔提交時 `_trusted_decl_ref` 回 no-mainline、讀起點,再加邊界也是同一個舊提交。
- 計劃寫的「不看主線名字」因此只對「分岔時主線已經有清單」成立。已知缺口寫的是本機追蹤分支落後,這裡追蹤分支是最新的,不屬於那一條。
- 建議:邊界之外,也併「遠端追蹤分支頂端」(`for-each-ref refs/remotes/` 取前 N 個,超過就走既有的超過上限退路),不要只靠邊界提交。
- 測試 `t_risk_paths_pushed_boundary_unnamed_mainline` 的主線頂端就是分岔點本身(`g("update-ref", "refs/remotes/origin/trunk", base)`),所以抓不到這條。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81719`

## c2 含 `*` 或 `?` 的資料夾樣式(如 `src/*/Payments`)通過檢查卻永遠比不到底下的檔
severity: major
blocking: 是 這跟剛修的「沒寫 `/**` 的資料夾樣式」是同一根因,只是換成帶萬用字元的寫法;宣告的敏感資料夾被靜默放過,測試也沒守。
引句:「return [p] if any(ch in p for ch in "*?") else [p, p + "/**"]」
- 這是這段修補造成的不完整:修補只替完全沒有 `*`、`?` 的樣式補 `/**`,有萬用字元的照原樣。
- 實測 `_risk_paths_shape` 與 `_glob_first_match`:`src/*/Payments` 通過檢查,樣式清單只有它自己,比 `src/x/Payments/a.cs` 與 `src/Payments/a.cs` 都回 None。
- 依 git 路徑樣式的規則,這種寫法會罩住資料夾底下的所有檔。`src/*ments/`(結尾斜線)和 `src/Pay*` 會中,但前者靠結尾斜線補的 `**`,後者靠 fnmatch 的星號會跨斜線,不是正確判斷。
- 同一份清單裡只要有這種樣式就沒有錯誤提示,宣告者以為受保護。
- 建議:所有結尾不是 `/**` 的樣式一律多補 `p + "/**"`,不用判斷有沒有萬用字元。這樣多比一條只會多命中資料夾底下的檔,不會少比。
- `t_risk_paths_bare_dir_pattern` 只測沒有萬用字元的樣式,沒覆蓋這一格。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81527`

## 已查過、無發現
- 補讀失敗時先比主要那一版:讀程式與測試後,沒升時走 `_risk_paths_fallback`;空樹起點與算不出分岔點時不先比,這兩個除外條件和計劃一致。沒找到不該升而升、或該保守而提早停的路。
- `_risk_paths_pushed_boundary` 的 git 失敗處理:`for-each-ref`、`rev-parse`、`rev-list` 失敗都回 `decl-git-failed`,超過 8 個回 `too-many-mainlines`,終點先解成完整 sha 再交給 git,沒有範圍字串被當選項的風險。每個 git 呼叫經 `_lens_git`,預設逾時 20 秒。
- 本機沒有任何遠端追蹤分支時不跑列歷史,程式與測試一致。
- `refs/heads/` 全名那一點:`_push_rev` 解 `refs/heads/main^{commit}`,同名標籤蓋不過分支。
- 兩個回傳點都接了 `risk=_rp, names=_names`,`_risk_paths_safe` 包住例外。
- CI 補本機 main 的那行:fetch-depth 為 0,`|| true` 讓失敗不擋。
- 推送前掛鉤只換提示句,沒改解析:`grep '"tier": *"high"'` 不會被 JSON 跳脫過的檔名騙到。
- 圖譜固定席節點:這次沒附,不適用。
- 另有一個小問題不另列:被審分支自己上次推的版本現在也是邊界,先推壞清單會讓下一次推送再多一次 high,下一個提交就恢復,影響很小。
