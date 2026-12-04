severity: minor

1. 新判準把「有圖譜但缺工具檔」的專案導去 `lumos init --force`,而 init 會不出聲地把專案自己的 `core.hooksPath`(例:`.husky`)改成 `scripts/hooks`。pre-commit 與 lefthook 遇到這種情況是拒絕安裝或要求明確強制。
severity: minor
blocking: 否
引句:「return ("lumos init --force", "、".join(lack)) if lack else (None, "")」
file: `scripts/lumos:36540`(`_project_wire_cmd` 末行;`_set_hooks_path` 在 `scripts/lumos:39098`)
來源:https://sources.debian.org/src/pre-commit/3.0.4-1/pre_commit/commands/install_uninstall.py 、 https://github.com/browseros-ai/BrowserOS/pull/2074 、 https://lefthook.dev/usage/commands/install/
失敗場景:專案用 husky,已設 `core.hooksPath=.husky`,並有 `docs/<名>-knowledge` 圖譜但沒有 `scripts/lumos`。照提示跑 `lumos init --force`,`_vendor_toolchain` 會呼叫 `_set_hooks_path`,它無條件執行 `git config core.hooksPath scripts/hooks`。
最小重現:我在沙箱 clone 的 9be80f404 上,對一個已設 `core.hooksPath .husky` 的 repo 呼叫 `_set_hooks_path`,印出「✓ hooks:core.hooksPath 已設」,再讀設定得到 `scripts/hooks`。原本的 `.husky` 掛鉤從此不再執行,也沒有任何警告或備份。
降級理由:`_set_hooks_path` 是這份 diff 之前就有的行為。diff 的 Issue 筆記已自己寫明「專案自己設了別的 `core.hooksPath`(例 `.husky`)時,init 會不出聲地蓋掉它」。diff 只是把更多使用者導向這條路。同類掛鉤工具的慣例不是不碰,pre-commit 與 lefthook 會拒絕,husky 自己則會覆寫。另外在單人工具的威脅模型下影響有限,所以不升 major。

逐項對照

1. 「下一步指令」寫法
   - 查了:clig.dev 與 CLI 風格指南(PatternFly、Salesforce)的錯誤訊息寫法。
   - 做法:錯誤訊息要說發生什麼、為什麼、怎麼修;工作流程型工具要建議下一個指令。
   - 來源:https://clig.dev/ 、 https://www.patternfly.org/content-design/writing-guides/cli-handbook/writing-guidelines
   - 對照:一樣。diff 的提示是「缺什麼(why)+ 獨立一行指令」。唯一要留意的是上面那條 finding,即建議的指令有副作用。

2. 終端控制字元注入(CWE-150)與輸出消毒
   - 查了:CWE-150。
   - 做法:印到終端前,對不可信輸入的脫逸、控制序列做中和,以允許清單或跳脫處理。
   - 來源:https://cwe.mitre.org/data/definitions/150.html
   - 對照:一樣,且我實測 `_kill_esc(hidden=True, wide=True)` 擋得住。ESC+CSI、C1 的 0x9b、OSC+BEL、DEL、CR/LF、雙向覆寫(U+202E、U+2066、U+061C)、U+2028、零寬字元、tag 字元(U+E0041)、BOM 全部變成 `\uXXXX` 或 `\UXXXXXXXX` 文字。bootstrap 與 install 提示裡 repo 可控的字(根路徑、`vault.name`)都有過濾。`replaced` 與 `healed` 印的是固定清單裡的相對路徑,不是 repo 可控的字。

3. `Path.resolve()` 與 `os.path.abspath` 的差別
   - 查了:Python 文件與 bugs.python.org 的討論。
   - 做法:`resolve()` 約等於 `realpath`,會跟隨捷徑,並先解 `..`;`abspath` 只做字面正規化,所以 `/a/b/../c` 在 `/a/b` 是捷徑時會算錯。非 strict 模式下,不存在的路徑不會報錯。
   - 來源:https://discuss.python.org/t/pathlib-absolute-vs-resolve/2573 、 https://mail.python.org/pipermail/python-checkins/2021-January/168904.html
   - 對照:一樣。diff 選 `resolve()` 的理由(`..` 要照實體路徑解)與文件相符。副作用是 `LUMOS_HOME` 若指到捷徑,會改存目標路徑,屬做法不同,不會做錯。`cwd=str(home)` 對已 resolve 的絕對路徑沒問題。

