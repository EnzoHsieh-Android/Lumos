#!/bin/sh
# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# lumos iOS 端到端驗收:在一台開著的模擬器上依序建 App、裝上、跑 Maestro flow、截圖比對,
# 每一步寫進 .lumos/artifacts/ios/<run-id>/steps.json,最後交給 lumos android-e2e judge 判與寫查證紀錄(指令名兩個平台共用)。
# 不判過不過(判定在 lumos)、不開關模擬器。記憶體與效能要實體 iPhone 才驗得了,這裡沒有。
# 單一來源在工具鏈 scripts/templates/,消費專案照抄;規則單源 Projects/iOS端到端驗收_計劃。
# 用法:在專案根目錄跑 sh scripts/templates/ios-e2e-run.sh [--preflight] [挑法] [run-id]
#   --preflight:只做開跑前檢查(工作目錄、模擬器、工具、產物目錄有沒有被忽略、模擬器鎖),不碰 App
#   挑法(開發中按功能跑:不要求工作目錄乾淨、不寫整套的紀錄;開跑時與跑完都乾淨、HEAD 沒換時,
#   按情境的結果寫進這一版紀錄的 feature_runs。不給就整套跑、寫整套的紀錄):
#     --changed               看這次改到的檔,挑 e2e.features 對得到的功能
#     --feature <功能>[,…]    這些功能的全部使用情境
#     --case <功能.情境>[,…]   只跑這些使用情境
#   每次跑完都記進本機總表 .lumos/artifacts/ios/history.jsonl(lumos android-e2e history 看)
# 用哪台模擬器:環境變數 LUMOS_E2E_SIMULATOR(UDID)→ 設定的 e2e.simulator(名字)→ 剛好只開著一台;前一項有給就只看那一項
# 外部工具:xcrun、xcodebuild、xcode-select(Xcode)、MAESTRO(預設 maestro,要 2.12 以上);設定在 .lumos/macrobench.json 的 e2e 段
# 測試縮短與替換用:LUMOS_E2E_LONG_TIMEOUT(建置與 flow 的上限,預設 3600 秒)、
#   LUMOS_E2E_LOCK_DIR(模擬器鎖的目錄,預設 ~/.cache/lumos/ios-e2e-lock)、
#   LUMOS_E2E_STOP_GRACE(中斷時先送 TERM、等子程序自己收尾的秒數,寬限結束後一律對整組補 KILL,預設 60 秒)
# 回傳碼:跟 lumos android-e2e judge 一樣(0 寫了紀錄且通過、1 寫了紀錄但沒通過、2 沒寫);開跑前檢查沒過回 2 並印「擋下:」
# 跟 android-e2e-run.sh 共用的函式是照抄的(兩支都要單檔就能跑);測試比兩邊的語法樹,改一邊要連另一邊一起改。
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null || { echo "擋下:驗收腳本要 python3 3.11 以上(用了 -P)" >&2; exit 2; }
exec env -u PYTHONPATH PYTHONUTF8=1 PYTHONIOENCODING=utf-8 python3 -P - "$HERE" "$(pwd)" "$@" <<'PY'
import glob, hashlib, json, os, plistlib, re, shlex, shutil, signal, subprocess, sys, time
here, root = sys.argv[1], sys.argv[2]
argv = sys.argv[3:]
PREFLIGHT = "--preflight" in argv
PICK, FLAGS, rest, BAD, _i = {"--feature": [], "--case": []}, set(), [], [], 0
while _i < len(argv):   # --feature a,b / --feature=a,b;值缺了記成空字串,交給 lumos select 擋
    a = argv[_i]
    key = next((k for k in PICK if a == k or a.startswith(k + "=")), None)
    if key:
        if a == key:
            _i += 1
            a = argv[_i] if _i < len(argv) else ""
        else:
            a = a.split("=", 1)[1]
        PICK[key] += [b.strip() for b in a.split(",")] or [""]
    elif a == "--changed":
        FLAGS.add(a)
    elif a.startswith("-") and a != "--preflight":   # 打錯的旗標不准當成 run-id(會不帶挑法整套跑)
        BAD.append(a)
    elif a != "--preflight":
        rest.append(a)
    _i += 1
