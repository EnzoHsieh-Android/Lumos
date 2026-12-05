severity: clean

鎖檔 `/Users/enzo/.cache/lumos/dispatch-lens/d9dc5480eef66157b43d7607ed5c404430d3bb56d33ca5b95c33d3ec40253cc1.json.warming` 不存在,沒有要處理的鎖,照派工詞審查。

臨時目錄 `/tmp/lumos-seat-work/code-規格閘四個卡點修補/資安-sonnet` 已建立,實驗只用到它,沒有產生需要清的東西。

## 已看,無發現

① 提示注入:已看,無。
- 新增的輸出會把使用者給的節點名、`--code`、`--responsibility` 放進印給 AI 或人貼的重下指令。
- 每個值都先過 `_sh_quote`(底層是 `shlex.quote`),換行、引號、空白、`$()` 都會被單引號包住。
- 值寫成 `--旗標=值`,開頭是 `-` 的值不會被當成另一個旗標。
- 治理事件 note 放的是條款 id,最多截 300 字。
- 新增的說明文字都是固定常數,沒有筆記內容、分支名、帳本欄位或席報告被拼進派工詞或 hook 附加段。

② 讀寫與執行越界:已看,無。
- `_about_code_path_kind` 的路徑檢查沒變:先 `resolve()` 再比對 repo 根,仍會擋絕對路徑、`../`、圖譜資料夾內的筆記,以及大小寫與磁碟不符的檔名。
- 這次只是把理由代碼多回傳一個值,擋不擋的判定沒動。
- `_append_about_code_value` 與 `_cmd_new_code_blocked` 只印字,不寫檔、不跑子程序、不讀環境變數。
- `_gate_event_or_warn` 寫的是既有的治理帳,路徑來自 `_vault_repo_root`,失敗只警告、不改判定。
- patch 裡沒有新的下載來源、安裝腳本、hook 執行路徑,也沒有密鑰或信箱。
- 測試檔和範本裡沒有 `shell=True`、`os.system`、新的環境變數讀取。唯一的 `rm -rf` 是派工單範本裡的字面路徑文字,不是被執行的程式。

③ 非刻意、一步就能繞過的守衛:已看,無。
- `new` 改成先收齊所有 `--code` 的理由,有任何一支被擋就 `return 2`,沒建檔。這比原本只講第一支更嚴,不會因為其中一支是「找不到」就放過。
- `append` 的 `about_code` 檢查擋下時仍回 rc2、檔案沒動。多印的先規格後登記說明只在「找不到」且節點是 system 時出現,不影響判定。
- 規格閘的 `_STUB_VALUE_HINT` 只是文字。擋下時新增的 `_gate_event_or_warn(..., hard=True)` 是記帳,回傳值沒被拿來決定放行。
- 要走過去得刻意改環境或改帳本,屬系統天花板,不報。
- 一個沒有攻擊路徑的小觀察:錯誤訊息裡的 `{v}`(使用者給的 `--code` 原樣)沒過 `_esc_clean`,控制字元會直接印到使用者自己的終端。輸入者就是本人,也沒有跨信任邊界,這是舊有寫法,不構成發現。

引句:「redo = ["lumos", "new", ntype, name] + [f"--code={c}" for c in code if c not in gone]」

## 這份 patch 改到的檔
- `docs/lumos-toolchain-knowledge/Issues/先寫規格時建不了管將新增檔的系統節點.md`:筆記,文字。
- `docs/lumos-toolchain-knowledge/Issues/規格閘先紅證據的補跑說明太繞.md`:筆記,文字。
- `docs/lumos-toolchain-knowledge/Issues/規格閘判不到演算法密集的計劃.md`:筆記,文字。
- `docs/lumos-toolchain-knowledge/Issues/風險低的計劃不收預期值表簽核.md`:筆記,文字。
- `docs/lumos-toolchain-knowledge/Projects/規格閘四個卡點修補_計劃.md`:計劃筆記,文字。
- `docs/lumos-toolchain-knowledge/Systems/design-loop.md`:筆記,文字。
- `docs/lumos-toolchain-knowledge/Systems/lumos-cli-write.md`:筆記,文字。
- `docs/lumos-toolchain-knowledge/Systems/每輪修補差異派工.md`:筆記,文字。
- `docs/lumos-toolchain-knowledge/Systems/規格閘.md`:筆記,文字。
- `scripts/lumos`:主程式。已逐行看過 `_about_code_path` 一組、`_append_about_code_value`、`_cmd_new_code_blocked`、`cmd_new`、`_spec_gate_low_not_red`、`_spec_gate_push_one`。
- `scripts/test_lumos.py`:新增測試,沒有 shell 插值或外部輸入。
- `skills/lumos-design-loop/SKILL.md`:手冊文字。
- `skills/lumos-design-loop/templates.md`:派工範本文字。

最嚴重 severity:clean;blocking 共 0 條
