severity: major

基準:把 `scripts/ skills/ .github/ .lumos/` 複製到本席資料夾後,`-k t_evslim_` 跑出 169 passed, 0 failed。下面的紅綠都是在這份複本上改壞一處、只跑對應測試得到的。改 `evidence_sparse.py` 時有同步改指紋。跑完已刪掉本席資料夾,repo 沒有改動。

## F1 雲端那一步改成永遠不擋或吞掉失敗,S16 的測試照綠
severity: major
blocking: 是
引句:「check("S16 雲端那一步在、沒有只在某個事件才跑的條件、失敗不會被吞"」
依據: repro: 在複本的 `.github/workflows/ci.yml` 分別做兩種改壞,各跑 `python3.14 scripts/test_lumos.py -k t_evslim_gate_wired --serial`。①在 `evidence check ... --repo .` 後面加 `|| echo "超過了,先放行"`。②把範圍改成 `"$TIP..$TIP"`。
```
== CI 吞掉失敗:|| echo | -k t_evslim_gate_wired | rc=0 ['7 passed, 0 failed']
== CI 範圍寫成 TIP..TIP(永遠不擋) | -k t_evslim_gate_wired | rc=0 ['7 passed, 0 failed']
```
問題:S16 要求雲端「擋下時真的擋」,測試只查流程檔的字樣,而且只擋 `|| true` 與 `continue-on-error` 兩種寫法。`|| echo`、`; true`、`set +e`,或起訖點寫錯,全都照綠。現在的 ci.yml 本身是對的,缺的是守衛。
建議:把這一步的 `run:` 抽出來,在有超限檔的小 repo 上用 bash 實跑(帶 `OLD`、`TIP`、`HEAD_BRANCH`),斷言離開碼非 0;合併請求與推主線各跑一列。

## F2 「被推那版設定讀不懂、其他版都沒開就擋」沒有測試,拿掉後放行照綠
severity: major
blocking: 是
引句:「[S15] 自己關開關、設定檔換編碼、git 查不到:照樣擋;修壞掉的設定檔推得過。」
依據: repro: 把 `scripts/lumos` 裡 `cmd_evidence_check` 的 `mode = "block" if cfg["mode"] == "off" and cfg["pushed_bad"] else cfg["mode"]` 改成 `mode = cfg["mode"]`,跑 `python3.14 scripts/test_lumos.py -k t_evslim_size --serial`。
```
== 被推那版讀不懂、其餘沒開 → 放行 | -k t_evslim_size | rc=0 ['29 passed, 0 failed']
```
問題:計劃範圍 8 寫「其餘都沒開就擋下、講判不出」。S15 的 UTF-16 案例裡主線本來就開著 block,走不到這條。改壞後的具體情境:第一次打開開關的那個分支,設定檔存壞(UTF-16 或 JSON 少括號),再帶一個超限大檔,會安靜放行。
建議:用 `gate="{}"` 的主線加一列「分支的設定檔是壞的、含大檔」,斷言 rc 1,而且訊息含「判不出」。

## F3 提交前與推送前「列檔失敗也擋」沒有測試,改成當沒有照綠
severity: major
blocking: 是
引句:「[S11] 證據資料夾有加不進 git 的檔就擋提交;照印的做就過;已放進範圍、只是不想提交的不擋。」
依據: repro: ①`scripts/hooks/pre-commit` 拿掉 ` || printf '\0'`,跑 `-k t_evslim_precommit`。②同一支拿掉 `[ "$_ev_rc" -ne 0 ] || `,跑 `-k t_evslim_old_program`。
```
== pre-commit 列檔失敗當成沒有 | -k t_evslim_precommit | rc=0 ['10 passed, 0 failed']
== pre-commit 舊提交列不出來當成沒缺 | -k t_evslim_old_program | rc=0 ['5 passed, 0 failed']
```
問題:計劃範圍 7 寫「列檔失敗也擋,不當成沒有」,掛鉤註解也寫「列不出來也擋」。兩處拿掉後,git 列檔失敗就等於通過,正是「判不出當通過」。pre-push 那一處同形,我沒有另跑。
建議:在 PATH 前面放假 git,只讓 `ls-files -z -m -o`(另一列是 `ls-files -t`)回非 0,斷言提交與推送被擋。

## F4 切到舊提交但證據放不回來時的警告沒有測試,整段拿掉照綠
severity: major
blocking: 是
引句:「[S5] 切到舊提交、或從瘦的開舊提交的工作區:證據全放回來;切回來不自動收,跑 slim 才收。」
依據: repro: 把 `scripts/hooks/post-checkout` 裡 else 分支的兩行 `echo`(「提醒:這個工作區缺審查證據…」與還原指令)換成 `:`,跑 `python3.14 scripts/test_lumos.py -k t_evslim_old_commit_full --serial`。
```
== 還原失敗時不講、不印指令 | -k t_evslim_old_commit_full | rc=0 ['5 passed, 0 failed']
```
問題:計劃範圍 2 要求放回來失敗時講明「缺證據、這個提交的程式不會自己補」並印 `git sparse-checkout disable`。S4 的索引鎖案例只走「新開工作區、auto」那條路,沒有任何測試走舊提交放回失敗。改壞後,使用者在舊提交上跑檢查會安靜少算,要到提交或推送才被擋。
建議:比照 S4 的 `hold.sh`,在瘦的工作區切舊提交時先占住 `index.lock`,斷言離開碼 0,且 stderr 含還原指令。

## F5 參數指到證據的指令要持讀取鎖,這一半沒有測試
severity: minor
blocking: 否
引句:「[S23] 別的指令正在讀證據時不收;讀完就收。翻紅釘:入口不持鎖 → 第一條紅。」
依據: file: `scripts/lumos:118987`
問題:把 `if reads:` 改成 `if cmd in EVIDENCE_NEEDS:`,`-k t_evslim_reader_lock` 仍是 5 passed, 0 failed。計劃範圍 1 寫登記表裡要用的,「以及參數指到證據的」,都要持鎖;測試只用了登記表裡的 `quote-check`。改壞後,`prose-lint <證據檔>` 這類指令跑到一半可能被 `slim` 收掉檔。
建議:加一列用 FREE 指令、參數指到證據檔的案例。

## F6 「主線候選一起排除」的翻紅釘不成立,拿掉照綠
severity: minor
blocking: 否
引句:「[S14] 從主線併進來的、主線既有內容搬位置的不算。翻紅釘:排除清單拿掉主線 → 紅。」
依據: file: `scripts/lumos:73173`
問題:把 `known` 改成只留 `start`,`-k t_evslim_size` 仍是 29 passed, 0 failed。測試情境裡分岔點本身就涵蓋了併進來的主線內容。計劃寫的「起點與所有主線候選都沒有」只在有兩個以上主線候選時有差,沒有案例走到。
建議:加一列同時有 main 與 master、分支併了兩邊的案例;或把翻紅釘改成實情。

## F7 四道防護拿掉後測試照綠
severity: minor
blocking: 否
引句:「[S21] 掛鉤在受版控的樹裡、沒有、或同名的是別人的:不收。翻紅釘:只看檔在不在 → 別人的那條紅。」
依據: file: `scripts/evidence_sparse.py:372`
問題:以下四處各自改壞,對應測試都沒紅。
- 拿掉 `os.access(hook, os.X_OK)`:沒執行權限的掛鉤 git 不會跑,`slim` 卻照收。`-k t_evslim_refuses_without_hook` 5 passed。
- 拿掉 post-checkout 的「有自己的 git 資料夾」判斷:一般 `git clone` 也可能被自動瘦身。`-k t_evslim_clone` 11 passed。
- `if not self.sparse:` 改成 `if True:`:每次 `slim` 先把約 2 GB 寫回磁碟,正是計劃範圍 1 明講要避免的。`-k t_evslim_stays_small` 3 passed。
- 刪掉擋下時的 `_gate_event_or_warn`:治理帳不記,三個月後回看擋過幾次會是空的。`-k t_evslim_size` 29 passed。

建議:各補一列斷言。

## F8 「自動跑的」手冊完全沒寫這次新增的掛鉤行為與閘
severity: minor
blocking: 否
引句:「新工作區由 `scripts/hooks/post-checkout` 收(Orca 開的也是 `git worktree add`,走同一條)」
依據: file: `skills/lumos-project-notes/commands/08-自動跑的.md:5`
問題:這份手冊是查「哪些是掛鉤自動跑、擋不擋」的地方,這次沒改,`post-checkout`、`evidence`、「證據大小」一個字都沒有。缺的有四項:
- post-checkout 整列;
- pre-commit 的兩道新擋(舊提交缺證據、範圍外加不進 git);
- pre-push 的舊提交擋與證據大小;
- CI 的證據大小。

skills/ 底下也搜不到兩句擋下訊息(「沒放審查證據」「取出範圍」)。訊息本身有附修法,所以只列 minor。
建議:在 08 補上這幾列。

## F9 推送手冊的退回步驟漏了關大小上限,和家筆記打架
severity: minor
blocking: 否
引句:「整個 repo 退回:拿掉那支掛鉤,每個工作區跑一次 `git sparse-checkout disable`」
依據: file: `docs/lumos-toolchain-knowledge/Systems/審查證據補取.md:56`
問題:家筆記說「三樣都做才跟沒有這個功能一樣」(掛鉤、disable、`review_evidence.gate` 改 off),計劃〈回退〉也列了開關。手冊只寫前兩樣,照做之後推送仍會被大小上限擋。同一列「不肯收會講原因」的清單也漏了「掛鉤沒裝或不是我們的」(S21)。
建議:補上這兩項。

## 固定席筆記逐條判定
我的鏡頭是測試與文件,以下是讀差異得出的判斷,沒有逐支跑這些筆記綁定的合約測試。
- **bound-tests-gate(★INVARIANT★)**:合約測試閘的邏輯沒改,只加了一道獨立的閘與掛鉤介面版本;「13 道」「十道」與程式一致。不影響。
- **審查證據補取(家)**:敘述大致與程式相符,缺口是上面的測試缺口與 F9。
- **lumos-cli-lifecycle(★INVARIANT★ re-inject)**:沒碰 sentinel 注入,不影響。安裝與卸載排除新掛鉤有 S22 守。
- **lumos-cli-read(★INVARIANT★ search)**:沒碰搜尋,不影響。
- **guard-kill(★INVARIANT★ rc 與 JSON)**:沒碰 guard kill,不影響。
- **pitfalls-code-loop、每支檔有家、code-loop守衛main-direct盲區**:判定邏輯沒改。掛鉤只在最前面多了舊提交缺證據的擋下,只會更嚴。

另有一點沒驗:S4「至少三次真的斷在途中」靠搶時間殺 git。本機跑 3 次都過,Linux 雲端機器上會不會不穩我沒有驗,不列為發現。

總結:最高等級 major,blocking 4 條(F1–F4),另有 minor 5 條。
