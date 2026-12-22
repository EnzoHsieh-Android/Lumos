severity: major

第二輪正確性席。握手本身的設計成立:實跑 `lumos nosuchcmd` 確實回 2,舊 lumos 不會誤放行。問題在握手的解析細節,以及四欄擋下檔、彙總、測試清單這幾處照字面實作會做錯。

## 逐節

- 白話、用詞、為什麼、PRIOR-ART、RETIRE-IF、需求原話:已讀,無 finding。
- 〈範圍〉1、2、3、5、6、8、9:見下面的 finding。
- 〈範圍〉4、7:已讀,無 finding。
  - 旗標變數與 `elif` 分支都對得上掛鉤現況。
  - `pp_plain_summary`、`pp_cl_reason` 都存在。
- 〈不做〉、驗收條款、預期值表、依據來源、實務隱患、合約候選、回退、審計修正紀錄:已讀,無 finding。
  - `core.hooksPath` 指到主目錄,已實查屬實。

## Findings

1. 〈範圍〉5 握手解析沒講要去掉 CR,Windows 上每次推送都會被擋
severity: major
   blocking: 是,握手回 0 卻因尾端多一個 `\r` 對不上格式,所有 Windows 推送被擋下,而且訊息叫人合主線、救不了。
   - 引句:「標準錯誤丟掉(`2>/dev/null`),判法只看回傳碼與標準輸出那一行,不比錯誤字樣。」
   - 輸入:Git Bash 搭原生 Windows Python,`lumos hook-api` 印 `LUMOS-HOOK-API: 1`。
     - Windows 文字模式的 `\n` 會變成 `\r\n`,`$(…)` 只剝掉 `\n`,留下 `1\r`。
     - 按字面比對 `LUMOS-HOOK-API: <整數>`,對不上就走「其他情形」,`exit 1`。
   - 掛鉤同一檔對 `python-path` 的輸出都有 `| tr -d '\r'`,可見這個平台在支援範圍內。
   - file: `scripts/hooks/pre-push:291`,`scripts/hooks/pre-push:296`
   - 預期值表 S5 全是 macOS 假 lumos,抓不到這個。

2. 〈範圍〉5 真實的舊 lumos 回應是空白,「lumos 回:」那段會是空的
severity: minor
   blocking: 否,只是診斷訊息缺資訊,擋下行為正確。
   - 引句:「擋下:這個工作樹的 lumos 跟推送掛鉤版本對不上(掛鉤要掛鉤介面第 1 版以上,lumos 回:<印出的第一行,截 120 字、去控制字元>)。」
   - 輸入:真的舊 lumos 收到 `hook-api`。
     - 實跑 `lumos hook-api 2>/dev/null | wc -c` 得 0 位元組:「沒有這個指令」那句寫在標準錯誤,而掛鉤把標準錯誤丟掉。
     - 使用者看到的是「lumos 回:)」。
   - 預期值表 S5 第一列的假 lumos 把那句印到標準輸出,所以測試看不出這個落差。
   - 訊息裡該補上離開碼。

3. 〈範圍〉1「逐 ref 的八道」實際是九道
severity: minor
   blocking: 否,實作者得猜哪一道漏記。
   - 引句:「是空的)時逐 ref 的八道各記一筆」
   - 輸入:`_EMPTY_TREE` 為空時,走到逐 ref 迴圈的 `[[ -z "$_EMPTY_TREE" ]] && continue`,整段被跳過。
   - 迴圈裡的閘有 home、note-shape、spec-gate、code-loop、drift、room-guard、secret-scan、contract-diff、reread,共九道。
   - 12 道減掉 anchor、anchor-baseline、doctor 三道,剩九道。
   - file: `scripts/hooks/pre-push:546`