4. `subprocess` 的 `cwd`
   - 做法:`cwd` 會改變子行程的相對路徑基準。
   - 對照:一樣。diff 把 `home` 轉成絕對路徑後才設 `cwd=str(home)`,沒有基準錯位的問題。clone 的 `home` 在 step 1 就已存在或建好,所以 `cwd` 不會指到不存在的目錄。

5. `git rev-parse --show-toplevel` 的輸出格式
   - 查了:git-rev-parse 官方文件。
   - 做法:文件只寫「顯示頂層目錄的絕對路徑」。實際輸出是路徑加一個 LF,Windows 上用正斜線。
   - 來源:https://git-scm.com/docs/git-rev-parse
   - 對照:一樣,而且更準。`.rstrip("\n")` 只去掉結尾換行,不會吃掉合法的結尾空白;`text=True` 的萬用換行已處理 CRLF。

6. `core.hooksPath` 與既有設定
   - 查了:pre-commit、prek、lefthook、husky。
   - 做法:pre-commit 與 prek 在 `core.hooksPath` 有值時直接拒絕(「Cowardly refusing」)。lefthook 預設不覆蓋,要加 `-f` / `--force` 才強制(這個 `-f` 說法來自 BrowserOS PR 的描述,我沒有查到 lefthook 官方頁面的對應文字,所以只當佐證)。husky 的 prepare 腳本會自己設定 `core.hooksPath`。
   - 來源:見上方 finding 1 的三個網址。
   - 對照:不一樣,見 finding 1。diff 的「蓋掉專案原本的同名 hook 檔並印出來」這一步是先寫入再告知,沒有備份也沒有確認,屬同一類做法差異,不另列。

7. Gradle Kotlin DSL 命名
   - 查了:Gradle 官方文件的 precompiled script plugins。
   - 做法:外掛 ID 取自檔名去掉 `.gradle.kts`;這些腳本放在 `buildSrc` 或 `build-logic` 的 `src/main/kotlin`;`build.gradle.kts` 與 `settings.gradle.kts` 是建置設定。
   - 來源:https://docs.gradle.org/current/userguide/implementing_gradle_plugins_precompiled.html 、 https://docs.gradle.org/current/userguide/kotlin_dsl.html
   - 對照:一樣。`fn.lower().endswith(".gradle.kts")` 涵蓋 settings、build 與 precompiled script plugin,這些都是建置邏輯,不含測試。一般 `.kts` 腳本照算,符合預期。

8. lint 工具沒有設定時的退出碼
   - 查了:ESLint 的「couldn't find a configuration file」行為。
   - 做法:ESLint 沒設定時印初始化指引並以非零結束,但版本差異大,我沒有查到文件明說是哪個碼,結論不確定。ruff 沒設定時用預設規則執行,退出碼 0 代表檢查過;pre-commit 沒有檔案可查時顯示 Skipped 並退出 0。
   - 來源:https://eslint.org/docs/v9.x/use/command-line-interface 、 https://eslint.org/docs/head/use/troubleshooting/couldnt-find-the-config
   - 對照:做法不同,但不會做錯。這個專案把「沒宣告工具」定成刻意不查、退出碼 0,與 pre-commit 的 Skipped 慣例相近,和 ESLint 的報錯不同。diff 補印 `_LINT_NEW_CLI_NO_CONFIG` 明講 0 不等於查過且乾淨,補掉了 exit 0 最容易被誤讀的缺口,所以不列 finding。

9. 技術棧計數與「範本空殼」提醒
   - 對照:這兩項(`_stack_ext_counts` 跳過 `*.gradle.kts`、`_nodehome_is_skeleton`)是專案內部判準,沒有對應的公開規格,不納入世界對照。

總結:最高等級 minor

我已用 `rm -rf /tmp/lumos-seat-work/code-新專案接入修補/世界-sonnet` 刪掉自己的那一層暫存目錄,沒動上層。
