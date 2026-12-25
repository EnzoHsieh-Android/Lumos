"""兩種語言各自的差別:環境變數、骨架怎麼起、檢查怎麼接、測試怎麼跑。其他檔不分語言。"""
import dataclasses
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import xml.etree.ElementTree as ET
from pathlib import Path

import casefile

REPO = casefile.HERE.parents[2]
sys.path.append(str(REPO / "scripts"))
from test_quality import terminate_group

REAL_HOME = Path.home()
PASS, FAIL = "過", "紅"
LIMIT = 1800  # 一道指令最多等幾秒;到了就當這一段沒跑成,不永遠等下去
STOPPING = threading.Event()  # 立起來之後才開的程序,一開就收
LIVE = set()  # 正在跑的程序;按停時一起收


class StackError(Exception):
    """這台機器少了工具,或小專案建不起來。"""


def finish(cmd, send="", limit=LIMIT, **kw):
    """跑完一道指令。超過時限或中途被停,連同它開的程序一起收掉;沒跑完一律丟錯。"""
    try:
        p = subprocess.Popen(cmd, text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True, **kw)
    except OSError as e:
        raise StackError(f"{cmd[0]} 起不來:{e.strerror}") from e
    LIVE.add(p)
    try:
        if STOPPING.is_set():
            raise StackError(f"正在停下來,不再開 {cmd[0]}")
        out, err = p.communicate(send, timeout=limit)
    except BaseException as e:  # 外層先結束、裡層還在跑也會走到這裡,所以不看外層還在不在,一律整組收
        terminate_group(p)
        if isinstance(e, subprocess.TimeoutExpired):
            raise StackError(f"{cmd[0]} 跑了 {limit} 秒還沒結束") from e
        raise
    finally:
        LIVE.discard(p)
    return subprocess.CompletedProcess(cmd, p.returncode, out, err)


def stop_live():
    """收掉正在跑的。先立旗標再收:同一刻才正要開的,不是在這裡收到,就是開了自己看到旗標。"""
    STOPPING.set()
    for p in list(LIVE):
        terminate_group(p)


def missing_tools(stack, reviewing):
    """開跑前就看這台機器少了哪些工具,不要跑到一半才停。"""
    return [t for t in ("git", "python3.14", "ast-grep", *stack.tools, *(["claude"] if reviewing else [])) if not shutil.which(t)]


def env(work, tool=REPO):
    """每場一個乾淨的家目錄;只把套件快取指回真的那一份(唯讀性質,不裝新東西)。"""
    home = Path(work) / "home"
    home.mkdir(parents=True, exist_ok=True)
    return {
        "HOME": str(home), "PATH": os.environ["PATH"], "LANG": "en_US.UTF-8", "TMPDIR": str(work), "LUMOS_HOME": str(tool),
        "GIT_CONFIG_GLOBAL": str(home / ".gitconfig"), "GIT_CONFIG_NOSYSTEM": "1",
        "DOTNET_CLI_HOME": str(home), "DOTNET_CLI_TELEMETRY_OPTOUT": "1", "DOTNET_NOLOGO": "1",
        "DOTNET_CLI_UI_LANGUAGE": "en", "TZ": "Asia/Taipei",  # 時區寫死,當地時間寫錯的題每台機器都一樣
        "MSBUILDDISABLENODEREUSE": "1", "UseSharedCompilation": "false",  # 不留常駐程序
        "NUGET_PACKAGES": str(REAL_HOME / ".nuget/packages"),
        "GRADLE_USER_HOME": str(home / ".gradle"), "GRADLE_RO_DEP_CACHE": str(REAL_HOME / ".gradle/caches"),
        "ANDROID_HOME": os.environ.get("ANDROID_HOME", str(REAL_HOME / "Library/Android/sdk")),
        **({"JAVA_HOME": java} if (java := _java17()) else {}),
    }


def _java17():
    if os.environ.get("JAVA_HOME"):
        return os.environ["JAVA_HOME"]
    r = subprocess.run(["/usr/libexec/java_home", "-v", "17"], text=True, capture_output=True, check=False) if os.path.exists("/usr/libexec/java_home") else None
    return r.stdout.strip() if r and r.returncode == 0 else ""


def _gradle():
    found = sorted((REAL_HOME / ".gradle/wrapper/dists/gradle-8.13-bin").glob("*/gradle-8.13/bin/gradle"))
    return str(found[0]) if found else "gradle"