4. 〈範圍〉1、2:只推刪除(或沒有 stdin 推送行)而有閘擋下時,九道逐 ref 的閘會被標成「沒留下結果」
severity: minor
   blocking: 否,輸出誤導,擋下結果不受影響。
   - 引句:「逐 ref 的閘遇到刪除遠端分支的推送行照舊跳過、不記(那不是一次檢查)」
   - 引句:「表上有但擋下檔沒有任何一筆的寫」
   - 輸入:`git push origin :branch`,且裁判簽名擋下。
     - 預期值表自己有這一列:只推刪除、裁判簽名擋下,「照樣印彙總」。
     - 逐 ref 的九道閘依設計一筆都不記,彙總就印九行「? …:沒留下結果」。
     - 「沒留下結果」本意是抓漏記的錯誤,這裡變成必然的雜訊。
   - 手動跑掛鉤(沒有 stdin)也是同樣結果。

5. 〈範圍〉2 舊掛鉤配新 lumos:其餘 11 道閘全部標成「沒留下結果」
severity: minor
   blocking: 否,輸出誤導,擋下結果不受影響。
   - 引句:「三欄的行(舊掛鉤寫的,見〈為什麼〉反方向那一點)當成 `block` 照收、句子照印」
   - 輸入:主目錄落後,舊掛鉤只寫三欄的 block,新 lumos 有擋下。
     - 舊掛鉤從不寫 pass、skip 行。
     - 規格要求「表上有但擋下檔沒有任何一筆」寫「沒留下結果」,所以其餘 11 道全寫成「沒留下結果」。
     - 這些閘其實都跑過。〈為什麼〉自己說這種混用「常見」,卻沒給它一個不誤導的呈現。
   - 預期值表沒有這個情境。

6. 〈範圍〉2 彙總的 N、`lost`、治理帳 `gates` 沒規定只數 `block` 的行
severity: minor
   blocking: 否,預期值表的 S1 會抓到,屬規格漏寫。
   - 引句:「閘數 M 也只數 `block` 的行。」
   - 輸入:擋下檔有 1 筆 block 加 11 筆 pass。
     - 現況 `cmd_push_summary` 是 `n = max(count, len(rows))`、`lost = n - len(rows)`、`gates` 取所有列。
     - 規格只說 M 要改。照字面實作會印「12 筆擋下」,`lost` 也算成 11,治理帳 `gates_n` 也被撐大。
   - file: `scripts/lumos:87018`(`cmd_push_summary` 的 `n =` 那段)

7. 〈範圍〉5 新增頂層子指令,規格漏列必須同步的登記處
severity: minor
   blocking: 否,推送閘會抓到,但規格宣稱清單完整、〈範圍〉9 的子集抓不到。
   - 引句:「新增子指令 `lumos hook-api`,不讀設定、不碰 git,只印一行 `LUMOS-HOOK-API: <整數>`、回 0」
   - 輸入:加了頂層子指令 `hook-api` 之後,以下兩支現有測試會紅:
     - `t_command_index_complete`:每個頂層子指令都要在 `skills/lumos-project-notes/commands/*.md` 出現 `lumos hook-api`。
     - `t_docs_command_count`:`reference.md`、`ARCHITECTURE.md` 的頂層命令總數(現為 111)要加一。
   - 另外 `HELP_WHEN` 也要補一筆說明。
   - 〈範圍〉8、9 都沒列這幾處,要跑的四個 `-k` 關鍵字也不會比對到這兩支。
   - file: `scripts/test_lumos.py:11487`,`scripts/test_lumos.py:48194`,`scripts/lumos:108115`