SELECTIVE = bool(PICK["--feature"] or PICK["--case"] or "--changed" in FLAGS)
SEL = None   # 按功能跑時,lumos android-e2e select 挑出來的東西(flows、visual)
EVIDENCE = False   # 這版 Maestro 認不認得現場那兩個旗標(開跑前檢查問 maestro test --help 決定)
run_id = rest[0] if rest else time.strftime("e2e-%Y%m%d-%H%M%S")
MAESTRO = os.environ.get("MAESTRO", "maestro")
MAESTRO_MIN = (2, 12)   # 更舊的在 Xcode 27 開不起模擬器上的 App(Maestro CHANGELOG 2.12.0)
LUMOS = os.path.join(here, "..", "lumos")
T_SHORT = 120
T_LONG = float(os.environ.get("LUMOS_E2E_LONG_TIMEOUT", "3600"))
GRACE = float(os.environ.get("LUMOS_E2E_STOP_GRACE", "60"))
LOCK_DIR = os.environ.get("LUMOS_E2E_LOCK_DIR") or os.path.join(os.path.expanduser("~"), ".cache", "lumos", "ios-e2e-lock")
GROUPS = []
INTERRUPTS = (signal.SIGTERM, signal.SIGHUP, signal.SIGQUIT)


def say(msg):
    """印到錯誤輸出;終端被關(EIO)或管線斷了(EPIPE)時不讓例外打斷收尾。"""
    try:
        print(msg, file=sys.stderr, flush=True)
    except (OSError, ValueError):
        try:   # 錯誤輸出已經斷了:換成 /dev/null,結束時清緩衝區才不會失敗、回傳碼變 120
            sys.stderr = open(os.devnull, "w")
        except OSError:
            pass


def die(msg):
    say(f"擋下:{msg}")
    sys.exit(2)


class Terminated(Exception):
    """收到 SIGTERM、SIGHUP 或 SIGQUIT:轉成例外,讓收尾寫下「中斷」再交給 judge。"""


def stop_listening():
    for s in INTERRUPTS + (signal.SIGINT,):
        signal.signal(s, signal.SIG_IGN)


def on_term(signum, frame):
    stop_listening()
    raise Terminated()


def on_int(signum, frame):
    stop_listening()
    raise KeyboardInterrupt()


def signal_group(p, sig):
    try:
        os.killpg(p.pid, sig)
    except (OSError, AttributeError):
        try:
            p.send_signal(sig)
        except OSError:
            pass


def kill_group(p):
    """整組收掉:先送 TERM、等最多 GRACE 秒讓它自己收尾(toolkit 靠 trap 清鎖),
    寬限結束(或領頭先退了)一律對整組補 KILL,同組裡不理 TERM 的成員也收掉。"""
    if p.poll() is None:
        signal_group(p, signal.SIGTERM)
        try:
            p.wait(timeout=GRACE)
        except subprocess.TimeoutExpired:
            pass
        except BaseException:   # 寬限中又被中斷(例如逾時路徑上還沒擋掉訊號):先補 KILL 再往上丟,不留孤兒
            signal_group(p, signal.SIGKILL)
            raise
    signal_group(p, signal.SIGKILL)   # 領頭已經退了也補一次:同組裡不理 TERM 的成員要靠這一下收掉


def run(cmd, timeout=T_SHORT, out=None, err=None, **kw):
    """回 (回傳碼, 標準輸出, 標準錯誤);out/err 給了檔案路徑就寫進檔(回傳的字串是空的)。
    逾時或執行不了回 (None, '', 原因)。每個子程序自成一個程序群組,逾時或被中斷時整組殺掉。"""
    fo = open(out, "w", encoding="utf-8") if out else subprocess.PIPE
    fe = open(err, "w", encoding="utf-8") if err else subprocess.PIPE
    try:
        try:
            p = subprocess.Popen(cmd, stdout=fo, stderr=fe, text=True, errors="replace", start_new_session=True, **kw)
        except OSError as e:
            return None, "", f"執行不了({e.strerror})"
        GROUPS.append(p)
        try:
            so, se = p.communicate(timeout=timeout)
            return p.returncode, so or "", se or ""
        except subprocess.TimeoutExpired:
            kill_group(p)
            try:
                p.communicate(timeout=10)
            except subprocess.TimeoutExpired:
                pass
            return None, "", f"逾時({timeout} 秒)"
        except BaseException:
            kill_group(p)
            raise
        finally:
            GROUPS.remove(p)
    finally:
        for f in (fo, fe):
            if f is not subprocess.PIPE:
                f.close()


def simctl(*args, timeout=T_SHORT):
    return run(["xcrun", "simctl", *args], timeout=timeout)


def lumos(*args, **kw):
    return run([sys.executable, LUMOS, *args], **kw)


