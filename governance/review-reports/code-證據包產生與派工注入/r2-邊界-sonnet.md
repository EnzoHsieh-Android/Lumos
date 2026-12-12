severity: minor

## 範圍與未完成部分
- 本報告依 `r2-pkg-tests.patch` 全文、計劃預期值表,以及 `scripts/lumos` 與 `scripts/hooks/claude/dispatch-lens-hook.py` 的實作寫成。
- 我在臨時 clone(531d1bb)上對 16 個預備變異跑了 8 個。M1 沒有結果:我的 old 字串在檔內出現兩次,斷言先擋下,變異沒套用。M3、M7 存活,其餘 5 個都翻紅。
- M9 至 M16 在派工前就被打斷,**未完成**,沒有任何輸出。
- 修前版(51f9d242)沒有 clone,沒有跑。所有歸因都是「未判定」,理由是缺修前對照。
- 臨時目錄已用 `rm -rf /tmp/lumos-seat-work/code-證據包產生與派工注入/邊界-sonnet` 刪掉。

## Findings

### F1 正常路徑結束後 `.lumos/lintbase-*` 的清理,沒有測試守
severity: minor
blocking: 否
引句:「        finally:\n            _lint_wt_end(handler=False)\n    return _evidence_pack_write」(`_evidence_pack_run`;改壞用的原文,實作碼不在 diff 內,取自 `scripts/lumos`)
- 位置:`scripts/lumos:82200` 起的 `_evidence_pack_run`。
- 改壞:把 `finally` 裡的 `_lint_wt_end(handler=False)` 換成 `pass`。
- 結果:`python3.14 scripts/test_lumos.py -k t_evidence_pack_sigterm_reaps` 回 `24 passed, 0 failed`,測試照綠。
- 失場景:收集過程不中斷時,該函式就是「借子程序登記表」的歸還點。拿掉它,登記表不被還原,後續呼叫會殘留借用狀態。
- S8 只測訊號路徑。S6、S9 只看證據包內容,不看登記表或暫存目錄有沒有清掉。
- 這是否影響訊號路徑,我沒查實作,所以不下結論。
- 歸因:未判定。缺修前對照,沒有跑修前版。

### F2 `_evidence_lint_source` 的例外分支(判定丟例外記「判定出錯」)沒有測試走到
severity: minor
blocking: 否
引句:「    check("S7 宣告的工具沒裝 → 沒檢查、附狀態 env-unavailable", row["state"] == "not_checked" and "env-unavailable" in row["detail"], str(row))」
- 這句是最接近的測試。
- 位置:`scripts/lumos:82113` 起的 `_evidence_lint_source` 的 `except Exception` 分支。
- 場景:`_lint_new_verdict` 丟例外時,預期記沒檢查並附「判定出錯(類名)」。
- `t_evidence_pack_lint_not_checked` 與 `t_evidence_pack_pitfalls_no_lint` 都沒讓 `_lint_new_verdict` 丟例外。pitfalls 那邊有四種失敗形狀,lint 這邊沒有。
- 若改成不接例外,整份會落成 `internal` 而不是一列沒檢查,測試不會紅。這是靜態判斷,我沒實際跑這個變異。
- 歸因:未判定。

### F3 範圍檢查的 `git_failed`(格式合法但提交不存在)沒測
severity: minor
blocking: 否
引句:「    for bad in ("abc", f"{base}...{base}"):」
- 位置:`_evidence_pack_range` 的 `_git_commit_exists` 分支。
- S3 只造了格式錯的輸入,沒有 `<40 碼不存在>..<存在>`。
- 行為案例 G12 把「提交不存在」描述成 `bad_range`。實作回的是 `git_failed`。
- 這個分支沒測試,案例敘述與實作也對不上。
- 歸因:未判定。

### F4 `--out` 的兩條防線沒走到
severity: minor
blocking: 否
引句:「    check("S4 同內容重跑 → 成功", r.returncode == 0 and d.get("line", "").startswith("LUMOS-EVIDENCE:"), f"rc={r.returncode} {r.stderr[-300:]}")」
- 位置:`_evidence_pack_out_check`、`_evidence_pack_write`。
- 沒測到的情形:
  - 目標已存在但是資料夾,預期 `out_conflict`。
  - `_write_bytes_atomic` 丟 `OSError`,預期 `out_conflict`。
  - `_evidence_pack_rel` 回 `None` 或不以 `governance/` 開頭,預期 `internal`。
