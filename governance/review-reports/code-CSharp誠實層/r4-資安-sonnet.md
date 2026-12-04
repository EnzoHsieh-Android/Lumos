severity: clean

這輪修補我找不到可利用的洞。三類各一句結論,最後附看過的檔。

## 逐類結論

**①提示注入:已看,無。**
- 沒看提醒行只含數字和副檔名。副檔名經 `_kill_esc` 跳脫並截到 12 字,字數有上限。
- test-guard 逐行列檔名:每個檔名經 `_kill_esc`,控制字元、換行、雙向覆寫(Cc/Cf/Zl/Zp/Cs)都會變成 `\uXXXX`。檔名是 `git diff --numstat -z` 讀來的,不靠引號還原,所以含換行或空白的檔名也無法偽造出另一行。
- `--json` 的 `unseen.files[].path` 由 JSON 序列化跳脫。
- 掛鉤轉印的只有含「提醒」等字的行,且 `_cl_say_unseen` 不印檔名,所以檔名進不了轉印路徑。
- 沒有新的自由文字進派工詞、hook 附加段或指令。

**②讀寫與執行越界:已看,無。**
- 新程式只讀 `.lumos/config.json`,路徑固定在 repo 內,不寫任何檔、不寫治理帳。
- `load_platforms(cfg=…)` 只算設定,不執行東西。stderr 提醒被收起來,`_PLATFORM_ROOT_WARNED` 有還原。
- git 呼叫全是列表參數,沒有 `shell=True` 或字串插值。`--diff` 範圍先過 `_lens_range_ok`(恰好一個 `..`、不以 `-` 開頭),test-guard 和碼審用的是解出來的 sha。
- 掛鉤:`_cl_ok_forward_re` 是字面常數,在任何條件分支之前定義(`set -u` 下每條路徑都有值),以 `grep -E "$_cl_ok_forward_re"` 使用,樣式不以 `-` 開頭。
- patch 裡新增的內容沒有新的密鑰、信箱或可覆蓋的下載來源。唯一出現的網址是計劃筆記〈依據來源〉表裡的參考文獻連結。

**③非刻意一步繞過守衛:已看,無。**
- 新參數 `deadline` 一律選填、預設 `None`。我逐一核對了 `_json_at_ref`、`_lumos_config_at_ref`、`_lens_trusted_ref`、`_trusted_decl_ref`、`_mainline_ref`、`_vendored_state`、`_vendored_skip`、`_vendored_range_states`、`_choice_skip_dirs_at`、`_lens_full_sha`、`_sc_changed_files`。
  - 沒傳 `deadline` 的呼叫端行為不變:`_git_timeout(None)` 是 20 秒上限,`_sc_numstat` 在 `deadline` 為 `None` 時 `timeout=None`,與原本不設逾時一致。
  - 新增的 `_lens_git_dl` 在 `deadline` 為 `None` 時等同 `_lens_git`。
- 工作目錄裡替換 `_lens_full_sha`、`_vendored_state` 的測試假函式都已改成收 `**_k`,沒有漏改。我只核對了這兩個函式的測試替身,其餘在 `scripts/test_lumos.py` 裡沒搜到對應替身。
- 沒看提醒只提醒、不改 rc。逾時、例外、git 讀不到都印「算不出來」一行,不會回空,所以沒有新增靜默繞過。
- `_tg_rb_entry` 把 `.kt/.java` 改成 `_TG_SRC_EXTS`,`endswith(tuple)` 語意相同,內嵌測試檔路徑的 `..`、反斜線、控制字元檢查原樣保留。
- `.lumos/config.json` 讀的是工作目錄版本,不是被推送版本。這只影響提醒要不要出現,不影響任何會擋下的守衛,不算洞。

## 看過的檔(r4-snapshot.patch 裡的 15 支)
- `docs/lumos-toolchain-knowledge/Projects/CSharp後端平移總路線_計劃.md`
- `docs/lumos-toolchain-knowledge/Projects/CSharp誠實層_沒檢查要講_計劃.md`
- `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md`
- `docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md`
- `docs/lumos-toolchain-knowledge/Systems/pitfalls-lint-adapter.md`
- `docs/lumos-toolchain-knowledge/Systems/test-guard.md`
- `docs/lumos-toolchain-knowledge/Systems/規格閘.md`
- `governance/anchor-baseline.json`
- `scripts/hooks/pre-push`
- `scripts/lumos`
- `scripts/test_lumos.py`(測試部分用 grep 掃過與子程序、環境變數、刪檔相關的行,沒有逐行細讀)
- `skills/lumos-code-loop/SKILL.md`
- `skills/lumos-project-notes/commands/06-代碼審與推送.md`
- `skills/lumos-project-notes/commands/test-quality-standard.md`

文件類 patch 我只讀了片段並用 grep 掃密鑰與網址,沒有逐行細讀。

總結:最高 clean,共 0 條,blocking 0 條

臨時目錄:這次沒有建 `/tmp/lumos-seat-work/code-CSharp誠實層/資安-sonnet`,所以沒有東西要刪。
