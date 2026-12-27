severity: clean

沒有找到可利用的洞,也沒有找到平常一步就能意外走過提交檢查的路。

**①提示注入:已看,無。** 這次沒有新的文字進到派工詞或掛鉤附加段。母程序把筆記路徑寫到終端機,原本的掛鉤也用 `echo` 印同一串路徑。檢查清單用空位元組隔開,檔名裡有空白、引號或 `$(…)` 都不會被當指令執行。

**②讀寫與執行越界:已看,無。**
- 併跑執行的仍是 `$REPO_ROOT/scripts/lumos`,跟原本問 Python 路徑那一次叫的是同一支檔,沒有新增下載來源或可覆蓋的網址。
- 併跑不再先經過「真的是 3.14 以上」那道驗證,直接用找到的 Python。版本太舊時,主程式開頭會自己換 3.14 重跑,換不到就回 2,掛鉤改成一道一道跑。
- 依讀程式判斷,PATH 上若是 `/usr/bin/true` 之類的假直譯器,回條會是空的,一樣改成一道一道跑。要假造「開始、通過」得刻意寫,不在範圍內。
- patch 全文搜信箱、家目錄路徑和常見金鑰格式,0 筆。

**③非刻意繞過:已看,無。** 實驗在臨時 repo 放一篇格式錯的筆記,直接跑掛鉤,不是透過 `git commit`。

| 情況 | 結果 |
|---|---|
| 新主程式,正常執行 | 離開碼 1,擋下 |
| 關掉標準輸入、標準輸出或標準錯誤(`<&-`、`>&-`、`2>&-`) | 都是離開碼 1;`>&-` 會改成一道一道跑,`2>&-` 沒有任何輸出 |
| 描述子 3 到 6 事先被占用 | 離開碼 1,擋下 |
| 環境殘留 `POSIXLY_CORRECT`、`PYTHONWARNINGS=error`、`CDPATH` | 離開碼 1,擋下 |
| 舊版主程式(base `5f8850bda`)配新掛鉤 | 離開碼 1,印「併跑沒有啟動」後照擋(跑了正常、`2>&-`、`>&-`、`<&-` 四種;`2>&-` 沒輸出) |
| 啟動後 0.2、0.6、1.2、2.5、4、6 秒對整個程序群組送 SIGINT | 掛鉤都被 SIGINT 結束(-2),沒有放行;沒有記錄各時間點停在哪一道 |
| 日期欄位加引號 | 有印引號那段訊息(離開碼沒抓到) |

另外讀程式確認過:
- `LUMOS_COMMIT_SEQUENTIAL` 殘留在 shell 只會改成一道一道跑,不會少跑。
- 只有離開碼 0 加上「開始、通過」才往下走。母程序開始後出例外、被殺、寫不出字,都會擋下。
- 子程序一開始就關掉描述子 3,檢查本身寫不到回條。
- 檢查被訊號結束時,會擋的兩道仍然放行。原本的掛鉤也是如此(離開碼不是 1),不是這次帶進來的。
- 清單在併跑和一道一道跑都用同一段迴圈挑筆記。帶雙引號或反斜線的檔名不會被格式檢查選到,是原有行為,計劃 S12 已寫明。

**證據包與 pitfalls 的四條「檔案 handle」**(E8dc08cf51d62、E8bbbfa3a9ce0、Ec9f29fb53050、E20d53cc68137):屬資源類,不是資安洞。依讀程式,`open(5)`、`open(told)`、`open(seen[0])` 都用 `with` 關閉,`os.open(os.devnull)` 在 `dup2` 後有 `os.close`,判誤報。

**沒做的:** 沒跑 `scripts/test_lumos.py`,當時負載約 77,超過 60 的門檻。沒有用真的終端機按 Ctrl-C。自己的臨時目錄已刪。

**看過的檔**(材料是 `/Users/enzo/orca/workspaces/lumos-toolchain/fast-startup/governance/review-reports/code-提交檢查併成一次啟動/r1-snapshot.patch`;以下路徑都在 `/Users/enzo/orca/workspaces/lumos-toolchain/fast-startup/` 底下):
- `ARCHITECTURE.md`
- `docs/.ledger/canary/` 兩份、`docs/.ledger/governance/` 六份(長行只看前段)
- `docs/lumos-toolchain-knowledge/Projects/提交檢查併成一次啟動_計劃.md`
- `docs/lumos-toolchain-knowledge/Systems/` 的 `cochange-guard.md`、`delguard.md`、`python直譯器選擇.md`、`slim-gen-生成器.md`、`提交檢查併跑.md`、`每支檔有家.md`、`筆記內容閘.md`
- `governance/anchors/` 四份
- `governance/replay/提交檢查併成一次啟動/verdict.json`(長行只看前段)
- `governance/spec-decisions/提交檢查併成一次啟動_計劃.before.json`
- `scripts/hooks/pre-commit`(另讀了現行全檔)
- `scripts/lumos`(diff,另讀版本下限、`_clean_path_env`、`main` 開頭與 `_cli`)
- `scripts/lumos_tests/` 的 `test_023_extract_span.py`、`test_046_impact_home.py`、`test_commit_batch.py`
- `scripts/slim-gen.py`
- `skills/lumos-project-notes/commands/08-自動跑的.md`、`skills/lumos-project-notes/reference.md`
- patch 以外:`governance/review-reports/code-提交檢查併成一次啟動/派審前改壞結果.txt`