def load_config():
    rc, out, err = lumos("macrobench", "--repo", root, "--check-config")
    if rc != 0:
        die((err or out).strip().removeprefix("擋下:") or "lumos macrobench --check-config 沒過")
    for ln in out.splitlines():
        if ln.startswith("提醒:"):   # 測試資料夾沒寫進 exclude:只提醒,照跑
            say(ln)
    try:
        cfg = json.load(open(os.path.join(root, ".lumos", "macrobench.json"), encoding="utf-8-sig"))
    except Exception as e:
        die(f".lumos/macrobench.json 讀不了:{e}")
    if not isinstance(cfg.get("e2e"), dict):
        die(".lumos/macrobench.json 沒有 e2e 段;照 lumos-android-evidence 技能的 ios-e2e.md〈第一次接入〉寫好再跑")
    if cfg["e2e"].get("platform") != "ios":
        die("這個專案的驗收設定不是 iOS 的(e2e.platform 沒寫 ios);改用 sh scripts/templates/android-e2e-run.sh")
    return cfg


def booted():
    """開著的 iOS 模擬器 → [{udid, name, runtime}];手錶、電視的不算。"""
    rc, out, err = simctl("list", "devices", "booted", "-j")
    if rc != 0:
        die(f"xcrun simctl 跑不起來({(err or out).strip()[:200] or f'回 {rc}'});裝好 Xcode、用 xcode-select 指到它再跑")
    try:
        groups = json.loads(out)["devices"]
        return [{"udid": d["udid"], "name": d["name"], "runtime": rt} for rt, ds in groups.items() if ".SimRuntime.iOS-" in rt
                for d in ds if d.get("state") == "Booted"]
    except (ValueError, KeyError, TypeError, AttributeError):
        die(f"xcrun simctl list devices booted -j 的輸出讀不懂:{out[:200]!r}")


def pick_simulator(e2e):
    """挑一台開著的:環境變數(UDID)→ 設定的名字 → 剛好一台。前一項有給就只看那一項,對不到不往下退
    (設定寫 iPhone 17、只開著 iPad 時不能拿 iPad 來跑)。"""
    devs, want, name = booted(), os.environ.get("LUMOS_E2E_SIMULATOR"), e2e.get("simulator")
    seen = "、".join(f"{d['name']}({d['udid']})" for d in devs)
    if not devs:
        die(f"沒有開著的 iOS 模擬器;先開一台:xcrun simctl boot {shlex.quote(name or 'iPhone 17')}(有哪些可以開:xcrun simctl list devices available)")
    if want:
        got = [d for d in devs if d["udid"] == want]
        if not got:
            die(f"LUMOS_E2E_SIMULATOR 指的 {want} 不在開著的 iOS 模擬器裡;開著的是 {seen}")
        if name and got[0]["name"] != name:
            die(f"LUMOS_E2E_SIMULATOR 指的那台是 {got[0]['name']},設定的 simulator 是 {name}:換一台,或改設定(基準圖要跟著重錄)")
        return got[0]
    got = [d for d in devs if d["name"] == name] if name else devs
    if len(got) == 1:
        return got[0]
    if name and not got:
        die(f"設定的 simulator 是 {name},開著的是 {seen};先開那一台:xcrun simctl boot {shlex.quote(name)}")
    if name:
        die(f"開著 {len(got)} 台都叫 {name}:{'、'.join(d['udid'] for d in got)};用環境變數 LUMOS_E2E_SIMULATOR=<UDID> 指定一台")
    die(f"開著 {len(got)} 台 iOS 模擬器,判不出要用哪一台:{seen};在 e2e 段寫 simulator(名字),或設 LUMOS_E2E_SIMULATOR=<UDID>")


def device_info(dev):
    """紀錄要的裝置欄:名字、系統版本與組建號、Xcode 版本;問不到的那一項是 None,不擋。"""
    info = {"kind": "simulator", "udid": dev["udid"], "name": dev["name"], "os": None, "os_build": None, "xcode": None}
    try:
        rt = next(r for r in json.loads(simctl("list", "runtimes", "-j")[1])["runtimes"] if r.get("identifier") == dev["runtime"])
        info.update(os=rt.get("version"), os_build=rt.get("buildversion"))
    except (ValueError, KeyError, TypeError, AttributeError, StopIteration):
        pass
    m = re.search(r"Xcode (\S+)\s+Build version (\S+)", run(["xcodebuild", "-version"])[1])
    if m:
        info["xcode"] = f"{m[1]} ({m[2]})"
    return info


def pid_alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def lock_path(serial):
    return os.path.join(LOCK_DIR, re.sub(r"[^A-Za-z0-9._-]", "_", serial))