8. 〈範圍〉9 只提 `_PPC_FAKE` 認 `hook-api`,其他自帶假 lumos 的測試會被握手擋掉
severity: minor
   blocking: 否,推送閘或全套會抓到,但實作紀錄的清單會漏。
   - 引句:「假 lumos `_PPC_FAKE`:認 `hook-api`(預設印第 1 版;測試用環境變數讓它扮舊版)」
   - 輸入:這些測試各自手寫只認 `python-path` 的假 lumos,真實跑掛鉤:
     - `t_prepush_runs_home_check`、`t_codeloop_guard_prepush`、`t_prepush_computes_impact_once`
     - `_dr_hook_fakes` 的使用者:`t_prepush_and_ci_wire_drift_check`、`t_prepush_drift_range_ref_shapes`、`t_prepush_drift_start_mainline_shapes`、`t_note_audit_reread_check_wired`、`t_reread_block_hook_and_ci_wiring`
     - `t_r6sh_path_attack`
   - 這些假 lumos 對 `hook-api` 回 0 且標準輸出為空,握手判「格式不對」,掛鉤在第一道閘前 `exit 1`。
   - 其中名字不含 `prepush` 的,四個 `-k` 子集比對不到。
   - file: `scripts/test_lumos.py:83238`,`scripts/test_lumos.py:36876`,`scripts/test_lumos.py:164210`
   - ⚠ `t_secev_*`、`t_android_e2e_gate_*` 多半走 `_ppc_run` 的 `_PPC_FAKE`,是否另有自帶假 lumos未逐支驗。

9. 〈範圍〉8 漏列一條會與新行為矛盾的已完成計劃條款
severity: minor
   blocking: 否,條款文字過期,測試仍綠。
   - 引句:「已完成計劃綁到要刪或改語意的測試,改綁新測試並在條款旁註一句」
   - 輸入:`Projects/推送前一次列出全部擋下原因_計劃.md` 的 [S7],寫「應回 1,並印簡版彙總」,綁 `t_prepush_mixed_versions`。
     - 改後該測試斷言握手擋下、沒有簡版彙總,條款文字就是錯的。
     - 規格只對〈做法〉6 標作廢,沒處理 [S7]。
   - file: `docs/lumos-toolchain-knowledge/Projects/推送前一次列出全部擋下原因_計劃.md:107`

10. 〈範圍〉5、2 新 lumos「繼續認舊掛鉤旗標」沒有任何東西釘住
severity: minor
    blocking: 否,只在日後改動時才會壞。
    - 引句:「所以新 lumos 要繼續認舊掛鉤帶的旗標與三欄擋下檔(lumos 只增旗標不刪,本來就認)」
    - 輸入:舊掛鉤靠 `grep` 在 `scripts/lumos` 裡找八串字樣,找不到就不帶旗標:
      - `"--keep-going"`
      - `dest="pf_pushed_ref"`
      - `dest="sg_push_remote"`、`dest="sg_pushed_ref"`
      - `dest="cl_push_old"`
      - `"--capped"`
      - `"--security-only"`
      - `add_parser("secret-scan"`、`add_parser("contract-diff"`
    - 〈範圍〉9 刪掉所有注入這些字樣的測試(`_ppc_set_new`),之後有人改名或重排其中一串,舊掛鉤會靜默少帶旗標。
    - 規格沒有任何守衛,也沒有 REVISIT。

## 實務隱患逐類

- 混用與版本:見 finding 1、5、8、10。
- 併發:無,握手與彙總都是單程序序列呼叫,擋不擋仍只看純量。
- 資安:無。
  - 握手回應去控制字元後只印在標準錯誤。
  - 不執行、不 source 對方輸出。
- 金流與不可逆:無,規格已排除,與程式相符。
- 效能:無新問題,多兩次 python 啟動(約 1.2 秒)與規格所述相符。

## 圖譜鏡頭

- 〈Systems/bound-tests-gate〉的 INVARIANT(合約測試任一紅或懸空就擋)不受影響,握手只在第一道閘之前,不改 `code-loop check` 的判定。
- `Systems/secret-scan`、`Systems/contract-diff`、`Systems/pitfalls-code-loop`:不影響行為合約。規格自述的 WHY 標作廢屬筆記層級,與程式無衝突。

最嚴重 severity 是 major(finding 1),blocking 共 1 條。
