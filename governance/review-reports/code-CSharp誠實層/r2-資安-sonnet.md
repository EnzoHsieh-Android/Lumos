severity: clean

這份 diff 我沒找到能被利用的洞。三類各自的結論如下。

**① 提示注入:已看,無可報的洞**
- 新增的檔名逐行輸出只出現在 `cmd_test_guard` 的文字模式,走 `_unseen_guard_lines`,每個檔名先經 `_kill_esc`。我讀了 `_kill_esc` 本體(file: `scripts/lumos:27813`),它把控制字元、換行、雙向覆寫、零寬字元換成可見的 `\uXXXX`,所以檔名不能換行偽造一行「修法」或「提醒:」。
- `--json` 路徑走 `json.dumps`,自動跳脫。
- 放行小結與 `choice-points` 的提醒行只含計數和副檔名。副檔名要先通過 `ext in decl`(來自測試平台宣告),再經 `_kill_esc(...)[:12]`,所以自由文字進不了這兩處。
- 已知的殘餘:一般可見的中文檔名(例如檔名本身寫一句指令)會原樣印給 AI 看。本 repo 的威脅模型是單人使用,外來文字回顯放行,所以只記一句,不算發現。

**② 讀寫與執行越界:已看,無**
- `_unseen_decl_cfg` 只讀 `<rr>/.lumos/config.json`,不寫檔,不跟捷徑,沒有新的 shell 插值。
- 新的 git 呼叫(`_sc_numstat`)用參數陣列,沒有 `shell=True`。
- 我另外用關鍵字搜過 diff:新增行沒有密鑰、信箱,也沒有新的下載網址。唯一的 URL 在計劃筆記與 skill 說明文字裡,是參考文獻連結,不是可執行的來源。
- `pre-push` 的 `_cl_ok_forward_re` 是腳本內部賦值,不從環境讀入,所以 shell 裡殘留的同名環境變數蓋不掉它。這個賦值排在 path-clean 區段之後、`set -u` 之下。轉印時 `grep -E "$_cl_ok_forward_re"` 有加引號,不會被切詞。

**③ 非刻意一步繞過守衛:已看,無**
- 沒看的檔提醒不改 rc、不寫治理帳。`_codeloop_unseen_step` 整段用 `try/except Exception` 包住。
- `CodeloopKg.fin` 的收尾掛勾只在放行時呼叫一次,擋下時不叫,所以不會削弱任何既有擋下。
- `merge-base == HEAD` 的放行路徑把 `kg.on_ok = None`,避免對 `None` 範圍誤算。
- 唯一沒被 `except` 接住的是 Ctrl-C,它只會中斷這個純提醒步驟,不會讓任何守衛被走過去。
- `LUMOS_SKIP_*` 或 `PYTHONPATH` 殘留對這份新增程式沒有新的影響面。

看過的檔(r2-snapshot.patch 內全部 14 支):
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
- `scripts/test_lumos.py`
- `skills/lumos-code-loop/SKILL.md`
- `skills/lumos-project-notes/commands/06-代碼審與推送.md`
- `skills/lumos-project-notes/commands/test-quality-standard.md`

其中程式部分(`scripts/hooks/pre-push`、`scripts/lumos`)我逐行讀完。其餘文件與測試檔我只對密鑰、信箱、網址、`eval`/`curl`/`shell=True` 等樣式做了關鍵字掃描,沒有逐行讀完。

總結:最高 clean,共 0 條,blocking 0 條
