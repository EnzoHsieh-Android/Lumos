severity: minor

**1. 分層與依賴方向:對齊。**
- `_vault_rel`、`_slug_of_vault` 和 `_VAULT_SLUG_UNKNOWN` 放在 `_expected_claude_body`、`_agents_target` 旁邊(`scripts/lumos:37423-37445`),是圖譜與紀律區塊的底層小工具。呼叫端是 `cmd_init`(`:39795`)、`cmd_update`(`:38285`)、`run_doctor` Check D(`:3807`)和 `_scaffold_project`(`:38412`),方向都是上層呼叫底層。
- 沒有跨層直呼。這對函式不呼叫任何命令層函式,只做字串與 `Path` 轉換。

**2. 命名與錯誤處理:大致對齊,有兩處小偏差(F1、F2)。**
- 擋下訊息以「擋下:」開頭並寫到 stderr,跟 `scripts/lumos:1284`、`:1294`、`:5732` 一致。
- 回傳碼 2 跟鄰居 `cmd_update` 的 `_toolchain_src_ok` 失敗(`:38298` 附近)一致。`_no_vault_msg` 回 3(`:24037`)是「找不到圖譜」專用碼,這裡是「圖譜有但名字不合」,回 2 合理。
- 常數命名 `_VAULT_SLUG_UNKNOWN` 跟 `_PY_INSTALL_HINT`、`_STUB_VALUE_HINT` 這類 `_<主題>_<用途>` 的做法同型。
- doctor Check D 的 `warn(lines, head, advice)` 簽名與用法跟同段 sentinel 損壞那條 warn 一致(`:3830` 附近、`:2111`)。

**3. 第二種做法:沒有,結構上對齊。**
- 沒有自創另一套擋下訊息機制,還是 print 加 return 2。
- 訊息文字用共用常數 `_VAULT_SLUG_UNKNOWN`,init、update、doctor 三處共用,沒有複製文字。
- 圖譜路徑的拼法收斂成一對函式,跟 `_no_vault_msg` 的「別各自複製」精神一致。
- `_vault_rel` 和 `_vault_slug_of`(`:70154`)語意不同,所以不算第二套規則。

## F1 擋下訊息的 print 加 return 2 在兩個入口複製了一份
severity: minor
blocking: no
引句:「print("擋下:" + _VAULT_SLUG_UNKNOWN.format(vault=existing), file=sys.stderr)」
佐證: `scripts/lumos:38287` 與 `scripts/lumos:39797`(對照 `scripts/lumos:24037` 的 `_no_vault_msg`)
說明:
- `_no_vault_msg` 的 docstring 明講「複製貼上四份」是它要修的舊 bug,後來把整段抽成函式。
- 這份 diff 的文字已抽成常數,但 `"擋下:" + ….format(…)`、`file=sys.stderr`、`return 2` 這三件事在 `cmd_update` 與 `cmd_init` 各寫一次。
- 專案裡 print 後 return 2 逐處手寫也很普遍(`:1284`、`:1294` 等),所以只列 minor。

## F2 新函式名跟既有的 `_vault_slug_of` 幾乎同名但語意相反
severity: minor
blocking: no
引句:「別跟 _vault_slug_of 搞混:那支吃 git 樹裡的路徑字串、回的是資料夾全名」
佐證: `scripts/lumos:70154`(`_vault_slug_of`)與 `scripts/lumos:37436`(`_slug_of_vault`)
說明:
- 同一個專案裡已有「路徑 → 圖譜名」的函式。新函式是「資料夾 → 拼路徑用的 slug」,名字只差詞序。
- `_vault_rel` 也跟 `_drift_vault_rel`(`:63115`)、`_ns_vault_rel`(`:55609`)、`_arch_target_vault_rel`(`:69302`)同一個後綴樣式,但那三支是從 git 樹偵測圖譜位置,`_vault_rel` 是由 slug 拼路徑,語意不同。
- 作者已用 docstring 自我區分,但命名仍易撞,所以只列 minor。

不對齊共 2 條,其中 major 0 條
