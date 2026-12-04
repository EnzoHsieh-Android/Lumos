severity: minor

1. enforcement 在 `docs/` 讀不了的專案會噴 traceback,新加的「接上」判準呼叫沒有像 install 提示那樣包 OSError。
severity: minor
blocking: 否
引句:「        _cmd, _why = _project_wire_cmd(_enforcement_root(repo))」
file: `scripts/lumos:41783`(修後 9be80f40 為 41788)
失敗場景:`git init` 後把 `docs/` 設成 `chmod 000`,跑 `HOME=<空目錄> lumos enforcement --repo <該專案>`。各層表格和「有效防護」行都印完了,最後一步在 `_project_wire_cmd` 裡呼叫 `_vault_in`,再呼叫 `docs.iterdir()`,丟出 `PermissionError`,rc=1。`_install_project_hint` 同樣呼叫它,但有 `except OSError`,測試也釘了這一點。enforcement 這條路沒有包。
歸因:有證據的原有漏查。這個崩潰在修補範圍之前就有,不是修補造成的。
- 96297778 上跑 `lumos enforcement --repo <該專案>`:rc=0,0 個 Traceback。
- d7e02266 上同一命令:rc=1,1 個 Traceback,堆疊在 `cmd_enforcement` 呼叫 `_project_wire_cmd` 處。
- 9be80f40 上同一命令:同樣 Traceback,所以修補沒有改變它。
- 未能重現成 major:`docs/` 讀不了很少見,而且只在 active 小於 total 時才走到這一步。

## 三問

**① 原問題的修復效果有何行為證據?**
問題是 `--lumos-home` 用相對路徑時,install 子行程改在來源目錄跑,會找不到來源。我造了現場:來源是符號連結,專案在 `rel/a/b`,執行 `lumos bootstrap --lumos-home ../../src`。
- 修前 d7e02266:rc=1,印「提醒:重新安裝(install --force)失敗,回傳碼 2」。
- 修後 9be80f40:rc=0,印「✓ bootstrap 完成」。
- 跑 `-k t_bootstrap_autoinit` 與 `-k t_bootstrap_relative_home_wired`,全過。

**② 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**
- 正常路徑:`-k t_bootstrap_autoinit`(13 條)、`-k t_install_hints_init`(6 條)、`-k t_wire_cmd_edges`(9 條)全過。
- 錯誤路徑:`_install_project_hint` 的 `subprocess.run` 有 `timeout=10`。逾時時 subprocess.run 會殺掉 git,`except Exception` 回 None;Ctrl-C 時 subprocess.run 也會收掉子程序。
- 相鄰路徑:`cmd_enforcement` 這條有上面第 1 條的洞。
- bootstrap 的 install 與 `git rev-parse` 本來就沒有逾時,修補沒有改變這點。
- 只讀程式碼、沒有實跑:Ctrl-C 與逾時對 bootstrap 孫程序的清理沒實測。

**③ 新發現的同一案例,修前、修後各是什麼結果?**
見第 1 條。96297778 正常,d7e02266 與 9be80f40 同樣崩潰。其餘案例我沒有發現新問題。

## 資源鏡頭

- **子程序清理**:`_install_project_hint` 的 git 有 timeout=10,逾時會被收掉。`cmd_bootstrap` 的 install 子行程與 `git rev-parse` 沒有逾時,是原有行為,修補沒有改變。
  - 測試輔助 `_bootstrap_run` 的 timeout=120 只殺直接的 bootstrap。孫程序 install 在逾時時理論上可能殘留,但我沒有重現,不列為 finding。
  - 測完用 `ps` 查過,沒有殘留的 lumos install 程序。
- **`Path.resolve()`**:對不存在的路徑是非嚴格模式,只 lstat 逐層。實測 1000 次 `/nonexistent/a/b/../c` 共 7ms。網路磁碟上的實際卡頓未測。
- **bootstrap 多出的 `_project_wire_cmd`**:每次呼叫約 0.15ms。`docs/` 下有 20000 個子目錄時約 0.25 秒(`_install_project_hint` 整支約 0.02 秒)。一次 bootstrap 最多多算兩次,可忽略。
- **新測試的時間**:`t_bootstrap_relative_home_wired_judgment_and_odd_names` 實測 6.0 秒,起三次 bootstrap,每次約 2 秒。對照 `-k` 只跑單一小測試的整體基線約 2.1 秒。

## manifest 與圖譜

- **manifest**:`lumos lint-new` 與 ruff 類別我沒另外跑,也沒發現新增告警的跡象;對照結果以你方機械閘為準。
- **圖譜**:固定席節點 `lumos-cli-lifecycle`、`codex-harness`、`lumos-cli-read`、`測試假綠形態`、`bound-tests-gate`、`guard-kill`、`design-loop` 等,我沒逐條對照內容。diff 沒有碰這些節點合約的行為,我也沒看到違反它們的地方。
- **備援段**:不必答。
- **殘留段**:列名的節點,我沒有逐條讀。

## 未驗範圍

- 沒跑全套測試,只跑了上面幾個 `-k` 關鍵字。
- 沒驗網路磁碟上 `Path.resolve()` 與 git 的實際延遲。
- 沒驗 bootstrap 子行程在 Ctrl-C 時的行為。
- 沒驗圖譜筆記手冊那包(`r4-docs.patch`)。
- 沒有保證整體無回歸。

總結:最高等級 minor
