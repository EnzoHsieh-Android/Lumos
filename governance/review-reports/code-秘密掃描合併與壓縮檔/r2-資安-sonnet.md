severity: minor

## F1 壓縮檔檔名截短漏掉 gz、xz 這條路:超長名字仍整段進放行指令
severity: minor
blocking: 否
引句:「self._store(f"{label}!{_bare(base)}", label, _bare(base), depth, lambda sink: self._stream(fh, kind, sink))」
依據: repro: `python3.14 -B exp2.py`。腳本組一個 tar,裡面是 40,000 字名字的 `.gz` 和 40,000 字名字的一般檔,分別用修前(c43307b1f)與修後的 `unpack` 打開,印出每個項目名字的長度。
```
old [80010, 40006]
new [40775, 774]
```

攻擊路徑:
- **誰**:任何能放一支 tar 進這個倉庫的來源,例如照常操作的 AI 收進來的外部壓縮包。
- **從哪**:提交那支 tar,再推送。
- **送什麼**:裡面放一個名字很長、結尾是 `.gz` 或 `.xz` 的項目,文字可由外部控制。pax 格式的名字上限約 1 MiB。
- **拿到什麼**:`NAME_SHOW=1000` 的上限被繞過。內層打不開或命中時,`_lint_waive_cmd` 的 `--file` 不截短,幾萬到上百萬字的外來文字會整行印給 AI 看。

原因:`_inner` 只截短了組給 `label` 的那一段。`_store` 往下遞迴時,傳的是原始的 `rel`(`rel.rsplit("/", 1)[-1]`)。`open` 的 gz/xz 分支再用 `_bare(base)` 把原始長名接回去。

換行與控制字元仍由 `_lint_waive_part` 和 `shlex.quote` 擋住,所以只是灌版面和注入面,跳不出引號。`命中` 那一行由 `_out_clean(…, 300)` 截短,不受影響。

建議:`_bare(base)` 進名字前也過 `_shown`。

歸因:有證據的原有漏查。修補第 10 項只收住了一般項目,gz/xz 那條在修前、修後都沒截短。查證指令與兩版結果見上面的 repro(修前 80010,修後 40775)。

## 逐類結論
- **① 提示注入**:除 F1 外沒有發現。壓縮檔內檔名、`blind` 與略過清單都經 `_out_clean`。放行指令先消毒、再做殼層引號。打不開的原因句只有固定字串與例外型別名。
- **② 讀寫與執行越界**:
  - 壓縮檔裡的名字不會落到檔案系統;寫進一次性倉庫的路徑經 `tree_path` 整理。
  - `GIT_` 變數仍全部拿掉。工具拿回使用者的 `HOME` 與 `XDG_CONFIG_HOME` 後,它叫的 git 仍被 `GIT_CONFIG_GLOBAL=/dev/null`、`GIT_CONFIG_NOSYSTEM`、box 的 `attributesFile=/dev/null` 擋住。
  - 工具的工作目錄仍是暫存空資料夾,repo 裡的版本管理器設定影響不到。repo 內的 `gitleaks` 仍由 `_lint_wt_resolve_tool` 拒絕。
  - git 2.32 以前不認 `GIT_CONFIG_GLOBAL`,會改讀家目錄設定。這版本太舊,我沒有實測,不列發現。
  - `_read_links` 只讀 git 物件,不跟著符號連結走到檔案系統。
- **③ 非刻意繞過守衛**:沒有發現。
  - `t.members = []` 邊走邊清不會漏項目:實測 PAX、GNU、USTAR 各 50 個檔全數列出,含 GNU 長名。
  - 5 MiB 的正常 tar 不會被 1 MiB 的標頭上限誤判。
  - `is_archive` 改成回傳種類後,分派與偵測用同一張表。
  - 主機錯誤改成往外丟,結果是「沒掃」而擋下(fail closed)。
  - 碰到的位置改成先算好再放內容。

## 固定席筆記
派工詞寫鏡頭超時,我讀了 `固定席筆記.txt`。這次修補只動秘密掃描的模組與 `_ss_` 段落,列出的合約(search 排除 superseded、guard kill 的離開碼與 JSON、設計審處置閘、bound-tests 閘、測試假綠前置斷言)所在路徑都沒動到,判不影響。`Systems/secret-scan` 所宣稱的行為,只有 F1 那個長度上限沒收全。

## 證據包
誤報: Edef9b72d44df, E46e3d2635e96, E504761dadf81, E3fb9f52753d7, Ed32a372287b7, Ef16095c12fb9, Eca7caeab1070, E47f12d3812c9, Edf397c39a6cf, Eb7fce258de7f, E1ae4a2be9751, E568df5d6c25a, Ed93ba90fb3ad 理由:指到的是遞迴呼叫、`with` 開檔,或由 `finally: batches.close()` 收掉的開檔,沒有可利用的資安問題。

Efd5da2dd1c6e、E876b46d7022a、Ef346573f6e5f、Eec3e726527a6、Ec13ee3166176 是效能檢核題,不屬資安席範圍。

## 沒驗到
- 沒有跑任何 repo 測試,也沒有跑端到端的 `lumos secret-scan` 或真的 gitleaks。F1 的放行指令那一段是讀 `_lint_waive_cmd` 的程式判定的。
- 版本管理器轉接腳本與 git 2.32 以前的行為沒有實測。

我的實驗目錄 `/tmp/lumos-seat-work/code-秘密掃描合併與壓縮檔/資安-sonnet` 已刪除。

模型:claude-sonnet-5-6。總結:沒有可直接利用的洞,只有一條 minor(gz/xz 內層超長檔名沒套用截短上限)。
