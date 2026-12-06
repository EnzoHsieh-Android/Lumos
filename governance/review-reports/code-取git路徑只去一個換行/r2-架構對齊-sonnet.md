severity: minor

這次沒有 major。我沒有找到「第二種做法」或跨層直呼,只有 1 條 minor。

**A1**
severity: minor
blocking: 否
引句:「idx_ns = _os.stat(_os.path.join(top, _os.fsdecode(gp.removesuffix(b"\n")))).st_mtime_ns if gp else None」
對照的鄰居:file: `scripts/hooks/claude/check-graph-sync.py:369`
- `_wt_changed_nofilter` 是 `scripts/lumos` 與 `check-graph-sync.py` 之間逐字相同的複本,有 `t_lwt_r3_nofilter_verbatim` 守著。
- 這個函式的第 369、370 行去尾用 `t[:-1] if t.endswith(b"\n") else t` 的切片寫法。
- 第 430 行這次改成 `removesuffix(b"\n")`,同一個函式裡出現兩種寫法。
- 兩種寫法語意相同,兩份複本也改得一致,所以只是同檔寫法不統一,不是結構問題。
- 歸因:有證據的修復回歸不成立,歸為未判定。這是 r1 之前的改動,r2 的修補只動了 `test_lumos.py`、`Issues/` 與 `Systems/` 的筆記。

**修復效果的證據**
- **G1,stderr 整形不誤報(repair)。**
  - claim:守衛 `_git_path_strip_sites` 不把 stderr 整形當成 git 路徑去尾。
  - input:`probe.stderr.strip()[:120]`(綁名字),以及 `run([... "--show-toplevel"]).stderr.strip()`(直接接)。
  - expected:都不點到。
  - case_source:`t_git_path_strip_guard_cases` 的兩個 stderr 放行案例。
  - before:在 `c551ee01` 的臨時 clone 裡抽出守衛函式跑,兩案都被誤點到(`['src:4: probe.stderr.strip()']` 與 `['src:2: run([...]).stderr.strip()']`)。
  - after:在 `511b8c08` 抽出同一組函式跑,兩案都是 `[]`。
  - attribution:有證據的修復有效。
- **G1,原有點到案例照樣成立(preserve)。**
  - 我跑了 `-k git_path_strip_guard_cases`,結果是 21 passed、0 failed。
  - 單引號、splitlines、split、隔 20 行、掛鉤形狀、`--git-common-dir`、`--show-prefix`、`--git-path`、元組解包、模組層都在這個案例裡。
  - 這條只有修後的 after 證據,修前的 preserve 案例我沒有逐項重跑,所以不能證明修前同樣點到。
  - 守衛對 `scripts/lumos` 與 `scripts/hooks/claude/*.py` 真檔的 0 筆,由 `t_git_toplevel_keeps_dir_name_trailing_newline` 守著。這個測試在 `-k keeps_dir_name_trailing_newline` 的 17 支裡全過。
- **G2,改檔前推播的共同目錄(repair)。**
  - `t_impact_hook_sibling_worktree_common_dir_keeps_trailing_newline` 在 after 是 4 passed、0 failed。
  - 同一個裸庫的另一個 worktree 仍認得,名字只差結尾換行的另一個裸庫回 `None`。
  - `impact-hook.py` 的 `removesuffix` 修補在 r2 之前就已存在,r2 只補了測試。
  - 修前版本的這支測試不存在,所以「修前紅」沒有同一案例可比,**未判定**,不能只憑修後通過就說修復有效。
- **preserve 的四支掛鉤取根。**
  - `t_hooks_git_root_keeps_dir_name_trailing_newline` 在 after 通過。
  - 修前的同案例沒有跑,未判定。
- **筆記核對。**
  - `Issues/取git路徑去尾寫法剩餘不一致.md` 第 47 到 49 行寫的與程式一致:守衛拆成 `_gp_` 小函式、納入 `scripts/hooks/claude` 全部 .py。
  - 同一篇第 49 行已明寫守衛看不到 `bypass-ask-hook.py` 的 `_git_out`(第 644 行 `r.stdout.strip()`)。這是已揭露的缺口,不當成新發現。
  - 新開的 `Issues/取git路徑文字模式吃掉CR.md` 是另一個根因(文字模式),已排 `REVISIT:2027-03-31`。

**三問**
1. **分層與依賴方向:對齊。**
   - 五支掛鉤各自手寫 `removesuffix("\n")` 並註明對照 `_git_line`。
   - 這跟既有做法一致:`_hookshared.py:12-16` 寫明可信來源與逾時預算在每支鉤子裡是逐字複本。
   - `check-graph-sync.py` 的 `_wt_changed_nofilter` 也是已登記的手寫複本。
   - `_hookevent.py` 雖然多數掛鉤都匯入,但每次都包在 try 裡、失敗放行,例如 `ci-status-hook.py:277-280`、`impact-hook.py:851-852`。
   - 取根在核心路徑上,放進 `_hookevent` 會讓「匯入失敗」變成「取根失敗」。`_hookshared.py` 只被 `check-graph-sync` 和 `stop-lint-hook` 硬匯入,另外三支沒有。
   - 所以我判定沒有「已有共用處卻另寫」。注釋寫「匯入不到」說得比實況略緊,但不構成不一致。
   - `scripts/lumos` 只改走 `_git_line`,沒有跨層直呼。
2. **命名與錯誤處理:對齊(僅 A1 一條 minor)。**
   - 錯誤退路沿用各函式原本的 `or None` 與 `if returncode == 0 else ""`。
   - 測試檔用函式內 `import ast as _ast`,跟既有守衛一致(`test_lumos.py:1184`、`9885`、`15655`、`17514`、`29710`、`30116` 等)。
   - 輔助函式用 `_gp_` 開頭,在檔裡是新前綴,但沒有衝突,只是新增。
3. **第二種做法:沒有 major。**
   - `scripts/lumos` 裡其餘 `rev-parse` 取路徑處(27839、36933、37037、37104、39753、53832、59203、60050、60869、67904、71429、71507、75561、76301、76331、76380、76700、89748、45328、45329)都已走 `_git_line` 或沒有 strip。
   - 我沒找到新舊兩套並存。
   - 新守衛是既有 `--show-toplevel` 字面掃描(`test_lumos.py:15655` 一帶)的擴充,沒有另起一套。
   - 唯一旁路是 `bypass-ask-hook.py:644` 的 `_git_out`,筆記已揭露,沒有新增。

**未驗範圍:**
- 修前與修後的 G2 同案例對照。
- 我用 `-k` 跑了 3 組測試子集,沒有跑全套。

不對齊共 1 條,其中 major 0 條

臨時目錄 `/tmp/lumos-seat-work/code-取git路徑只去一個換行/架構對齊-sonnet` 已刪。