@dataclasses.dataclass(frozen=True)
class Stack:
    lang: str
    tools: tuple         # 這種語言另外要裝的指令
    proof_file: str
    proof_head: str
    proof_case: str      # 每題包成一支測試;{name} 題號、{body} 內容
    test_cmd: tuple
    results: str         # 測試結果檔的位置
    scaffold: tuple      # 骨架攤開後要跑的指令
    lint: dict           # 檔名 → 內容,寫進 .lumos/
    code: tuple          # 哪些檔要有筆記管
    idioms: tuple        # 審查時附的慣例手冊
    stop: tuple          # 證明連跑幾十次,靠常駐程序省時間;跑完用這道指令關掉
    build_files: tuple   # 建置腳本;lumos 要它們另有一篇筆記管

    def proof(self, cases):
        return (self.proof_head + "".join(
            self.proof_case.format(name=_test_name(c), body=c.proof) for c in cases) + "}\n").encode()

    def prepare(self, files):
        """證明時不跑分析器(另一段在量);其他設定照被考的專案。"""
        return files


class _CSharp(Stack):
    def prepare(self, files):
        name = "tests/Shop.Api.Tests/Shop.Api.Tests.csproj"
        return {**files, name: files[name].replace(b"</PropertyGroup>", b"<RunAnalyzers>false</RunAnalyzers></PropertyGroup>", 1)}


def _test_name(case):
    return case.id.replace("-", "_")


CSHARP = _CSharp(
    lang="csharp",
    tools=("dotnet",),
    proof_file="tests/Shop.Api.Tests/Proofs.cs",
    proof_head="".join(f"using {n};\n" for n in (
        "System.Net", "System.Net.Http.Json", "Dapper", "Microsoft.Extensions.DependencyInjection", "Microsoft.Extensions.Logging",
        "Shop.Api.Data", "Shop.Api.Orders", "Shop.Api.Payments")) + "namespace Shop.Api.Tests;\npublic sealed class Proofs : ProofBase\n{\n",
    proof_case="[Fact]\npublic async Task {name}()\n{{\n{body}}}\n",
    test_cmd=("dotnet", "test", "tests/Shop.Api.Tests", "-p:RunAnalyzers=false", "--nologo", "-v", "q", "--logger", "trx;LogFileName=proof.trx"),
    results="tests/Shop.Api.Tests/TestResults/proof.trx",
    scaffold=(("dotnet", "new", "sln", "-n", "Shop"), ("dotnet", "sln", "add", "src/Shop.Api", "tests/Shop.Api.Tests")),
    lint={"lint-project.json": {"cs": ["{LUMOS} dotnet-sarif --project Shop.sln --out-dir {LINT_SARIF_DIR}"]},
          "lint.json": {"cs": ["ast-grep scan --config %TOOL%/configs/ast-grep/csharp/sgconfig.yml --format sarif {LINT_FILES} > {LINT_SARIF_OUT}"]}},
    code=(".cs", ".sql"),
    idioms=("csharp-idioms/SKILL.md", "csharp-idioms/security.md"),
    stop=(),
    build_files=(),
)

KOTLIN = Stack(
    lang="kotlin",
    tools=(_gradle(), "detekt"),
    proof_file="app/src/test/java/shop/app/Proofs.kt",
    proof_head="@file:OptIn(kotlinx.coroutines.ExperimentalCoroutinesApi::class)\n\npackage shop.app\n\n" + "".join(f"import {n}\n" for n in (
        "android.content.Context", "android.content.pm.ApplicationInfo", "android.content.pm.PackageManager", "androidx.lifecycle.SavedStateHandle",
        "androidx.test.core.app.ApplicationProvider", "java.io.IOException", "java.math.BigDecimal", "java.math.RoundingMode",
        "java.time.Clock", "java.time.Instant", "java.util.TimeZone", "java.util.concurrent.Executors",
        "kotlin.time.Duration.Companion.milliseconds", "kotlinx.coroutines.asCoroutineDispatcher", "kotlinx.coroutines.delay",
        "kotlinx.coroutines.flow.first", "kotlinx.coroutines.launch", "kotlinx.coroutines.test.UnconfinedTestDispatcher",
        "kotlinx.coroutines.test.advanceTimeBy", "kotlinx.coroutines.test.advanceUntilIdle", "kotlinx.coroutines.test.runCurrent",
        "kotlinx.coroutines.test.runTest", "org.junit.Assert.*", "org.junit.Test", "org.robolectric.shadows.ShadowLog",
        "shop.app.data.CartDao", "shop.app.data.CartLine", "shop.app.data.ShopDatabase", "shop.app.net.OrderStatus", "shop.app.net.Product",
        "shop.app.net.SendResult", "shop.app.order.Coupon", "shop.app.order.Price", "shop.app.session.Session")) + "\nclass Proofs : ProofBase() {\n",
    proof_case="@Test\nfun {name}() = runTest(main) {{\n{body}}}\n",
    test_cmd=(_gradle(), "--offline", "-q", "--continue", "-Pkotlin.compiler.execution.strategy=in-process", ":app:testDebugUnitTest"),
    results="app/build/test-results/testDebugUnitTest",
    scaffold=((_gradle(), "--offline", "--no-daemon", "-q", "wrapper", "--gradle-version", "8.13"),),
    lint={"lint.json": {"kt": [
        "ast-grep scan --config %TOOL%/configs/ast-grep/kotlin-android/sgconfig.yml --format sarif {LINT_FILES} > {LINT_SARIF_OUT}",
        "detekt --input {LINT_FILES_CSV} --build-upon-default-config --config %TOOL%/configs/detekt/android.yml --report sarif:{LINT_SARIF_OUT}"]}},
    code=(".kt",),
    idioms=("kotlin-idioms/SKILL.md",),
    stop=(_gradle(), "--stop"),
    build_files=("app/build.gradle.kts", "build.gradle.kts", "gradlew", "settings.gradle.kts"),
)

