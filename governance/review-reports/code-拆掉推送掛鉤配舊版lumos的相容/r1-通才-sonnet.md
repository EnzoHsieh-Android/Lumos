severity: major

我先講整體:11 支新測試對 lumos 這邊的彙總改壞抓得很緊,握手、旗標指紋、種類句子表、閘名表也都翻紅。弱點在掛鉤這邊:各道閘「這次沒檢查」的輸出與記帳,大半沒有任何測試守。

**實驗方式。** 我在 `/tmp/lumos-seat-work/code-拆掉推送掛鉤配舊版lumos的相容/通才-sonnet/` 下 clone 兩份,逐個改壞後跑對應 `-k`。11 支新測試加 `t_prepush_mixed_versions` 在未改壞時全綠。clone 已刪。

**未能重現與沒跑的部分。** 圖譜鏡頭沒有固定席節點,警鎖檔也不存在,所以固定席必答與殘留問答我沒有可答。`-k t_prepush_` 整族太慢(約 116 支),我中止了。因此「別支測試也抓不到」的結論來自 grep 與少數加跑的測試,不是整族實跑。

**逐條驗收條款的改壞結果。**
- 翻紅(抓得到):
  - S1:把 passed 當 blocked 數、其他閘原因拿掉、嚴重度排序顛倒、裁判提示改看任何狀態、表外閘名排序拿掉、「沒留下結果」拿掉。
  - S2:沒擋時也記帳、這次沒檢查的名字不列、只推刪除仍叫彙總。
  - S3:句子表翻成種類名、對所有閘翻、三欄也翻。
  - S4:拿掉 `--push-old`、拿掉 `--capped`、加回讀 `$GRAPHCTL` 的 grep。
  - S5:`-ge` 改 `-gt`、不去 `\r`、握手不接 `pp_stop_if_signaled`、其他非零也講版本對不上。
  - S6:沒擋時推送彙總失敗也 exit 1。
  - S8:`_PUSH_GATES` 拿掉 `reread`、中斷清單改名、`這次沒檢查` 的中文名打錯。
  - S9:`lumos` 多產生一個 `reason_kind`。
  - S10:掛鉤多帶旗標。
  - S12:`dest="cl_push_old"` 改名。
  - S7、S11 沒做改壞實驗。
- 照綠:見下面第 1、2 條。

---

1. 掛鉤裡「這次沒檢查」的記帳與提示句,只有一半的閘有測試守。
severity: major
blocking: 是
依據: repro: 改壞掛鉤後跑 `python3.14 -B scripts/test_lumos.py -k t_prepush_summary_lists_every_gate`,下面七種改法全是「17 passed, 0 failed」。
```
note-shape 的 echo "筆記形狀這次沒檢查…" 整行刪掉
spec-gate 的 echo "規格閘這次沒檢查…" 整行刪掉
code-loop 的 echo "代碼審判定這次沒檢查…" 整行刪掉
pp_record_gate note-shape … skipped → passed
pp_record_gate code-loop … skipped 改成 ":"(不記)
pp_record_gate drift / reread / room-guard … skipped → passed
```
- 歸屬:計劃預期值表 S1 第 6 列和〈範圍〉1「靜默放行的四道補印一行」。這四道是每支檔有家、筆記形狀、規格閘、代碼審判定,測試只驗每支檔有家(⑥)。
- 漏的部分:
  - 筆記形狀、規格閘、代碼審判定三道的提示句沒有任何測試讀它們。
  - 其他閘段只驗秘密掃描與每支檔有家兩行的「這次沒檢查」。
  - 全檔只有新測試呼叫 `_ppc_others`,別支測試不會補。
  - 存量漂移、Room 守衛、介面契約差異、回頭重讀只剩舊的提示句斷言(drift 的 `99848`、Room 的 `138920`、contract-diff 的 `209194`),彙總段的 skipped 狀態沒人驗。
- 最簡單的失敗情境:代碼審判定回 2 放行,掛鉤沒記 skipped。彙總把它標成「沒留下結果」或「沒擋」,測試照綠。
- 補法:對這九道各跑一次回 2,斷言「其他閘」那行與提示句。
- 引句:「rc == 1 and "每支檔有家這次沒檢查(離開碼 2),放行。" in out and "這次沒檢查" in (_ppc_others(out) or {}).get(N["home"], "")」
- file: `scripts/test_lumos.py:99041`
- file: `scripts/hooks/pre-push:589`、`scripts/hooks/pre-push:606`、`scripts/hooks/pre-push:683`、`scripts/hooks/pre-push:747`