def lock_holder(serial):
    """鎖裡記的程序編號還活著就回它,否則回 None(鎖不在、或記的程序已經不在了)。"""
    try:
        pid = int(open(lock_path(serial), encoding="utf-8").read().strip() or "0")
    except (OSError, ValueError):
        return None
    return pid if pid > 0 and pid != os.getpid() and pid_alive(pid) else None


def take_lock(serial):
    """裝置鎖放在工作目錄外,兩個工作樹對同一台裝置也擋得住;寫程序編號,記的程序已經不在就清掉接手。"""
    os.makedirs(LOCK_DIR, exist_ok=True)
    p = lock_path(serial)
    for _ in range(2):
        try:
            fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            holder = lock_holder(serial)
            if holder:
                die(f"裝置 {serial} 有另一次驗收在跑(程序 {holder});等它跑完再開")
            say(f"清掉上次留下的裝置鎖({p}:記的程序已經不在了)")
            try:
                os.unlink(p)
            except FileNotFoundError:
                pass
            continue
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(str(os.getpid()))
        return p
    die(f"裝置鎖 {p} 搶不到")


def drop_lock(p):
    try:
        if open(p, encoding="utf-8").read().strip() == str(os.getpid()):
            os.unlink(p)
    except OSError:
        pass


def clear_toolkit_lock(serial):
    """toolkit 的 .maestro/.lock-<序號>:確認沒有 visual-check.sh 程序在跑才清(它只在正常結束時自己刪)。"""
    lk = os.path.join(root, ".maestro", f".lock-{serial}")
    if os.path.islink(lk):
        die(f"{lk} 是符號連結,不是 toolkit 建的鎖;看過再手動處理")
    if not os.path.isdir(lk):
        return
    rc, out, _ = run(["pgrep", "-f", "visual-check.sh"])
    if rc == 0 and out.strip():
        die(f"有 visual-check.sh 正在跑({lk} 在用);等它跑完再開")
    shutil.rmtree(lk)
    say(f"清掉上次留下的 toolkit 鎖 {lk}")


def select():
    """按功能跑:叫 lumos android-e2e select 挑(--changed 的分岔點、對照表檢查都在那邊),挑不到就擋。"""
    args = ["android-e2e", "select", "--repo", root]
    for k, vs in PICK.items():
        for v in vs:
            args += [k, v]
    args += sorted(FLAGS)
    rc, out, err = lumos(*args)
    if rc != 0:
        die((err or out).strip().removeprefix("擋下:") or "lumos android-e2e select 沒挑到")
    try:
        return json.loads(out)
    except ValueError:
        die(f"lumos android-e2e select 的輸出讀不懂:{out[:200]!r}")


def flows_to_run(cfg):
    return SEL["flows"] if SEL is not None else cfg["e2e"]["flows"]


def screens_to_run(cfg):
    return SEL["visual"] if SEL is not None else (cfg["e2e"].get("visual") or [])


def check_maestro_version():
    """版本拆成數字比,不比字串(字串比會放過 2.9.0);它有時先印別的字,所以找整行是版本號的那一行。"""
    out = run([MAESTRO, "--version"])[1]
    got = re.findall(r"^\s*(\d+(?:\.\d+)+)\S*\s*$", out, re.M)
    if not got:
        die(f"讀不懂 {MAESTRO} --version 印的版本:{out.strip()[:200]!r};要 Maestro {'.'.join(map(str, MAESTRO_MIN))} 以上")
    if tuple(int(x) for x in got[-1].split(".")) < MAESTRO_MIN:
        die(f"Maestro 是 {got[-1]},要 {'.'.join(map(str, MAESTRO_MIN))} 以上才開得起新版模擬器上的 App;升級再跑(先列出來、人同意才裝)")