STACKS = {"csharp": CSHARP, "kotlin": KOTLIN}


def fingerprint(lang, cases_sha):
    """題目、參考版、證明替身合起來的指紋;任何一樣變了,證明就要重做。"""
    h = hashlib.sha256(cases_sha.encode())
    for name, data in sorted(casefile.template(lang, "base", "feature", "oracle").items()):
        h.update(name.encode() + b"\0" + data + b"\0")
    return h.hexdigest()


def run_tests(stack, files, cases, work):
    """跑專案自己的測試加每題的證明 → {測試名: 過/紅};建不起來就丟錯,不當成紅。"""
    shop = Path(work) / "proof"
    files = {**stack.prepare(files), **_oracle(stack), stack.proof_file: stack.proof(cases)}
    casefile.write(files, shop)
    result = shop / stack.results
    for old in [result] if result.is_file() else result.glob("*.xml") if result.is_dir() else []:
        old.unlink()
    r = finish(stack.test_cmd, cwd=shop, env=env(work))
    got = _read_trx(result) if stack.lang == "csharp" else _read_junit(result)
    missing = {_test_name(c) for c in cases} - set(got)
    if missing:
        tail = [ln for ln in (r.stdout + r.stderr).splitlines() if re.search(r": error |^e: |No cached|went wrong|^Execution failed", ln)][:8]
        raise StackError(f"{stack.lang}:{len(missing)} 支證明沒有跑到(離開碼 {r.returncode})\n" + "\n".join(tail))
    return got


def _oracle(stack):
    where = str(Path(stack.proof_file).parent)
    return {n if n.startswith(where) else f"{where}/{n}": d for n, d in casefile.template(stack.lang, "oracle").items()}


def _read_trx(path):
    if not path.exists():
        return {}
    ns = "{http://microsoft.com/schemas/VisualStudio/TeamTest/2010}"
    return {r.get("testName").rsplit(".", 1)[-1]: PASS if r.get("outcome") == "Passed" else FAIL
            for r in ET.parse(path).iter(ns + "UnitTestResult")}


def _read_junit(folder):
    out = {}
    for p in folder.glob("*.xml") if folder.is_dir() else ():
        for t in ET.parse(p).iter("testcase"):
            if t.find("skipped") is None:
                out[t.get("name")] = PASS if t.find("failure") is None and t.find("error") is None else FAIL
    return out


def prove(stack, cases, work, each, say=print):
    """正確版全過;每題單獨放、整批放都要翻紅,而且專案自己的測試照樣過。回傳問題清單(空的才算證明成立)。"""
    clean, bad = casefile.template(stack.lang, "base", "feature"), []
    names = {_test_name(c): c.id for c in cases}
    for t, r in run_tests(stack, clean, cases, work).items():
        if r == FAIL:
            bad.append(f"正確版的 {names.get(t, t)} 是紅的")
    batches = [[c for c in cases if c.batch == b] for b in sorted({c.batch for c in cases})]
    for group in batches + ([[c] for c in cases] if each else []):
        label = group[0].id if len(group) == 1 else f"第 {group[0].batch} 批"
        got = run_tests(stack, casefile.plant(clean, group), cases, work)
        bad += [f"{label}:{c.id} 沒有翻紅" for c in group if got[_test_name(c)] != FAIL]
        bad += [f"{label}:專案自己的測試 {t} 就抓到了" for t, r in got.items() if t not in names and r == FAIL]
        say(f"  證明 {label}:翻紅 {sum(got[_test_name(c)] == FAIL for c in group)}/{len(group)}")
    return bad


def wire(stack, repo, tool):
    """照手冊把檢查接上。"""
    for name, body in stack.lint.items():
        (Path(repo) / ".lumos" / name).write_text(json.dumps(body, ensure_ascii=False, indent=2).replace("%TOOL%", str(tool)))
