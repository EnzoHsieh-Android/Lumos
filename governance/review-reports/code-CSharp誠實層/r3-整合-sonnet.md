severity: minor

三問先答。①原問題的修復效果:跑了子集測試,四支相關測試全綠(`t_honest_test_guard_names_unseen_cs`、`t_honest_tg_rb_entry_reads_src_exts`、`t_honest_code_loop_ok_names_unseen`、`t_honest_unseen_step_edges`),`t_tq_guard_cli_contract` 99 條全綠。我在修後版本的獨立複本上做了兩個破壞,各翻紅一次:
- 拿掉 `_codeloop_unseen_step` 的 `if on_ml: return None`,`t_honest_unseen_step_edges` 的 S3 頂端在主線案例翻紅,輸出「提醒:沒看的檔算不出來(git 讀不到)」。
- 讓 `_unseen_choice_cell` 不讀 `skip_dirs`,skip_dirs 案例翻紅,`app/src/gen/A.cs` 混進選擇點那格。

另外「剛好 20 支不印『另 N 支』」的測試經讀碼比對有效:`len(fs) > _UNSEEN_LIST_MAX` 若改成 `>=` 就會印「另 0 支」。

②修補處的正常、錯誤與相鄰路徑:
- `_git_timeout` 對 `deadline=None` 回 20(cap),`_sc_numstat` 仍保留 `None` 不設逾時,既有兩個呼叫端不變。
- `_unseen_choice_lines(res)` 的唯一呼叫端是 `scripts/lumos:81772`,已同步,全 repo 沒有其他讀者。
- `disarm_unseen` 與 `arm_unseen` 成對,`on_ok = None` 只剩類別內部兩處。
- `_TG_LIMITS` 13 條字串逐字落在 `skills/lumos-project-notes/commands/test-quality-standard.md:39` 那行「抓不到」裡,逐字一致。
- 計劃〈合約候選〉第 3 條與〈範圍〉1 的說法跟程式相符:選擇點讀 `_KT_SIT_EXTS`、作弊比對讀 `_TG_SRC_EXTS`,新增告警閘走 `_unseen_lint_seen`。

③同一案例修前修後:
- 頂端已在主線且帶明確範圍:修前會落到「git 讀不到」那行(上面的破壞即等同修前行為),修後不印。
- 內嵌路徑換 `.cs`:修前 `_tg_rb_entry` 寫死 `(".kt", ".java")`,修後讀常數,新測試的「前置」與「換常數」兩條分別覆蓋。

未驗範圍:沒有跑 pre-push 全套與 CI,也沒有讀 r1、r2 的檔。

1. 預期值表沒有同步這輪新增的三個案例
severity: minor
blocking: 否
引句:「分支頂端已在主線、帶明確範圍:不印沒看提醒行也不印算不出來(代碼審 r2 正確性席)」
佐證 file: `docs/lumos-toolchain-knowledge/Projects/CSharp誠實層_沒檢查要講_計劃.md:132`
具體失敗場景:這輪補了三個測試案例:頂端已在主線、`choice.skip_dirs` 排除、test-guard 剛好 20 支。〈預期值表〉沒有對應的列。表裡現有 S3「主線本身」那列只寫「merge-base 就是 HEAD」,不涵蓋「帶範圍、頂端在主線」。
我在 `git show 40a011ec:...` 的該節逐列看過,表內也沒有「剛好 20 支」和「skip_dirs」。三個月後接手的人拿表當全部預期,會漏掉這三條。
歸因:有證據的修復回歸(這輪新增案例未同步表;兩版查證:修前 `git show dc25635b:<計劃>` 與修後都沒有這三列)

2. `_tg_rb_entry` 改讀常數後,錯誤訊息與 docstring 仍寫死「.kt 或 .java」
severity: minor
blocking: 否
引句:「_tg_rb_entry 改讀 _TG_SRC_EXTS」
佐證 file: `scripts/lumos:58062`、`scripts/lumos:58052`
具體失敗場景:合約第 3 條規定常數日後會改成含 `.cs`。到那天 `.cs` 路徑通過檢查,但遇到別的副檔名(例如 `.py`)時,訊息仍說「要 repo 相對的 .kt 或 .java」,對使用者是錯的。常數沒改時行為正確,只是訊息沒跟著常數走。重現:`m._TG_SRC_EXTS=(".kt",".java",".cs")` 後呼叫 `_tg_rb_entry` 傳 `.py` 路徑,訊息仍只提 `.kt`、`.java`。
歸因:有證據的修復回歸(這輪才改成讀常數;修前整行寫死,訊息與判斷一致,修後判斷動態、訊息靜態)

總結:最高 minor,共 2 條,blocking 0 條