2. `t_prepush_multi_ref_blocks` ③ 被改寫後,檢查變成自己跟自己比,推 tag 的安全證據那筆被重複記也照綠。
severity: minor
blocking: 否
依據: repro: 在掛鉤 `pp_record_block code-loop "$_rref" security_evidence …` 後面再加一行同樣的記帳,跑 `-k t_prepush_multi_ref_blocks t_secev_s32_s60_hook_tag_path t_prepush_block_survives_lost_record t_secev_r1_hook_tags_same_commit_once`,結果是 4、6、8、3 passed、0 failed。
- 原來是 `rows == [("home","")]` 加上 `(1,1)`,鎖死「彙總只有 tag 那一筆」。新版只濾出 home,表頭改成 `(len(rows), len({…}))`,是拿 rows 算出來的值去比 rows。
- ④ 的 `("code-loop","refs/tags/v1") not in rows` 變空洞:只推一個非刪除行時 ref 欄一律是空字串,這個值不可能出現。
- 引句:「and _ppc_header(out) == (len(rows or []), len({r[0] for r in (rows or [])})), f"rc={rc} {rows} {out[-400:]}")」
- file: `scripts/test_lumos.py:98320`
- 補法:改成 `rows` 的精確串列,把 code-loop 的 tag 那一筆也寫死。

3. 死碼與死參數留在測試總檔裡。
severity: minor
blocking: 否
依據: file: `scripts/test_lumos.py:201163`
- `_PPC_FAKE` 已不讀 `FAKE_NEW`,但還有 50 處(46 處在 `_ppc_run(...)` 呼叫)傳 `FAKE_NEW="1"`,讀的人會誤以為在切新舊版。
- `_SS_PPC_REG`、`_CD_PPC_REG`、`_cd_ppc_add_reg`,以及 `_ss_ppc_repo(reg=…)`、`_cd_ppc_repo(reg=…)` 的 `reg` 參數:所有 `reg=False` 的呼叫端都已被刪,只剩 `reg=True` 預設值。這些註冊字樣包含 `add_parser("secret-scan"`,正是 `_OLD_HOOK_PROBE_STRINGS` 要避開的舊探針字樣,留著容易被誤用。
- 引句:「_SS_PPC_REG = '# 新版的樣子:原始碼裡有 add_parser("secret-scan" 這個字樣」
- 這一條不在 diff 內(diff 沒刪它們),所以引句取自現況檔。

4. `t_push_summary_anchor_note_and_separators` 的新斷言又複製四份 `sp.run([... "push-summary" ...])`,同一個 diff 新增的 `_ps_direct` helper 沒被套用。
severity: minor
blocking: 否
依據: file: `scripts/test_lumos.py:98604`
- 引句:「r = sp.run([sys.executable, GRAPHCTL, "push-summary", "--blocks-file", str(bf), "--count", "2", "--refs", "1",」
- 具體風險:旗標順序或 `--repo` 之後要改一次,這裡得改好幾處。

5. 計劃↔常數的漂移守衛刪掉後沒補回,註解仍宣稱「照計劃逐字」。
severity: minor
blocking: 否
依據: rule: lumos-project-notes 實作測試品質第 7 條(保留有目的的結構測試)
- 被刪的 `t_prepush_cl_reason_sentences_match_plan` 原本守住「`_PPC_KIND_SENTENCES` 六句與計劃那段逐字一致」。
- 新的 `t_push_summary_cl_kind_sentence` 只拿這六句對 lumos 輸出,常數與計劃文字之間沒人比。
- 註解寫「照計劃預期值表 S3 逐字…要改句子先改計劃」,只剩自律。
- 其他六句(`_CL_KIND_SAY` 本身)的獨立判準來源仍是這個常數,所以抓錯能力沒掉,只是失去「寫死的預期值被人手改了」的偵測。
- 引句:「# 代碼審擋下種類每句的預期值:照計劃 Projects/拆掉推送掛鉤配舊版lumos的相容_計劃 預期值表 S3 與原掛鉤 pp_cl_reason 那六句逐字寫」
- file: `scripts/test_lumos.py:98573`

6. 計劃聲稱「版本比較用字串」會被紅的翻紅釘,在 `t_prepush_hook_api_mismatch_blocks` 的實測裡抓不到。
severity: minor
blocking: 否
依據: repro: 把 `[[ $((10#…)) -ge "$_PP_HOOK_API_MIN" ]] && _ha_ok=1` 換成 `[[ "${BASH_REMATCH[1]}" > "0" ]] && _ha_ok=1`,`-k t_prepush_hook_api_mismatch_blocks` 回 11 passed、0 failed。
- 原因:`LUMOS-HOOK-API:` 只測了 0、1、2,最低版本是 1,字串比與數值比結果一樣。
- 補法:加一個 `LUMOS-HOOK-API: 10` 或 `09`。
- 引句:「翻紅釘:回 2 當放行 → ①紅;只認回傳碼不看格式 → ③紅;版本比較用字串或拿掉 → ②紅;」
- file: `scripts/test_lumos.py:98392`

沒列的項目:`t_hook_fakes_answer_hook_api` 的 AST 掃描、`_hook_lumos_calls` 抽取、`_OLD_HOOK_PROBE_STRINGS` 與舊掛鉤那 9 個 grep 逐一對得上。我看不出具體失敗情境,所以不報。

總結:整份最高 major
