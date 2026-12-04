severity: major

1. 共用截止時間管不到工具副本判斷,慢 git 會讓 20 秒預算超支約 4 倍
severity: major
blocking: 是
引句:「"vend": _vendored_skip(rr, rng, paths=paths), "layout": _nodehome_layout(sorted(set(tree) | set(paths)))}」
佐證 file: `scripts/lumos:37570`(`_vendored_state`)、`scripts/lumos:37650`(`_vendored_skip`)、`scripts/lumos:86489`(`_unseen_prep`)
- 失敗場景:消費專案(不是工具鏈本體)的分支改到 `scripts/lumos` 這類工具檔名,也改了 .cs 檔,而且 git 變慢。走到 `_unseen_prep` 這一行時,前面的 `_git_timeout(deadline)` 檢查都已通過。
- `_vendored_skip` 會對起點與終點兩個版本、各約 22 個工具檔名跑一次 `_lens_git(... "show" ...)`。
- 這些 git 沒有收到 deadline,各自用預設的 20 秒上限,所以總時間可到約 44 乘 20 秒。
- 這裡的總時間不受 `_UNSEEN_BUDGET` 約束,「整段共用一個 20 秒截止時間」在這一步不成立。
- 推送判定放行路徑(`_codeloop_unseen_step`)、`choice-points`、`test-guard` 都經過這裡,放行小結會被拖住。
- 重現:
  - 先建一個沒有 `skills/lumos-project-notes/SKILL.md` 的 repo。
  - 設定檔寫 `{"test_profile":"csharp-xunit"}`。
  - 分支改 `scripts/lumos`、`a.go`、`A.kt`。
  - 在 PATH 前面放一個 `git` 包裝,遇到 `show` 就先 sleep 1 秒再交給真的 git。
  - 呼叫 `_unseen_files(rr,'main..feat',_KT_SIT_EXTS,'adds',time.monotonic()+_UNSEEN_BUDGET)`。
- 實測:耗時 75.8 秒,結果 `error: None`。預算是 20 秒,函式既沒回「逾時」,也沒提早收手。
- 兩版對照:`git show dc25635b:scripts/lumos | grep -n 'vend.*_vendored_skip(rr'` 與在 `40a011ec` 的工作樹抓同一模式,都在 86489 行,內容逐字相同。把我那份固定版本的複本再跑同一支重現,結果如上。
- 歸因:有證據的原有漏查(這輪修補沒碰這行,修前修後相同)。
- 修法方向:`_vendored_state` 與 `_vendored_skip` 接 deadline(逐支 git 前先檢查剩餘秒數,不夠就回「逾時」),或在 `_unseen_prep` 外面包預算檢查。

審查結論:

零其他 finding。

**已驗的主張**
- `_nodehome_list` 的 timeout 是單次上限。`_unseen_prep` 先算 `left = _git_timeout(deadline)`,`left <= 0` 就不呼叫,否則把 `left` 傳給 `timeout=`。逾時後用 `_git_timeout(deadline) <= 0` 區分「逾時」與「git 讀不到」,邏輯正確。
- `_sc_numstat` 改用 `_git_timeout`。有 deadline 時行為與修前相同(`cap=20` 等於 `_UNSEEN_BUDGET`)。deadline 為 None 的既有兩個呼叫端保持不設逾時。
- memo 讓三格只算一次後,第一格逾時或出錯,結果以 `memo["prep"]={"error":...}` 快取。第二、三格直接回該錯誤,不再叫 git。lint 格的 `_unseen_lint_seen` 只讀設定檔,不叫 git。
- 要說明的邊界:如果 `_unseen_prep` 丟例外(被 `_unseen_files` 接住),`memo["prep"]` 不會被寫入,下一格會重算一次。重算仍受共用 deadline 約束,且需要罕見的例外,所以不列 finding。
- `disarm_unseen()` 與 `arm_unseen` 成對,行為等同原本設 `on_ml = None`。
- `_unseen_choice_lines` 拿掉參數後,呼叫端也同步改了。
- 大輸入:`_nodehome_list`、`frozenset`、`sorted`、`_nodehome_layout` 都是線性。我只讀過程式,沒有實跑 5 萬支檔或 50 萬路徑的實驗,屬於未驗。

**三問答覆**
- ①原問題的修復效果:剩餘秒數改用 `_git_timeout` 的語意由程式碼閱讀確認。「逾時後另兩格不再叫 git」由 memo 的程式邏輯確認。這兩點沒有跑行為重現。
- ②修補處的正常、錯誤與相鄰路徑:修補範圍內的 numstat 與 ls-tree 路徑仍成立。相鄰的 `_vendored_skip` 路徑不成立,見 finding 1。
- ③新發現的同一案例:修前與修後都是 75.8 秒(同一行程式碼),所以不是修補造成的回歸。

**未驗範圍**
- 這輪新增或改動的測試案例沒有逐案跑過。
- `_codeloop_disp_range` 的 `git merge-base` 沒設逾時(`scripts/lumos:79327`)。這是共用的既有函式,在 deadline 起算之後執行。我沒有造出具體重現,依抑噪規則不列為 finding。

總結:最高 major,共 1 條,blocking 1 條
