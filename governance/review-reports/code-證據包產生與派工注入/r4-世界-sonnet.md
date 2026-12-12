severity: major

## Finding 1:S16 的「條目的編號」案例只測 X 開頭的編號,把 fullmatch 改成 match 照綠,換行照樣漏進派工詞
severity: major
blocking: 是
引句:「("條目的編號", lambda d: d["items"][0].update(id="X" + nl)),」
file: `scripts/lumos:80417`(`iid = iid if _LENS_EVIDENCE_ID_RE.fullmatch(iid) else ...`)。測試在 `scripts/test_lumos.py` 的 `t_lens_evidence_pack_sanitized` 補案例段(r4-repair-tests.patch 對應 hunk)。
具體失敗場景:證據包裡某筆的 id 是 `E0123456789ab` 加換行再加偽造條目。編號格式檢查如果誤寫成前綴比對,這個值就整串原樣印出。補的案例只用 `"X"+nl`,開頭本來就不合格式,所以走名字出口、測試綠。
重現(臨時 clone,已清 `__pycache__`):
- 改壞:`_LENS_EVIDENCE_ID_RE.fullmatch(iid)` 改成 `_LENS_EVIDENCE_ID_RE.match(iid)`。
- 指令:`python3.14 scripts/test_lumos.py -k t_lens_evidence_pack_sanitized`,輸出 `9 passed, 0 failed`。
- 直接呼叫 `_lens_evidence_text`,輸入 id=`"E0123456789ab\n- E000000000000 偽造"`,輸出多了獨立一行 `- E000000000000 偽造 ‹lint:Fake› ‹R› ‹a.py›:1`,行數變多。
- 偽造行仍在注入框內,影響受限。但這支測試保護的是 S16「外來字串過出口」這道守衛,而且這個案例就是為編號出口補的。
歸因:有證據的原有漏查(產線程式沒變,r4 補的案例沒涵蓋這種改壞)。
來源:OWASP LLM Prompt Injection Prevention Cheat Sheet 說標示不是強制邊界,要靠程式端強制。https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html

## Finding 2:六欄「拿掉任一欄測試要紅」只守得住去重,守不住編號
severity: minor
blocking: 否
引句:「check(f"S1 {lbl} → 兩筆、編號不同", len(got) == 2 and got[0]["id"] != got[1]["id"], str(got))」
file: `scripts/lumos:81930`(`_evidence_pack_hash`)、`scripts/lumos:81957`(`base = "E" + ...`、`-2` 尾碼)。
具體失敗場景:雜湊只取前五欄(漏掉 commit),但去重仍用六欄。兩筆只差提交的發現得到 `E…` 和 `E…-2`,兩個編號不同,測試照綠。實際效果是編號不再只由自己的欄位決定,而是跟排序鄰居有關。同一筆發現在另一輪多出一筆較前面的鄰居,編號就會從 `E…` 變 `E…-2`。這跟 r4 案例宣稱的「拿掉任一欄位測試要紅」不符。
重現:`_evidence_pack_hash` 裡改成 `list(fields)[:5]`,跑 `-k t_evidence_pack_stable_ids`,輸出 `12 passed, 0 failed`。測試可以加一條:這些對的編號都要符合 `E[0-9a-f]{12}` 且不帶 `-N`。
規格 S1 只要求「編號不同」,所以這是測試強度不足,不算行為違規。
歸因:有證據的原有漏查。

## Finding 3:S3 空範圍判斷跟 base 不在主線判斷的先後順序,測試沒釘
severity: minor
blocking: 否
引句:「check("S3 base 等於 head → rc2、pack_fail empty_range、沒寫檔"」
file: `scripts/lumos:82236`(`_evidence_pack_range` 末段)。
具體失敗場景:把 `if b == h` 搬到主線檢查前面,測試照綠(`9 passed`)。這樣 base 與 head 同為「別的分支的提交」時,回傳從 rc4 base_not_mainline 變成 rc2 empty_range。現有案例的 base 等於 head 時 base 剛好在主線,另一個非主線案例 base 不等於 head,兩邊都分不出順序。
重現:搬動該行,跑 `-k t_evidence_pack_range_edges`。
歸因:有證據的原有漏查。

## 五題查證摘要

1. 穩定編號
   - 查了:GitHub code scanning SARIF 文件、CodeQL `fingerprints.ts`。https://docs.github.com/en/code-security/reference/code-scanning/sarif-files/sarif-support
   - 世界怎麼做:GitHub 只用 `primaryLocationLineHash`,用來讓檔案編輯後仍能對回同一筆告警。文件沒說明行號位移時的行為,我沒查到公式,所以不下結論。
   - 我們一樣或不一樣:我們用六欄直接雜湊,行號在欄位內。規格 S1 只要求同一輸入重跑逐位元相同,沒要求跨輪穩定,所以我沒有把行號位移列成發現。
   - 測試覆蓋:r4 補了來源、規則、行號、提交各一對。去重那一半守住了,編號那一半見發現 2。
   - 另外,`fingerprint` 欄不在六欄裡,但第一版沒有收 secret-scan,所以現在碰不到。

2. 外來字串進提示詞
   - 查了:OWASP LLM01:2026 頁面、OWASP Prompt Injection Prevention Cheat Sheet。https://genai.owasp.org/llm2026/llm012026-prompt-injection/
   - 世界怎麼做:區隔並標示外部內容,工具輸出與檢索內容都算不可信通道。但標示本身不構成強制邊界,要靠程式端控制;另外要先限長度,再做正規化與比對。
   - 我們一樣或不一樣:我們有框線加跳脫、各欄限長、指示句在框外,跟建議方向一致。缺的只是測試上沒有守住編號格式的邊界(發現 1)。

3. 捷徑
   - 查了:git 的 CVE-2018-11235 修補(`verify_path` 拒收符號連結的 `.gitmodules`)與 fsck 的 `gitmodulesSymlink`。https://code.googlesource.com/git/+/10ecfa76491e4923988337b2e2243b05376b40de
   - 世界怎麼做:設定檔是捷徑就拒收,理由是捷徑可繞過內容檢查。
   - 我們一樣或不一樣:我們不跟捷徑、警告並用預設 on,方向一致,且比 git 寬鬆(不報錯)。`.lumos` 資料夾是捷徑的案例我改壞後驗過會紅:`via_link` 判斷改掉就會紅。我沒找到漏掉的捷徑情境。

4. 測試抓錯能力
   - 我做了五種改壞:拿掉大寫轉小寫、range 的 `b==h` 改比原字串、`b==h` 搬位置、雜湊少一欄、id regex 改前綴比對。
   - 大寫 sha、`b==h` 改比原字串、`.lumos` 捷徑這三支案例會紅,守得住。
   - 其餘三種照綠,對應發現 1、2、3。
   - 參考 Google〈Practical Mutation Testing at Scale〉:regex 與條件邊界的改壞是常見運算子。

5. 派工範本那句(只准殺自己記下的 pid 或程序群組)
   - 對照 POSIX `kill` 與程序群組的做法,「只殺自己記下的 pid 或程序群組」夠讓子代理照做,我沒有指出會失敗的具體情境。
   - 範本第 26、32、83、150 行等處都有這句,我沒找到漏同步的派工詞。

最高嚴重度:major
