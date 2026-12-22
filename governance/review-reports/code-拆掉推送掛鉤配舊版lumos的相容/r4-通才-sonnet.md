severity: major

## 發現

**1. 「沒擋下」那一行怎麼算「沒留下結果」,沒有測試守住:改成把沒結果算成沒擋,推送彙總的子集照樣全綠。**

引句:「full = "".join(f"passed\t{g}\t-\t離開碼 0\n" for g in _PPC_GATE_NAMES)」

這句取自整條分支的 `r4-snapshot.patch`,不在我那一包修補測試差異裡。

- **缺口**:`_push_summary_quiet_line` 的測試只餵兩種擋下檔:12 道全有四欄行,或一行四欄都沒有。只缺幾道、而且 `--count 0` 的情形沒有案例。
- **改壞方式與結果**(兩種改壞各自跑,`-k t_prepush_summary_` 27 passed、`-k t_push_summary` 30 passed,全綠):
  - 把 `passed = [... if st == "passed"]` 改成 `st in ("passed", None)`。
  - 把 `if missing:` 那一段改成 `if False:`。
- **失敗場景**:掛鉤某個出口漏記,或暫存檔只寫進一部分。擋下檔只有一行 `passed home`,實跑輸出如下:
  - 原版:`全套測試之前 12 道閘沒有擋下(沒擋 1、沒留下結果 11:…)`
  - 改壞後:`全套測試之前 12 道閘沒有擋下(沒擋 12、沒留下結果 11:…)`
  - 改用第二種改壞時,那 11 道會整段消失,讀的人看到的只剩「沒擋 1」。
- **違反的要求**:計劃〈範圍〉2 要求「有沒留下結果的另接、沒留下結果 Z」,S2 要求講幾道沒擋,而且不能把沒結果講成沒擋。
- **建議補法**:在 `t_push_summary_no_rows_says_no_result` 加一格「只有部分閘有四欄行、`--count 0`」,斷言整行字面。

severity: major
blocking: 是
依據: repro: 在臨時副本改壞 `scripts/lumos` 後跑 `python3.14 -B scripts/test_lumos.py -k t_push_summary` 與 `-k t_prepush_summary_`
```
== 改壞(passed 含 None)
27 passed, 0 failed
30 passed, 0 failed
== 改壞(if missing → if False)
27 passed, 0 failed
30 passed, 0 failed
```
file: `scripts/lumos:88056`
file: `scripts/test_lumos.py:99472`

歸因:有證據的原有漏查。把修前 2451f4548 的 `scripts`、`docs`、`skills` 匯出到臨時目錄,套同一個 `passed` 含 None 的改壞,同樣兩個子集是 27 passed、30 passed。`if missing` 那種改壞沒在修前另跑。產品行為目前是對的,缺的是測試。

**2. 握手擋下訊息的三個處理沒有測試:只看第一行、去控制字元、截 120 字。**

引句:「_ha_show="${_ha_show:0:120}"」

這句同樣取自 `r4-snapshot.patch`。

- **改壞結果**:下列三種各自改壞,`-k t_prepush_hook_api`(21 passed)與 `-k t_prepush_mixed`(2 passed)都照綠:
  - 拿掉 `| head -n 1`。
  - 不做 `[[:cntrl:]]` 清除。
  - 拿掉 120 字截斷。
- **失敗場景**:拿掉 `head -n 1` 之後,若 lumos 在版本行後面多印一行到標準輸出,整串就對不上 `^…$` 正規式,版本夠新的推送會被擋下並講「版本對不上」。
- **建議補法**:假 lumos 的 `FAKE_HOOK_API` 原樣印值,加一格 `LUMOS-HOOK-API: 1\nextra` 應放行,再加一格含控制字元的超長值。

severity: minor
blocking: 否
依據: file: `scripts/hooks/pre-push:389`
file: `scripts/hooks/pre-push:398`

歸因:未判定。修補差異沒有動握手測試與掛鉤,但我沒在修前版本跑這三個改壞。

## 修補效果(旗標檢查器)