def preflight(cfg, udid, run_dir):
    """動 App 之前的檢查:run-id、工具、工作目錄、產物目錄、截圖素材、模擬器鎖。"""
    if run_id.lower() == "history.jsonl":   # 本機總表跟 run 目錄在同一層(macOS 預設不分大小寫)
        die("run-id 不能叫 history.jsonl(那是本機檢測總表的檔名,不分大小寫)")
    if not re.fullmatch(r"[A-Za-z0-9._-]+", run_id) or set(run_id) <= {"."}:
        die(f"run-id 只收英數字、點、底線與連字號,也不能只有點:{run_id!r}")
    if not shutil.which(MAESTRO):
        die(f"找不到 {MAESTRO};用環境變數 MAESTRO= 指定")
    check_maestro_version()
    global EVIDENCE
    EVIDENCE = maestro_has_evidence_flags()
    if not EVIDENCE:   # 不擋:帶了不認得的旗標每支 flow 都會紅,等於誤擋;只是紅燈時少一份現場
        say("提醒:這版 Maestro 的 maestro test 沒有 --test-output-dir 與 --debug-output,這次 flow 紅了不留 Maestro 現場與閃退紀錄")
    if not SELECTIVE:   # 按功能跑不寫整套的紀錄,開發中本來就有沒提交的改動,不要求工作目錄乾淨
        rc, out, err = lumos("android-e2e", "judge", "--repo", root, "--precheck")
        if rc != 0:
            die((err or out).strip().removeprefix("擋下:") or "工作目錄不能開跑")
    if os.path.exists(run_dir):
        die(f"run-id {run_id} 已經跑過了({os.path.relpath(run_dir, root)} 已存在);換一個 run-id(不給就用日期時間)")
    for rel in ("steps.json", "ui/x.xml", "visual/x/x.png", "logs/x.out"):
        if run(["git", "-C", root, "check-ignore", "-q", os.path.join(run_dir, rel)])[0] != 0:
            die(".lumos/artifacts/ 沒被 git 忽略;先在 .gitignore 加一行 .lumos/artifacts/ 再跑(截圖與報告可能含使用者資料)")
    app = cfg["e2e"]["app"].strip().rstrip("/")   # 建置前要清掉上次的(見 install):只清得起 git 忽略的產物。路徑經過捷徑時 git 也回非 0
    if run(["git", "-C", root, "check-ignore", "-q", os.path.join(app, "Info.plist")])[0] != 0:
        die(f"設定的 app({app})不是被 git 忽略的建置產物,或路徑經過捷徑;每次建置前會把它清掉,免得拿上次的舊 App 去驗。"
            "先把建置產物的資料夾加進 .gitignore,app 指到真的產物資料夾再跑")
    rc, out, _ = run(["git", "-C", root, "ls-files", "--", app])   # 忽略規則可能只蓋到 Info.plist,同資料夾還有進版控的檔
    if rc != 0 or out.strip():
        die(f"設定的 app({app})底下有進版控的檔;每次建置前會把整個資料夾清掉,app 要指到純粹的建置產物")
    screens = screens_to_run(cfg)
    for f in [".maestro/visual-check.sh", ".maestro/visual-env.sh"] * bool(screens) + [x for v in screens for x in (f".maestro/{v}.yaml", f".maestro/baseline/{v}.png")]:
        if not os.path.exists(os.path.join(root, f)):
            die(f"截圖要用的 {f} 不在;照 toolkit 的 README 裝好(--platform ios)、錄好基準圖再跑(要安裝先列出來、人同意才裝)")
    for f in [*flows_to_run(cfg), *(f".maestro/{v}.yaml" for v in screens)]:
        got = flow_app_id(os.path.join(root, f.strip()))
        if got not in (None, cfg["e2e"]["bundle_id"]):
            die(f"流程 {f} 開頭的 appId 是 {got},設定的 bundle_id 是 {cfg['e2e']['bundle_id']}:跑下去驗到的是另一個 App;"
                "兩邊改成一樣(流程中途要開別的 App,寫在那一步 launchApp 的 appId)")
    if screens and os.path.basename(MAESTRO) != "maestro":
        die(f"截圖工具包固定叫 maestro 這個名字,MAESTRO= 指的是 {MAESTRO};換成名字就叫 maestro 的那一份,截圖跟流程才用得到同一份")
    if screens and not re.search(r"^PLATFORM=[\"']?ios\b", open(os.path.join(root, ".maestro", "visual-env.sh"), encoding="utf-8", errors="replace").read(), re.M):
        die("截圖工具包不是 iOS 版(.maestro/visual-env.sh 的 PLATFORM 不是 ios);用它的 install.sh --platform ios 重裝")
    holder = lock_holder(udid)
    if holder:
        die(f"模擬器 {udid} 有另一次驗收在跑(程序 {holder});等它跑完再開")


def maestro_has_evidence_flags():
    """maestro test --help 列了現場那兩個旗標才帶(Projects/E2E紅燈現場與不穩帳_計劃〈一次 UI 流程多留什麼〉第 1 步)。"""
    rc, out, err = run([MAESTRO, "test", "--help"])
    text = (out or "") + (err or "")
    return rc is not None and "--test-output-dir" in text and "--debug-output" in text


