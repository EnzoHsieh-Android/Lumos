severity: major

### C1 管理介面回應讀到一半斷線會丟出未接的例外,結束碼變成 1(沒在工作)
severity: major
blocking: 是
引句:「return "ok", json.loads(resp.read().decode("utf-8"))」
file: `scripts/lumos:47263`
1. 輸入:port-forward 通了,管理介面只回一半的 body 就斷線。例如 `Content-Length: 500` 卻只送 10 個位元組,port-forward 中途斷掉也是這個樣子。
2. 路徑:`_dv_mgmt_get` 的 `resp.read()` 丟出 `http.client.IncompleteRead`。它繼承 `HTTPException`,不是 `OSError`。下面的 `except (urllib.error.URLError, OSError, ValueError)` 接不到,例外一路冒到 `main()`,沒有任何地方接它。
3. 後果:Python 以結束碼 1 收場,stderr 是 traceback,沒有收據。契約要求 kubectl 或管理介面失敗時回 2(驗不了,S21、S27),這裡卻回了 1(沒在工作)。叫用的 AI 會照 1 的指示去「退版」或「問人」,但其實只是連線斷了。
重現:用測試場地 `_DvLab`,把 HTTP 處理器換成上述半截回應,再跑 `python3.14 scripts/lumos deploy-verify start --context kind-lab --namespace dev --repo <假 repo>`。輸出是 `rc 1`,結尾為 `http.client.IncompleteRead: IncompleteRead(10 bytes read, 490 more expected)`,收據 0 張。`BadStatusLine` 等其他 `HTTPException` 子類走同一條路。
修法方向:`except` 補上 `http.client.HTTPException`。

### C2 驗收清單是深層巢狀 JSON 時,結束碼 1 加 traceback,不是「格式錯、結束碼 2」
severity: minor
blocking: 否
引句:「except (OSError, ValueError, UnicodeDecodeError) as e:」
file: `scripts/lumos:47087`
1. 輸入:`.lumos/deploy-checks.json` 內容是 20 萬個 `[`。
2. 路徑:`_dv_load_checklist` 的 `json.loads` 丟出 `RecursionError`。`RecursionError` 不是 `ValueError`,所以不會被接住。
3. 後果:`cmd_deploy_verify` 丟出未接的例外,結束碼是 1。S20 要求清單壞掉時回 2、印出錯欄位、不寫收據。同一個檔裡的 `_dv_read_pending` 已經接了 `RecursionError`,這裡漏了。`cmd_deploy_waive` 經 `_dv_explicit_nonprod` 也會走到同一個函式,放棄指令會一樣崩掉。
重現:用 `_DvLab("["*200000)` 跑 `run("start")`,得到 `EXC RecursionError`。
修法方向:`_dv_load_checklist` 的 `except` 補 `RecursionError`。

### C3 測試沒保護「結束碼 2 優先於 3」
severity: major
blocking: 是
引句:「for c in (1, 2, 3):」
file: `scripts/lumos:47051`(`_dv_combine`)
1. 改壞:把優先序改成 `(1, 3, 2)`。
2. 測試結果:`python3.14 scripts/test_lumos.py -k t_deploy_verify` 是 115 passed、0 failed。計劃 S27 的「多項結果不同時取 1、2、3、0 排最前」,`t_deploy_verify_error_classes` 沒有 2 與 3 同時出現的案例。
3. 真實路徑:Deployment 還在進行(3),同時 `kubectl get scaledobject` 以怪錯誤失敗(2)。真程式回 2;改壞版會回 3,等於把「驗不了」說成「再等等」。
4. 驗證:真程式跑該劇本,輸出 `(2, '…部署還在進行…\n驗不了:kubectl get scaledobject order-worker:boom unexpected\n')`。改壞版整套綠,我當作該條款的唯一守衛失效。「改壞版回 3」是由整套綠推出的,我沒有另外單獨跑出改壞版的輸出。
重現:copy 了 scripts 目錄,把該行改成 `(1, 3, 2)` 後整套 115 passed、0 failed。

