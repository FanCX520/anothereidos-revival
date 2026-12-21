#!/usr/bin/env python3
"""Interactive config setup for the AnotherEidos master auto-pull tool.

Run on the server:  python3 /opt/anothereidos-master-pull/setup_config.py

Prompts for email and password with hidden input (getpass), writes
config.json next to this script with mode 600 via an atomic replace,
then runs one pull immediately so success is visible right away.
The password is never printed, logged, or placed on a command line,
so it does not land in shell history or the process list.
Stdlib only.
"""
import getpass
import json
import os
import subprocess
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(BASE, "config.json")
PULLER = os.path.join(BASE, "master_pull_server.py")


def write_config(path, email, password, lang="zh"):
    """Write config JSON atomically with 0600 permissions. Returns path."""
    data = json.dumps({"email": email, "password": password, "lang": lang},
                      ensure_ascii=False).encode("utf-8")
    tmp = path + ".tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        os.write(fd, data)
        os.fsync(fd)
    finally:
        os.close(fd)
    os.chmod(tmp, 0o600)
    os.replace(tmp, path)
    os.chmod(path, 0o600)
    return path


def main():
    if not sys.stdin.isatty():
        print("setup_config.py needs an interactive terminal; run it directly in your SSH session", flush=True)
        return 2
    print("AnotherEidos master 自动拉取配置（密码隐藏输入，不会显示也不会进 shell 历史）")
    email = input("Habbit 邮箱: ").strip()
    if "@" not in email:
        print("邮箱看起来不对，已取消，未写入任何配置", flush=True)
        return 2
    password = getpass.getpass("Habbit 密码（输入时不显示）: ")
    if not password:
        print("密码为空，已取消，未写入任何配置", flush=True)
        return 2
    again = getpass.getpass("再输入一次密码确认: ")
    if again != password:
        print("两次密码不一致，已取消，未写入任何配置", flush=True)
        return 2
    write_config(CONFIG, email, password, "zh")
    print("配置已写入（权限 600），现在立即试拉一次…", flush=True)
    r = subprocess.run([sys.executable, PULLER])
    if r.returncode == 0:
        print("试拉成功。之后每天定时器会自动拉取，不用再管。", flush=True)
        return 0
    print("试拉未成功，配置已保存。错误原因见上方输出与 out/status.json，修正后重跑本脚本即可。", flush=True)
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