def bundle_sha(app):
    """App 套件夾的雜湊:裡面每個檔與符號連結照路徑位元組排序,檔記「路徑、內容雜湊」,連結記「路徑、指向哪裡」。
    不記可執行權限:simctl install 會拿掉動態函式庫的那一位,記了的話 Xcode 專案永遠判成「裝上的跟建出來的不同」。
    不是資料夾、或讀到一半檔不見了 → None(判定那邊會說沒記全)。"""
    if not os.path.isdir(app):
        return None
    ents = []
    for d, ds, fs in os.walk(app):   # 不跟著連結走:指到資料夾的連結會出現在 ds
        ents += [os.path.relpath(os.path.join(d, x), app) for x in ds + fs if x in fs or os.path.islink(os.path.join(d, x))]
    h = hashlib.sha256()
    try:
        for rel in sorted(ents, key=os.fsencode):
            p = os.path.join(app, rel)
            if os.path.islink(p):
                kind, body = b"L", os.fsencode(os.readlink(p))
            else:
                kind = b"F"
                with open(p, "rb") as f:
                    body = hashlib.file_digest(f, "sha256").hexdigest().encode()
            h.update(kind + b"\0" + os.fsencode(rel) + b"\0" + body + b"\n")
    except OSError:
        return None
    return h.hexdigest()


def bundle_id_of(app):
    """建出來的 App 的識別碼;讀不到回 None。"""
    try:
        with open(os.path.join(app, "Info.plist"), "rb") as f:
            return plistlib.load(f).get("CFBundleIdentifier")
    except Exception:   # 不在、不是 plist、內容壞了:一律當讀不到,由呼叫端記成安裝沒成
        return None


def flow_app_id(path):
    """流程檔開頭那一段(指令前的 --- 之前)寫死的 appId;沒寫、用變數(${…})、讀不到都回 None(那時開哪個 App 由 Maestro 決定)。"""
    try:
        text = open(path, encoding="utf-8-sig", errors="replace").read()
    except OSError:
        return None
    # YAML 准許檔案開頭先寫一行 ---(前面只能有空行與註解);那一行不是設定與指令的分界
    text = re.sub(r"\A(?:[ \t]*(?:#[^\n]*)?\n)*---[ \t]*(?:#[^\n]*)?\n", "", text)
    head = re.split(r"^---\s*$", text, maxsplit=1, flags=re.M)[0]
    m = re.search(r"""^appId:[ \t]*(["']?)([^"'\s#]+)\1""", head, re.M)
    return m[2] if m and "${" not in m[2] else None


def installed_sha(udid, bid):
    rc, out, _ = simctl("get_app_container", udid, bid, "app")
    return bundle_sha(out.strip()) if rc == 0 and out.strip() else None


def now():
    import datetime
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def mark_red(run_dir):
    """剛看到紅:先交一次還沒跑完的結果,讓同一版先前的通過當下就作廢;之後被強制結束(來不及收尾)也留不住它。
    跑完再交的那次會取代這一筆。寫不成只提醒:收尾時還會再寫一次。"""
    _, _, err = lumos("android-e2e", "judge", run_dir, "--repo", root, *(["--no-record"] if SELECTIVE else []))
    if err.strip():
        say(f"提醒:看到沒過,但先前的通過還沒能作廢:{err.strip().splitlines()[-1].removeprefix('擋下:')}")


class Steps:
    """steps.json:每一步記回傳碼、時間、輸出存在哪、報告路徑;每記一步就整份原子寫回(被殺也留得下已經跑完的)。"""

    def __init__(self, run_dir, head, device):
        self.run_dir = run_dir
        self.data = {"schema": 1, "platform": "ios", "run_id": run_id, "start_head": head, "started": now(), "ended": None,
                     "interrupted": False, "device": device, "apk": {}, "steps": []}   # apk 欄沿用 Android 的名字,判定才是同一段
        if SEL is not None:
            self.data["selection"] = SEL   # judge 看到這欄就不寫整套的紀錄(只跑了一部分)
        # 有沒有沒提交的改動:跟開跑前檢查同一套規則(簿記檔不算),所以問 lumos,不自己列
        self.data["dirty"] = lumos("android-e2e", "judge", "--repo", root, "--precheck")[0] != 0
        os.makedirs(os.path.join(run_dir, "logs"), exist_ok=True)
        self.save()

    def save(self):
        p = os.path.join(self.run_dir, "steps.json")
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, p)

    def step(self, block, cmd, name=None, attempt=1, report=None, timeout=T_LONG, env=None):
        tag = "-".join(x for x in (block, name, str(attempt)) if x)
        out, err = (os.path.join(self.run_dir, "logs", f"{tag}.{k}") for k in ("out", "err"))
        rec = {"block": block, "name": name, "attempt": attempt, "started": now(), "stdout": out, "stderr": err, "report": report}
        rc, _, why = run(cmd, timeout=timeout, out=out, err=err, cwd=root, env=env)
        if rc is None:
            with open(err, "a", encoding="utf-8") as f:
                f.write(f"\n{why}\n")
        rec.update(rc=rc, ended=now())
        self.data["steps"].append(rec)
        self.save()
        # 記憶體判定沒達標時照樣回 0,所以每次都交;效能只提醒,不算紅
        if block == "stability_judge" or rc != 0 and block not in ("macrobench", "macrobench_judge"):
            mark_red(self.run_dir)
        return rc

    def fail(self, block, why):
        """不必叫外部指令就知道這一步沒成:照一步的樣子記下來,原因寫進錯誤輸出檔,判定會把它印出來。"""
        err = os.path.join(self.run_dir, "logs", f"{block}-1.err")
        with open(err, "w", encoding="utf-8") as f:
            f.write(why + "\n")
        self.data["steps"].append({"block": block, "name": None, "attempt": 1, "started": now(), "ended": now(), "stdout": None, "stderr": err, "report": None, "rc": 1})
        self.save()
        mark_red(self.run_dir)