### C4 漂移比對遇到名字含「.」的資源,印出被截掉的名字
severity: minor
blocking: 否
引句:「cur, changed = f"{kind_name.lower()}/{parts[-1]}", []」
file: `scripts/lumos:47378`
1. 輸入:Deployment 叫 `my.app`(K8s 允許),`kubectl diff` 檔名是 `apps.v1.Deployment.dev.my.app`。
2. 路徑:`base.split(".")` 之後取 `parts[-1]`,得到 `app`。
3. 後果:訊息印「有差異的資源:deployment/app」,指到不存在的資源。只影響顯示,不影響結束碼。
重現:`_DvLab` 加 `diff` 劇本,輸出 `…有差異的資源:deployment/app`。

### C5 `uid` 比對與 `da < 0` 兩處的測試沒有獨立判準
severity: minor
blocking: 否
引句:「if dp < 0 or da < 0:」
file: `scripts/lumos:47537`
1. `_dv_owned_by` 的 `uid` 比對:把 `and (uid is None or not o.get("uid") or o.get("uid") == uid)` 整段拿掉,`t_deploy_verify_rollout_incomplete` 仍然 14 passed。同名 Deployment 刪掉重建後,舊 ReplicaSet 的 Pod 會被算成「目前版本」。
2. `da < 0` 這半邊:把 `if dp < 0 or da < 0:` 改成 `if dp < 0:`,整套 115 passed。處理數倒退的案例(S22)沒測到。
3. 兩處都講得出具體改壞,但被保護的行為窄、少見,所以標 minor。

### 其他標 ⚠、不算 finding 的
- ⚠ 計劃 S19 與 S27 互相打架:revision 不同時 `return 3` 發生在結果合成之前,同時有 1 的結果(例如某個宣告的 Deployment 不見了)會被吞掉,只回 3 且不印原因。S19 明寫這樣做,重跑 `start` 就會得到 1,可救,我照 S19 不標。
- ⚠ 多佇列時,A 有流量、B 有積壓而且消費者數大於 0 但沒有處理,整體回 0。S3 明寫「只有部分佇列兩個增量都是 0 時不得因此判沒過」,屬設計取捨,我實跑確認了這個行為(`E4` 回 0),不標。
- ⚠ 宣告了 Deployment、沒宣告佇列與擴展規則,而 `spec.replicas` 是 0 時,`start` 回 0 並寫 `pass` 收據(實跑確認)。計劃沒有規定這種情形,留給編排者決定要不要補條款。
- 刪掉 `all_idle` 判定裡的 `not any(c == 2 ...)` 後整套照綠。這是等價改動:`step_numbers` 失敗時 `step_queues` 已先 return,該條件不會獨立成立。不標。

### pitfalls 檢核清單 5 條
1. 併發類,`hook:87` 的 `global _BUDGET_START`:單程序單次執行的預算起點,在這個 repo 判範圍外,誤報。
2. `hook:962` 的 `open(f, "rb")` 在 `with` 內:誤報。
3. `hook:1082` 的 `os.open`:`finally: os.close(fd)` 確定收掉,誤報。
4. `hook:1186` 的 `_read_text` 也是 `with open`:誤報。
5. `scripts/lumos:47262` 附近的 `opener.open`:`with` 收掉連線。真隱患不在資源,而是例外沒接全,即 C1。

### 圖譜固定席
這次沒附固定席節點(鏡頭超時),不必逐條答。

### 角色鏡頭
- **be-api-compat(對外相容)**:新增子指令與新檔案(base、rcpt、pending),沒有舊格式要相容。`_KNOWN_GATES` 只加兩個閘名,不影響既有帳。基準檔多欄位時只用 `.get` 與型別檢查讀,往前相容沒問題。
- **be-authz(授權)**:這是本機 CLI,沒有端點。`--waive --pending <編號>` 可放棄別的會談的待驗收,`--context --namespace` 可放棄正式環境,都只靠理由文字和「要先問人」的提示。這屬於單人信賴原則的範圍外,不標。

臨時目錄已用指定的 `rm -rf` 清掉。

最高等級是 major:C1(管理介面讀一半斷線會變成結束碼 1)與 C3(「2 優先於 3」的條款沒有測試守衛)。