- 歸因:未判定。

## 已驗證會翻紅的守衛(變異實跑,修後版 531d1bb)
| 條款 | 改壞 | 結果 |
|---|---|---|
| S8 第二訊號 | `_evidence_pack_on_force` 內容改 `pass` | 紅:`S8 SIGTERM+SIGTERM:那條命令的程序群組已不在` |
| S10 | `_evidence_arg_ok` 去掉 NUL 檢查 | 紅:`S10 值含 NUL → 沒有 --evidence 元素` |
| S11 | 重叫時不拿掉 `--evidence=` | 紅:2 條斷言 |
| S14 | 拿掉 base 比對 | 紅:`只有 base 不同、head 相同` |
| S16 | `_lens_evidence_name` 改成原樣輸出 | 紅:2 條斷言(框線、控制字元) |

## 存活變異
- M3(F1)存活,上面已列。
- M7 把 `read(cap + 1)` 改成 `read(cap)`,只跑了 `-k t_lens_evidence_pack_missing_note`,結果 38 passed。
- 該路徑前面有 `st.st_size > MAX` 擋住,所以這個 `-k` 範圍內看起來是等價的。
- 單元守衛 `t_lens_evidence_shared_read_guard` 的「cap+1 → too_large」我沒跑,未判定。

## manifest 判定
- `scripts/lumos:81627 open(`(資源類 `\bopen\s*\(`):誤報。
- 理由:該處是 `_read_nofollow_capped`。它用 `os.open` 加 `with fh`,`fdopen` 失敗時有 `os.close(fd)`,handle 確定關閉。

## 圖譜固定席逐條答(本次未附固定席節點,只依編排者附的 `r2-lens.txt` 判)
- `pitfalls-code-loop`(RISK)、`loop-convergence-recording`(RISK)、`reversibility-governance-ledger`(RISK):不影響。理由:這份測試包只加證據包相關測試,沒碰這三者的行為或帳。
- `guard-kill`(兩條 INVARIANT:rc 優先序、`--json` 恰一行):我沒對這兩個行為造輸入驗證,只能依測試包內容判斷不影響。測試包沒碰 guard kill,`evidence-pack --json` 另有自己的輸出(最後一行 JSON)。
- `lumos-cli-read`(search 預設排除 superseded)、`bound-tests-gate`(合約綁測試)、`lumos-cli-lifecycle`(re-inject 保留 sentinel 外內容)、`design-loop`(處置閘):不影響。測試包只新增測試函式,沒改它們綁定的測試。
- 殘留問答:`r2-lens.txt` 寫「新增殘留算不出來」。我沒有翻 `governance/residual-index.json` 與治理帳,**未判定**。

## 三問
1. 原問題修復的行為證據:
   - 派工掛鉤參數傳遞與舊版退路、讀端 base 比對、消毒,都有變異實跑翻紅。
   - 證據只涵蓋修後版。修前版沒跑,所以「修了什麼」無對照,未判定。
2. 修補處的正常、錯誤、相鄰路徑:
   - `t_lens_evidence_shared_read_guard` 逐項造了符號連結、不存在、上層是一般檔、resolve 逃出、cap 邊界。
   - 讀端與 spec-freeze 共用函式的接線測試存在。
   - 我沒有實跑 `-k spec_freeze` 的 preserve 案例,未判定。
3. 新發現同案例修前、修後:F1 至 F4 都是測試覆蓋缺口。修前版沒查,全部未判定,不能算修復造成的回歸。

## 已驗主張證據(單例)
- claim:S11 守衛會翻紅。
- input:派工詞帶 `LUMOS-EVIDENCE:`,假的舊 lumos 遇 `--evidence=` 回 rc2 空輸出。
- expected:重叫的 argv 沒有 `--evidence=`,派工詞有圖譜段。
- case_source:計劃預期值表 S11。
- after 命令:改壞 `if a not in _opt_flags and i != ev_at]` 為 `if a not in _opt_flags]`,跑 `-k t_lens_hook_evidence_flag_fallback`。
- after 結果:0 passed, 2 failed。
- before:未跑。
- attribution:未判定(守衛有效,與修補歸因無關)。

最高嚴重度:minor