- **原問題的行為證據**:
  - lumos 的 `--capped` 改名後,⑤翻紅,點名 `doctor: --capped`。
  - 掛鉤多帶 `--quiet` 後,①⑤翻紅。
  - ⑥在假解析結構上證明「旗標只剩說明文字提到」與「子指令整支不見」都會報。
- **正常與相鄰路徑**:被審版本上 `-k t_prepush_hook_api` 21 passed,⑤沒有誤報,①–④、⑦照綠。
- **修前結果**:我沒有在修前版本跑舊的 `--help` 檢查器,修前紅綠算未判定。
- **重用與效能**:新寫法改用既有的 `_lumos_parser_tree` 與 `_parser_flags`,原本的子程序池刪掉了,沒看到新問題。

## 配對案例

| 組 | 結果 |
|---|---|
| 旗標檢查器(repair/preserve) | 如上一節,修後成立;修前未跑 |
| 合進新主線 | 主線的 `t_` 測試名只少掉計劃列的 5 支,`t_` 函式沒有同名 |
| 回退節、舊計劃與 Issue 的說法 | 不在我這一包,未判定 |

## S1–S12 改壞結果

| 條款 | 改壞方式 | 結果 |
|---|---|---|
| S1 | 取第一筆而不取最重;不留原因;介面契約差異的沒檢查記成沒擋;三欄句子照查種類表 | 全紅 |
| S2 | 只推刪除也叫彙總 | 紅 |
| S2 | 帳的 `skipped` 欄寫空 | 紅(`t_push_summary`) |
| S2 | 沒留下結果的兩種改壞 | **照綠**(發現 1) |
| S3 | 三欄句子照查種類表 | 紅(由 `t_prepush_summary_lists_every_gate` 抓到) |
| S4 | doctor 拿掉 `--capped`;加一行 grep 探針 | 紅 |
| S5 | 回 2 講成跑不起來;不去 `\r` | 紅 |
| S5 | 只看第一行、去控制字元、截斷 | **照綠**(發現 2) |
| S6 | 沒擋下時也印「擋下原因看上面」 | 紅 |
| S8 | 閘的中文名改掉 | 紅 |
| S9 | 種類改成非字面值 | 紅 |
| S10 | lumos 旗標改名;掛鉤多帶旗標 | 紅 |
| S11 | 一段假 lumos 不接共用片段 | 紅 |
| S12 | 改掉一串舊探針字樣 | 紅 |
| S7 | 人工條款 | 沒做改壞 |

## 圖譜固定席

這一包只改測試,且只改旗標檢查器,以下是對它的判斷:

- **`bound-tests-gate`、`guard-kill`、`lumos-cli-read`、`測試假綠形態` 的合約行**:不影響,因為修補沒動產品碼。`測試假綠形態` 要求的前置斷言,⑥⑦有配上。
- **事故筆記 `code-loop守衛main-direct盲區`**:不影響,推送範圍的推導沒有改。
- **`pitfalls-code-loop`、`reversibility-governance-ledger`、`loop-convergence-recording`**:只牽連 `scripts/lumos`,這次修補沒動它。
- **超出上限只列名的節點**:沒有逐篇讀。
- **新增殘留必答**:我查了被審範圍,`governance/residual-index.json` 沒有改動,治理帳的新增行沒有任何 `residual` 字樣。所以沒有換編號或改字重問的殘留問答,也沒有第二個代理可比。

## 其他

- 其餘相關子集在被審版本上全綠:`t_push_gates_table`、`t_cl_kind`、`t_hook_fakes`、`t_lumos_keeps`、`t_prepush_no_lumos`、`t_prepush_each_gate_skipped`、`t_prepush_standalone`。
- 沒跑全套,沒設任何 `LUMOS_SKIP_*`。
- 我的臨時目錄 `/tmp/lumos-seat-work/code-拆掉推送掛鉤配舊版lumos的相容/通才-sonnet` 已刪。
- 中途試過一次 `Monitor`,被審查席守衛擋下,改用 Bash 等待。

總結:整份最高嚴重度為 major