def threshold_arg(th):
    """傳給 toolkit 的門檻寫成一般小數(toolkit 只收 ^[0-9]+(\\.[0-9]+)?$,不收科學記號)。"""
    return ("%.6f" % th).rstrip("0").rstrip(".")


def install(e2e, udid, st):
    """建置、核對識別碼、安裝 → 成不成。沒成就不往下跑:模擬器上可能還留著舊的 App,跑下去驗的是別的東西。
    建置前先清掉上次的 App 套件夾:build 接了管線會吃掉失敗、產物也可能放到別處,那時指令照樣回 0,不清就拿舊的去驗。"""
    app, bid = os.path.join(root, e2e["app"].strip()), e2e["bundle_id"]
    shutil.rmtree(app, ignore_errors=True)
    if os.path.lexists(app):
        st.fail("build", f"清不掉上次建的 {e2e['app']}:留著它就分不出這次有沒有真的建出來")
        return False
    if st.step("build", ["sh", "-c", e2e["build"]]) != 0:
        return False
    st.data["apk"]["built_sha256"] = bundle_sha(app)
    if st.data["apk"]["built_sha256"] is None:
        # 判定只轉印最後 200 字,所以寫短
        st.fail("install", f"建完找不到 App 套件夾 {e2e['app']}:產物放到別處、app 寫錯,或 build 接了管線把失敗吃掉(看這次產物的 logs/build-1.out)")
        return False
    got = bundle_id_of(app)
    if got is None:   # 真的 Xcode 建置失敗會留下半個套件夾(只有內嵌框架;2026-12-27 真跑)
        st.fail("install", f"建出來的 {e2e['app']} 讀不到識別碼、不是完整的 App:多半是 build 接了管線把失敗吃掉(看這次產物的 logs/build-1.out)")
        return False
    if got != bid:
        st.fail("install", f"建出來的 App 識別碼是 {got},設定的 bundle_id 是 {bid}:裝上去驗到的會是另一個 App")
        return False
    if st.step("install", ["xcrun", "simctl", "install", udid, app], timeout=T_SHORT * 5) != 0:
        return False
    st.data["apk"]["installed_sha256_before"] = installed_sha(udid, bid)
    st.save()
    return True


