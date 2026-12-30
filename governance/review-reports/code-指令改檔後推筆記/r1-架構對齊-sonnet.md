severity: major

### F1 「同會談只講一次」另做了一套,沒用既有的 `_claim_mark` 或 `_voice_once`
severity: major
blocking: 是
依據: repro: 暫時 HOME 下,同一會談開兩個 `Book` 各叫一次 `once("no_lumos")`,再對 `_hookshared._claim_mark` 同名叫兩次
```
Book.once True True
_claim_mark True False
```
引句:「def once(self, code: str) -> bool:」

⚠ 這條依本席的嚴重度錨定為 major(第二種做法)。實際後果只是訊息可能重複,要不要照 major 處理請編排者裁。

- **既有做法**:共用檔的 `_claim_mark`(`scripts/hooks/claude/_hookshared.py:145`)和改檔前掛鉤的 `_voice_once`(`scripts/hooks/claude/impact-hook.py:787`)都是「不存在才建」的原子標記。
- **新做法**:`Book.once` 是先看記憶體裡的 `said`,再往時段檔加一行。兩個平行指令各自載入後,兩邊都會回 True。
- **同一支掛鉤內就有兩套**:`no_notes_hook`、`no_lumos`、`old_lumos` 走 `Book.once`,`no_changes_seen`、`no_changedfiles` 走 `mod._voice_once`。
- **跨掛鉤**:改檔前掛鉤的 `no_lumos` 記號跟這裡的互不相認。
- **最小改法**:改用 `_claim_mark`,或借 `_voice_once`;載不到 impact-hook 時用 `_claim_mark`。

### F2 逾時一律記成 error,事件帳的 timeout 類別沒用
severity: minor
blocking: 否
依據: file: `scripts/hooks/claude/impact-hook.py:812`
引句:「_record(self.start, "error" if s.error else "ok", s.error)」

- 鄰居把逾時記成 `timeout`:`impact-hook.py:812`、`dispatch-lens-hook.py:703`、`stop-lint-hook.py:473`、`deploy-verify-hook.py` 的 `mark("timeout", …)`。
- 新掛鉤的「列檔逾時」(`FindFail`)和查筆記逾時都經 `say.error` 記成 `error`。
- `_record` 也不看 `record()` 的回傳值。鄰居的 `guard` 寫不進去時會印 `telemetry-write-failed`(`_hookevent.py` 的 `guard`)。
- 直接叫 `record` 而不用 `guard` 是合理的,因為這支只在有推或出錯時才記。

### F3 暫存檔換名寫入失敗時,暫存檔沒有刪
severity: minor
blocking: 否
依據: file: `scripts/hooks/claude/stop-lint-hook.py:274`
引句:「tmp = at.with_name(f"{at.name}.{os.getpid()}.tmp")」

- 鄰居失敗時都會刪暫存:`stop-lint-hook.py:274`、`_hookevent.py:123`,以及 `deploy-verify-hook.py` 的 `_fb_save`(用 finally)。
- `_replace` 只丟 `FindFail`,殘檔要等 7 天清理。
- 最小改法:在 except 裡補 `os.unlink(tmp)`,外面包 suppress。

### F4 講過記號的路徑在同一支檔裡寫了兩份
severity: minor
blocking: 否
依據: file: `scripts/hooks/claude/impact-hook.py:787`
引句:「return bool(session_id) and (Path(tempfile.gettempdir()) / f"lumos-impact-{session_id}" / f"voice-{code}").exists()」

- 冷卻標記有單一的路徑函式 `_ttl_marker_path`(`impact-hook.py:105`)。
- `voice-<code>` 的路徑卻由 `_voice_once` 和新的 `_voice_seen` 各組一次。之後改其中一邊,決策列就會重推,或永遠被當成沒推過。
- 最小改法:抽一支 `_voice_path(session_id, code)`。

### F5 關閉開關的命名跟鄰居相反
severity: minor
blocking: 否
依據: file: `scripts/hooks/claude/stop-lint-hook.py:428`
引句:「if os.environ.get("LUMOS_COMMAND_NOTES") != "0":」

- 鄰居用 `LUMOS_STOP_LINT_OFF=1`、`LUMOS_STOP_BLOCK_OFF=1`,新掛鉤用 `LUMOS_COMMAND_NOTES=0`。
- 計劃第 107 行已寫明這個名字,但不在本次列的核可例外裡,所以仍列出。要保留就在計劃補一句為什麼不照 `_OFF=1`。

### F6 表態「沿用主程式取鎖的寫法」說法不對
severity: minor
blocking: 否
依據: file: `scripts/lumos:37447`
引句:「fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)」

- `scripts/lumos:37447` 是 `_kill_wait_new_second` 裡的 `time.sleep(0.05)`,在等下一秒,跟取鎖無關。
- 主程式取鎖用的是阻塞式 `flock(LOCK_EX)`(`scripts/lumos:3008`)。`scripts/lumos` 裡搜不到 `LOCK_NB`。
- 「非阻塞加輪詢」真正的先例是 `scripts/push_queue.py:251-262` 一帶。程式可以不改,表態的依據要改指那裡。
- `pop(0)` 那條屬實:`scripts/lumos:55992` 就是 `_wt_changed_nofilter` 裡的那一行,新檔是它的逐字複本。

### 三問

**1. 分層與依賴方向:對齊。**
- `_changedfiles.py` 是只給匯入的函式庫,依賴 `_hookshared`,跟 `_hookshared.py`、`_hookevent.py` 的放法一樣。
- 找 lumos 和查筆記都經由借來的 impact-hook,屬已核可例外。沒有別的跨層直呼。
- 手讀 `.git`、`commondir`、`worktrees/*/gitdir` 有先例(`scripts/lumos:52110`、`scripts/evidence_sparse.py:58`),不算第二種做法。
- `merge-claude-settings.py` 用固定字串跟主程式通訊。這跟 `MISSING_OBJECTS`/`_GIT_MISSING_MARK` 是同一種做法,而且 `test_command_notes.py:1503-1510` 有行為考題。

**2. 命名與錯誤處理:大致對齊,有三處不一致(F2、F3、F5)。**
- 預算、注入框、`_clean_path_env` 照逐字複本的慣例。
- 永遠離開碼 0,跟鄰居的 fail-open 一致(`deploy-verify-hook.py` 的 `entry`)。

**3. 第二種做法:有一處(F1),另有一處同檔重複(F4)。**
- 類別寫法(`Run`、`Say`、`Book`、`_Scan`)跟 `deploy-verify-hook.py` 的 `_Recorder` 相當,對齊。
- 檔案鎖在掛鉤裡是第一次出現,`push_queue.py` 有同形先例,掛鉤又匯入不到它,不列。
- `cat-file --batch` 的解析跟 `_nodehome_cat_blobs`(`scripts/lumos:68954`)同功能,但掛鉤匯入不到主程式,不列。
- 找根目錄各掛鉤本來就各寫一支(`stop-lint-hook.py:187`、`deploy-verify-hook.py:2375`),不列。
- 暫存資料夾與 7 天清理沿用 `_cache_dir_under_home`、`_stop_dir_ok`,餵 git 輸入沿用 `run_fed`,對齊。

**不對齊共 6 條,其中 major 1 條。** 其中 F6 是表態記錄的依據寫錯,不是程式寫法不一致。

實驗只在自己的暫存資料夾跑了一次,跑完已用字面路徑刪掉,沒有改 repo 裡任何檔。
