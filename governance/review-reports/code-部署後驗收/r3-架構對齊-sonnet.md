severity: minor

我只比專案既有的寫法。程式沒有真的跑,結論都靠開檔對照。搜尋用的是修後版本(提交 `ee42076e679594787914cd5514dca0031fd5ac28`)匯出到臨時目錄的副本,下面行號指的是那份副本。`lumos.py` 是 `scripts/lumos`,`hook.py` 是鉤子 `scripts/hooks/claude/deploy-verify-hook.py`。

### A1 鉤子拿內建的 OverflowError 當內部訊號
severity: minor
blocking: 否
引句:「超過上限丟 OverflowError,時間用完丟 TimeoutExpired。」
file: `scripts/hooks/claude/deploy-verify-hook.py`(`_read_capped` 說明文字、`raise OverflowError`、`_kubectl` 的 `except (subprocess.TimeoutExpired, OverflowError)`)
1. 修補新增 `_read_capped`,讀超過 `_OUT_MAX` 就拋 `OverflowError`,`_kubectl` 再攔它並記成未定。
2. 專案其他地方用 `OverflowError` 都是真的數值溢位:`lumos.py:2114`、`:9598`、`:40971`、`:51235`。鄰居 `_replay_blob_is_xz`(`lumos.py:1342-1365`)是用回傳值表示讀失敗,不拋例外。
3. 結構是對的,不算第二種做法。只是之後有人看到 `except OverflowError` 會以為是數值問題。
重現:不適用,是風格一致性問題。
歸因:未判定;修前這一段沒有這個例外(是 `out[:_OUT_MAX]` 截斷),屬修補新增的寫法。

### A2 鉤子的訊號處理只裝 SIGTERM、不還原,跟同目錄鄰居不同
severity: minor
blocking: 否
引句:「signal.signal(signal.SIGTERM, _bye)」
file: `scripts/hooks/claude/deploy-verify-hook.py`(`_on_bash`)
1. `_on_bash` 只攔 SIGTERM,處理器是 `raise SystemExit(0)`,沒有保存舊處理器,也沒有還原。
2. 鄰居 `stop-lint-hook.py:443-444` 同時裝 SIGTERM、SIGINT、SIGHUP,並在 `:473` 還原。主程式 `_situation_rule_handlers_install`(`lumos.py:85127`)也是這個做法,還處理了進來前就是 SIG_IGN 的情況。
3. 這個鉤子一次呼叫就結束,不還原不會出事。差別只在被 Ctrl-C 或關終端時,kubectl 的程序群組不會被收,而 stop-lint 與主程式會收。兩邊寫法不一致。
重現:不適用。
歸因:未判定;修前鉤子沒有訊號處理器,是修補新增的寫法。

## 三問

**1. 分層與依賴方向:對齊。**
- 主程式新增的 `_dv_reap` 呼叫既有的 `_kill_proc_group`(`lumos.py:29967`),跟 `:30018-30030`、`:47179`、`:49261` 同一個用法。
- 鉤子不匯入主程式,自己開 `_spawn`、`_read_capped`、`_kill_group`。鉤子各檔本來就各自帶一份殺程序群組的函式:`stop-lint-hook.py:271` 的 `_killpg`、`memory-sweep.py:936`。沒有跨層直呼。
- `_K8S_NAME` 與 `_CTX_NAME` 改成 `\Z` 時,兩邊同步改,並有守衛測試盯著兩份相同。

**2. 命名與錯誤處理:大致對齊,有 A1、A2 兩條小出入。**
- 命名跟鄰居一致:底線開頭、主程式用 `_dv_` 前綴、函式內才匯入。
- 主程式的 `on_term`,SIGINT 轉成 `KeyboardInterrupt`、SIGTERM 與 SIGHUP 轉成 `SystemExit(143)`,還原時舊處理器是 None 就退回 `SIG_DFL`。這跟 `_situation_rule_handlers_install` 的呼叫端(`lumos.py:85115-85122`)一樣。
- 鉤子 `_kill_group` 接 `(OSError, AttributeError)` 的寫法跟主程式 `_kill_proc_group` 一致。`stop-lint-hook.py:276` 用 `hasattr(os, "killpg")`,這是各鉤子本來就不一致,我不判。

**3. 第二種做法:沒有。**
我對每個新增的小函式都找過同類既有函式,結果如下。

| 新增項目 | 搜的詞 | 結果 |
|---|---|---|
| `_read_capped`(邊讀邊數、有時限) | `select.select`、`os.read` | 主程式 `lumos.py:1342-1365`(`_replay_blob_is_xz`)用同樣的 `select` 加 `os.read` 加期限寫法;鉤子共用模組與其他鉤子沒有現成的有上限讀取,所以沒有可重用的同類函式 |
| `_redact` 與 `_SECRET_FLAGS`(遮密碼) | `redact`、`mask`、`secret`、`password`、`from-literal`、`***` | `lumos.py` 與 `_hookshared.py` 都沒有遮旗標值的函式。找到的 `_macrobench_stab_scrub`、`_e2e_load_json` 的 scrub 針對的是別的東西 |
| `_NoRedirect`(不跟轉址的 HTTP 讀取) | `urlopen`、`build_opener`、`HTTPRedirectHandler` | 其他兩處 `urlopen`(`lumos.py:50782`、`:50811`)讀公開網址、整份讀進來;沒有不跟轉址的既有做法,所以是新需求 |
| `_dv_reap`(殺群組加等待) | `_kill_proc_group` | 既有 `:30018` 是殺完再 `wait`;`_dv_reap` 把兩步包成一個函式,而且有用到既有的殺群組函式 |
| 訊號處理器安裝與還原 | `_situation_rule_handlers_install` | 主程式已改回用它,舊的手寫安裝已刪;這是修補把不一致改回既有做法 |
| 名字驗證用的正規式 | `_DV_K8S_NAME` | 沿用原有兩條並同步到 `\Z`,沒有新增正規式 |

不對齊共 2 條,其中 major 0 條。

## 修補鏡頭

- **有沒有把上一輪的不一致改回既有做法:有。**
  - 主程式的手寫 SIGTERM 與 SIGHUP 安裝改回 `_situation_rule_handlers_install`,舊處理器的還原規則也跟既有一致(`lumos.py:48065`)。
  - 主程式的 `kubectl` 呼叫改成自成程序群組,逾時與被中斷都走 `_kill_proc_group`。
- **有沒有帶進新的不一致:有兩條小的。**
  - A1 是鉤子的 `OverflowError` 當訊號。
  - A2 是鉤子的訊號處理範圍與還原。
  - 兩條都只是 minor,結構沒有新增第二種做法。
- **證據:** 兩條引句取自修補檔 `r3-repair-hook.patch` 的 `+` 行。對照檔是 `lumos.py:29967`、`:85127`、`:1342-1365`,以及 `stop-lint-hook.py:443-473`。修前修後沒有跑指令對比,所以兩條歸因都標未判定。

判得出的最高只是小的寫法不一致,沒有引入第二種做法或跨層直呼。

我沒有改 repo,臨時目錄 `/tmp/lumos-seat-work/code-部署後驗收/架構對齊-sonnet` 也還沒刪。這個回合的 Bash 不准我刪,請編排者收貨後用派工詞那條字面指令刪掉。