def accept(cfg, udid, st):
    e2e, rd = cfg["e2e"], st.run_dir
    if not install(e2e, udid, st):
        return
    os.makedirs(os.path.join(rd, "ui"), exist_ok=True)
    for f in flows_to_run(cfg):
        # flow 的「名」:跟 lumos 的 _e2e_flow_name 同一套規則(相對路徑去副檔名、/ 換 __);三邊要一起改
        name = re.sub(r"\.[^./]*$", "", f.strip().rstrip("/").removeprefix("./")).replace("/", "__")
        for attempt in (1, 2):
            rep = os.path.join(rd, "ui", f"{name}.try{attempt}.xml")
            ev = os.path.join(rd, "ui", f"{name}.try{attempt}")   # 這次嘗試的 Maestro 現場;通過的也留(第二次才過時,第一次的現場正是要看的)
            flags = ["--test-output-dir", ev, "--debug-output", os.path.join(ev, "debug"), "--flatten-debug-output"] if EVIDENCE else []
            rc = st.step("ui", [MAESTRO, "--udid", udid, "test", "--format", "junit", "--output", rep, *flags, f],
                         name=name, attempt=attempt, report=rep)
            # App 閃退時 Maestro 自己把紀錄放進現場;不去翻系統的閃退資料夾(那裡有別的 App 的)
            crash = sorted(glob.glob(os.path.join(glob.escape(ev), "**", "crash-report.txt"), recursive=True)) if rc != 0 else []
            st.data["steps"][-1]["evidence"] = {"dir": ev if EVIDENCE else None, "crash": crash[0] if crash else None}
            st.save()
            if rc == 0:
                break
    th = threshold_arg(e2e.get("visual_threshold", 99.5))
    # 工具包沒收到 DEVELOPER_DIR 時固定用 /Applications/Xcode.app;裝了兩套 Xcode 會跟這支用到不同套,所以明著給
    xcode = run(["xcode-select", "-p"])[1].strip() if screens_to_run(cfg) else ""
    # 工具包自己從 PATH 找 maestro:MAESTRO= 指到別份時才把那一份排最前面,截圖才跟流程用同一份(版本也只查過這一份);
    # 本來就是同一份就不動 PATH,免得同資料夾的別的工具(例如 java)蓋過使用者排在前面的
    path, mine, found = os.environ.get("PATH", ""), os.path.abspath(shutil.which(MAESTRO) or MAESTRO), shutil.which("maestro")
    if not found or os.path.realpath(found) != os.path.realpath(mine):
        path = os.pathsep.join([os.path.dirname(mine), path])
    env = dict(os.environ, PATH=path, THRESHOLD=th, MAESTRO_UDID=udid, **({"DEVELOPER_DIR": xcode} if xcode else {}))
    for v in screens_to_run(cfg):
        st.step("visual", ["sh", ".maestro/visual-check.sh", v, os.path.join(rd, "visual", v)], name=v, env=env)
    st.data["apk"]["installed_sha256_after"] = installed_sha(udid, e2e["bundle_id"])
    st.save()


def judge(run_dir):
    try:
        p = subprocess.run([sys.executable, LUMOS, "android-e2e", "judge", run_dir, "--repo", root, "--history"]
                           + (["--no-record"] if SELECTIVE else []), timeout=T_SHORT * 5)
    except subprocess.TimeoutExpired:
        say(f"擋下:lumos android-e2e judge 逾時({T_SHORT * 5} 秒);結果在 {run_dir},可以自己再跑一次 judge")
        return 2
    return p.returncode


def main():
    for s in INTERRUPTS:
        signal.signal(s, on_term)
    signal.signal(signal.SIGINT, on_int)
    global SEL
    if BAD:
        die(f"不認得的參數:{' '.join(BAD)}(認得 --preflight、--changed、--feature、--case;iOS 沒有效能與記憶體那兩塊,不收 --no-perf、--no-memory)")
    if len(rest) > 1:   # 例:--feature login home —— 第二個字會被當成 run-id、後面的被丟掉
        die(f"多出來的參數:{' '.join(rest[1:])}(run-id 只能給一個;多個功能或情境用逗號連起來,例 --feature login,home)")
    cfg = load_config()
    if SELECTIVE:
        SEL = select()
    dev = pick_simulator(cfg["e2e"])
    udid = dev["udid"]
    run_dir = os.path.join(root, ".lumos", "artifacts", "ios", run_id)
    preflight(cfg, udid, run_dir)
    if PREFLIGHT:
        print(f"開跑前檢查都過了(模擬器 {dev['name']},{udid})。")
        return 0
    lock = take_lock(udid)
    st = None
    try:
        clear_toolkit_lock(udid)
        head = run(["git", "-C", root, "rev-parse", "HEAD"])[1].strip()
        st = Steps(run_dir, head, device_info(dev))
        accept(cfg, udid, st)
    except (Terminated, KeyboardInterrupt):
        for p in list(GROUPS):
            kill_group(p)
        if st is None:
            drop_lock(lock)
            die("還沒開跑就被中斷,沒寫任何東西")
        st.data["interrupted"] = True
        say("驗收被中斷:寫下「中斷」、交給 judge 記成沒判完")   # say 印不出來也不丟例外,下面照樣落地、交給 judge
    finally:
        stop_listening()   # 收尾與 judge 期間不再接中斷:紀錄要寫完
        drop_lock(lock)
    st.data["ended"] = now()
    st.save()
    rc = judge(run_dir)
    return 2 if st.data["interrupted"] else rc


try:
    sys.exit(main())
except (Terminated, KeyboardInterrupt):   # 開跑前檢查途中就被中斷(開跑後的由 main 自己收尾)
    die("還沒開跑就被中斷,沒寫任何東西")
PY
