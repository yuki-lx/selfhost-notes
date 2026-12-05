#!/usr/bin/env python3
"""发布前脱敏体检：扫一个目录，发现敏感内容就非零退出。

用法：
    python3 scrub.py <目录> [<目录> ...]      # 逐个检查
    python3 scrub.py --all                    # 检查本脚本同级的 repos*/ 下所有 git 仓库

检查项：
  1. 凭据形态：GitHub token、sk-/AKIA 等、私钥块、token=/key= 长串、年龄/洋葱私钥文件名
  2. 网络身份：非白名单 IPv4、.onion 地址、本机绝对路径、用户目录、常见个人标识
  3. 文件名黑名单：id_rsa/id_ed25519/*.pem/*.key/*.age/subscriptions.txt/.env/凭据类
  4. 大文件：>5 MB 的非源码文件（多半是误提交的素材或二进制）
  5. git 历史：提交数 >1 视为可疑（本流程约定单提交，避免旧历史泄漏）

退出码：0 干净；1 有问题（列出文件:行:原因）。
"""
import os
import re
import subprocess
import sys
from pathlib import Path

# 允许出现的公网地址（公共 DNS / 广播 / 示例段）
IP_OK = {
    "0.0.0.0", "127.0.0.1", "255.255.255.255",
    "1.1.1.1", "8.8.8.8", "8.8.4.4", "9.9.9.9",
    "223.5.5.5", "223.6.6.6", "119.29.29.29", "114.114.114.114", "2.2.2.2", "1.0.0.1",
    "192.168.1.10", "10.0.0.1", "192.0.2.1",
}

CONTENT_RULES = [
    ("GitHub token", re.compile(r"\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}")),
    ("GitHub fine-grained token", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}")),
    ("云厂商 key", re.compile(r"\b(AKIA|ASIA)[A-Z0-9]{12,}\b")),
    ("API key 形态", re.compile(r"\bsk-[A-Za-z0-9]{16,}")),
    ("私钥块", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("疑似 token 参数", re.compile(r"(?i)[?&](token|access_token|key|secret)=[A-Za-z0-9._-]{16,}")),
    ("onion 地址", re.compile(r"\b[a-z2-7]{56}\.onion\b")),
    ("age 密文头", re.compile(r"^age-encryption\.org/v1", re.M)),
    ("绝对家目录", re.compile(r"/home/(?!user|runner|ubuntu\b)[a-z][a-z0-9_-]{1,20}/")),
    ("本机路径", re.compile(r"/root/|/sdcard/Download/DSH-Go|/data/data/[a-z]")),  # scrub-allow
    ("邮箱", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
]

# 这些文件/目录跳过内容扫描（二进制、字体）
SKIP_SUFFIX = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".ico", ".pdf",
               ".woff", ".woff2", ".ttf", ".otf", ".zip", ".gz", ".age", ".bin"}
BAD_NAMES = {"id_rsa", "id_ed25519", "id_ecdsa", "id_dsa", "subscriptions.txt",
             "hs_ed25519_secret_key", "credentials", ".env", "config.json.age"}

EMAIL_OK = re.compile(r"(users\.noreply\.github\.com|example\.(com|org)|@example\.com)$")


def check_content(path: Path, rel: str):
    problems = []
    try:
        text = path.read_text(encoding="utf-8", errors="strict")
    except (UnicodeDecodeError, OSError):
        return problems
    for lineno, line in enumerate(text.splitlines(), 1):
        if "scrub-allow" in line:      # 同行显式放行（文档里必须举例子时用）
            continue
        for name, rx in CONTENT_RULES:
            m = rx.search(line)
            if not m:
                continue
            hit = m.group(0)
            if name == "邮箱" and EMAIL_OK.search(hit):
                continue
            if name == "本机路径" and ".git" in rel:
                continue
            problems.append(f"{rel}:{lineno}: {name} -> {hit[:60]}")
    return problems


def check_ips(path: Path, rel: str):
    problems = []
    if path.suffix.lower() in SKIP_SUFFIX:
        return problems
    try:
        text = path.read_text(encoding="utf-8", errors="strict")
    except (UnicodeDecodeError, OSError):
        return problems
    rx = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
    for lineno, line in enumerate(text.splitlines(), 1):
        if "scrub-allow" in line:
            continue
        for ip in rx.findall(line):
            octets = [int(x) for x in ip.split(".")]
            if octets[0] in (127, 0, 10) or ip in IP_OK:
                continue
            if octets[0] == 192 and octets[1] == 168:
                continue  # 内网段本身不算泄漏，但会单独提示字符串 ctx
            problems.append(f"{rel}:{lineno}: 公网 IP -> {ip}")
    return problems


def check_repo(repo: Path) -> list[str]:
    problems = []
    for f in sorted(repo.rglob("*")):
        rel = str(f.relative_to(repo))
        if ".git" in rel.split(os.sep):
            continue
        if not f.is_file():
            continue
        if f.name in BAD_NAMES or f.suffix in {".pem", ".key", ".age", ".p12", ".pfx"}:
            problems.append(f"{rel}: 文件名在黑名单")
            continue
        size = f.stat().st_size
        if size > 5 * 1024 * 1024 and f.suffix.lower() not in {".c", ".py", ".md", ".txt"}:
            problems.append(f"{rel}: 大文件 {size/1048576:.1f} MB")
        if f.suffix.lower() in SKIP_SUFFIX or f.name == "LICENSE":
            continue
        problems += check_ips(f, rel)
        problems += check_content(f, rel)

    # git 历史：约定单提交
    try:
        n = subprocess.run(["git", "-C", str(repo), "rev-list", "--count", "HEAD"],
                           capture_output=True, text=True, timeout=30)
        count = int(n.stdout.strip() or 0)
        if count > 1:
            problems.append(f"{repo.name}: git 历史 {count} 个提交（约定单提交，旧历史可能泄漏）")
    except Exception:
        problems.append(f"{repo.name}: 不是 git 仓库或无法读取历史")

    # 未脱敏的二进制大文件直接提交
    return problems


def main():
    args = sys.argv[1:]
    if "--all" in args:
        root = Path(__file__).resolve().parent
        parents = sorted([p for p in root.iterdir()
                          if p.is_dir() and p.name.startswith("repos")])
        targets = [p for r in parents for p in sorted(r.iterdir()) if p.is_dir()]
    else:
        targets = [Path(a).resolve() for a in args]

    if not targets:
        print("用法: scrub.py <目录>... | --all")
        return 2

    total = 0
    for t in targets:
        problems = check_repo(t)
        if problems:
            print(f"\n✗ {t.name}  ({len(problems)} 项)")
            for p in problems[:40]:
                print("   ", p)
            if len(problems) > 40:
                print(f"    ... 还有 {len(problems)-40} 项")
            total += len(problems)
        else:
            print(f"✓ {t.name} 干净")

    print()
    if total:
        print(f"总共 {total} 项待处理 —— 不要推送。")
        return 1
    print(f"全部 {len(targets)} 个目录通过。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
