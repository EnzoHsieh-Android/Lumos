severity: minor

**1. 分層與依賴方向:對齊。**
- `_choice_push_round` 呼叫新的 `_choice_push_no_plan`(`scripts/lumos` diff 的 `return _choice_push_no_plan(rr, at_sha, res["lines"], n_need, site=site)`)。這跟同函式既有的 `_choice_push_unverified(...)` 一樣,是同層往下呼叫。新函式再呼叫 `_choice_push_waivers`、`_choice_push_event`、`_choice_bad`,都是 `_choice_push_read` 已在用的那一組。
- 放行判斷 `_choice_line_waived` 與讀取失敗處置 `_choice_push_read_fail` 抽成一處,`_choice_push_judge` 和 `_choice_push_read` 都改呼叫它們。沒有留下兩份,也沒有跨層直呼。
- `_nodehome_render_build` 由 `_nodehome_render` 呼叫,再呼叫 `_nodehome_candidates` 與 `_nodehome_resp_ok`。這個方向跟既有的 `_nodehome_render` 到 `_nodehome_candidates` 相同。
- 這份 diff 的 git 呼叫都沒有新增,所以「每處 git diff 都帶 `--no-ext-diff`」「`_git_line`」「`_vault_rel`」這幾條家規沒有可違反的地方。
- 沒有新的 "diff" 字典鍵。

**2. 命名與錯誤處理:大致對齊,有 3 條 minor。**
- 對齊的部分:
  - 常數用 `_NODEHOME_` 前綴。
  - 事件字串用「選擇點推送前擋下:無規格(N 行)」,跟 `file: `scripts/lumos:87393`` 的格式相同。
  - 讀不到放行檔的訊息原文搬進 `_choice_push_read_fail`,沒有改字。
  - 擋下用 `_choice_bad` 回清單、提醒用 `_choice_push_unverified`,跟既有做法一致。
- 不對齊的部分見 F1 到 F3。

**3. 第二種做法:沒有 major。**
- C-18 名稱式排除是否為第二種放法,我判不是。
  - 計劃〈範圍 2〉的分工理由成立。乾節點列的範圍是「壞法的整個節點落在乾範圍裡」(`_choice_iv_cover`),而 C-18 的壞法節點就是整個呼叫。要擋住刪除,乾範圍就得蓋住整個 `setContent { … }`,連 lambda 內的畫面程式一起判乾。
  - 型錄〈乾節點規則〉新增的「分工」段、C-18 那列與 `sbr.yml` 三處一致。測試 `t_skelpush_catalog_mentions_framework_calls` 也釘住這段文字。
  - 規則內放排除條件也有先例:C-8 的「運算元有 null 字面值」、C-18 原本的 A.1.12 三種結構排除。
  - ⚠ 交編排者:`file: `configs/ast-grep/kotlin-choice/rules-arid/arid.yml:55-60`` 的 A-4 寫「整個呼叫(陳述本身也乾,SBR 不刪 delay)」。也就是說,過去「SBR 不刪某個呼叫」是靠乾節點列做到的。C-18 現在多了名稱式不刪清單,同一個效果有了兩個放的地方。型錄的分工段已寫明取捨,我不判 major。
- 印給人照抄的指令:`--code {x}`、`lumos append {first} about_code {x}` 都沒加引號。同檔 `_nodehome_render` 既有的 `--code {x}` 與 `lumos remove {stem(rel)} about_code {f}` 也沒加,所以跟鄰居一致。檔名不是 UTF-8 的情況,既有走 `_nodehome_show`,這份 diff 的新路徑進不去那條,不算違規。

### F1 建置腳本的路徑判斷是第三種寫法
severity: minor
blocking: 否
引句:「_NODEHOME_BUILD_SCRIPT_RE = re.compile(r"(?:\A|/)(?:gradlew|[^/]*\.gradle\.kts)\Z")」
file: `scripts/lumos:38753` 的 `fn.lower().endswith(".gradle.kts")`,與 `scripts/lumos:57549` 的 `name.endswith((".gradle", ".gradle.kts", ".kts"))`。
這兩處既有判斷都是「取最後一段檔名再用 endswith」。新常數改用整條路徑的正則,而且區分大小寫(38753 先轉小寫),所以 `Build.GRADLE.KTS` 在兩處會得到不同結果。多了 `gradlew` 所以不能直接重用既有的判斷,但「`.gradle.kts` 結尾」這個部分確實又寫了一遍。

### F2 候選家顯示名跟同函式其他處不一致
severity: minor
blocking: 否
引句:「short = [c.rsplit("/", 1)[-1][:-3] if c.endswith(".md") else c for c in cand]」
file: `scripts/lumos:53790` 附近,`_nodehome_render` 資料夾分組那段用 `stem(c)` 顯示完整節點路徑(例:`Systems/foo`)。
新函式的括號裡只顯示檔名,而且同一函式裡 `first` 又用 `cand[0][:-3]` 給完整路徑。同一份候選清單在同一個函式裡有兩種寫法,跟既有分組那段也不同。

### F3 `_skp_env` 複製了 `_ck_env` 的環境變數組
severity: minor
blocking: 否
引句:「e.update({"LUMOS_KT_CATALOG": str(_choice_real_cat()), "LUMOS_CHOICE_SINCE": "2000-01-01", "LUMOS_TTY": "/nonexistent-tty",」
file: `scripts/test_lumos.py:147285`,`_ck_env` 已經有 `LUMOS_KT_CATALOG`、`LUMOS_TTY`、`LUMOS_SKIP_CHOICE_INFECT` 這三個鍵。
`_ck_env` 的第一個參數 `fake` 必填而且會插進 PATH,所以新測試沒法直接用,只好另寫一份。結構上也沒對上 `_ck_repo` 或 `_choice_real` 這組既有輔助。`_skp_repo` 自己用 `tempfile.mkdtemp` 和手寫的 `g()` 建 repo,是「首推到空遠端」這個情境才需要的。

不對齊共 3 條,其中 major 0 條
