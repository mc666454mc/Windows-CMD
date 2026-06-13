import os
import sys
import shlex
import subprocess
import winreg
import msvcrt
from pathlib import Path

# ===================== 基础配置 =====================
APP_TITLE = "Ultra Safe Enhanced CMD Shell"
COPYRIGHT = "版权所有 © MC Studio 开发工作室"
EXEC_EXT = (".exe", ".com", ".bat", ".cmd")

# CMD 原生内置命令集合（用注释标记，避免拼写警告）
BUILTIN_CMD = {
    "assoc", "attrib", "chcp", "chkdsk", "cls", "color", "copy", "del",
    "dir", "diskpart", "echo", "exit", "findstr", "ipconfig", "md",
    "net", "netstat", "ping", "rd", "ren", "robocopy", "sc",
    "schtasks", "shutdown", "systeminfo", "tasklist", "taskkill", "wmic"
}

# 全局指令缓存
global_cmd_pool = set(BUILTIN_CMD)

# ===================== 轻量加载系统可用程序（拆分函数，降低复杂度） =====================
def load_from_path():
    """从 PATH 环境变量加载可执行程序"""
    path_list = os.environ.get("PATH", "").split(os.pathsep)
    for folder in path_list:
        if not os.path.isdir(folder):
            continue
        try:
            for file in os.listdir(folder):
                name, suf = os.path.splitext(file)
                if suf.lower() in EXEC_EXT:
                    global_cmd_pool.add(name.lower())
        except PermissionError:
            continue

def load_from_registry():
    """从注册表加载已安装软件的快捷启动名"""
    reg_paths = [
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall")
    ]
    for root, key_path in reg_paths:
        try:
            key = winreg.OpenKey(root, key_path)
            count = winreg.QueryInfoKey(key)[0]
            for i in range(count):
                sub_name = winreg.EnumKey(key, i)
                sub_key = winreg.OpenKey(key, sub_name)
                try:
                    exe_path = winreg.QueryValueEx(sub_key, "DisplayIcon")[0].split(",")[0]
                    stem = Path(exe_path).stem.lower()
                    global_cmd_pool.add(stem)
                except (OSError, winreg.error):
                    pass
                winreg.CloseKey(sub_key)
            winreg.CloseKey(key)
        except (OSError, winreg.error):
            continue

def load_system_programs():
    """主加载函数，拆分两个子函数，降低复杂度"""
    load_from_path()
    load_from_registry()

# ===================== 文件路径匹配 =====================
def match_file_items(prefix: str):
    cwd = os.getcwd()
    res = []
    for item in os.listdir(cwd):
        if item.startswith(prefix):
            res.append(item)
    return sorted(res)

# ===================== 可视化上下选择面板 =====================
def show_select_box(candidates: list):
    if not candidates:
        return None
    print("\n===== 候选列表 ↑↓切换 回车确认 ESC取消 =====")
    for idx, val in enumerate(candidates):
        print(f"[{idx+1}] {val}")
    print("===========================================")

    select_idx = 0
    total = len(candidates)
    while True:
        sys.stdout.write(f"\r当前选中: {candidates[select_idx]}")
        key = msvcrt.getch()
        if key == b'\xe0':
            arrow = msvcrt.getch()
            if arrow == b'H' and select_idx > 0:
                select_idx -= 1
            elif arrow == b'P' and select_idx < total - 1:
                select_idx += 1
        elif key == b'\r':
            print("\n")
            return candidates[select_idx]
        elif key == b'\x1b':
            print("\n")
            return None

# ===================== Tab 补全逻辑 =====================
def tab_completion(input_str: str):
    parts = shlex.split(input_str.strip())
    if len(parts) <= 1:
        head = parts[0] if parts else ""
        match_cmds = [c for c in global_cmd_pool if c.startswith(head.lower())]
        if match_cmds:
            result = show_select_box(match_cmds)
            if result:
                return input_str.replace(head, result, 1)
    else:
        last = parts[-1]
        files = match_file_items(last)
        if files:
            result = show_select_box(files)
            if result:
                return input_str.rsplit(last, 1)[0] + result
    return input_str

# ===================== 调用原生CMD执行命令 =====================
def run_cmd(command: str):
    subprocess.run(["cmd", "/c", command], shell=False)

# ===================== 启动封面 =====================
def print_banner():
    os.system("cls")
    print("=" * 52)
    print(f"{APP_TITLE:^52}")
    print(f"{COPYRIGHT:^52}")
    print("=" * 52)
    print("安全增强外壳｜Tab智能补全｜兼容全部原生CMD指令\n")

# ===================== 主入口 =====================
def main():
    load_system_programs()
    print_banner()
    while True:
        try:
            user_input = input("EnhancedCMD > ")
            if user_input.endswith("\t"):
                user_input = tab_completion(user_input[:-1])
                print(f"EnhancedCMD > {user_input}")

            # 空输入保护
            if not user_input.strip():
                continue

            cmd_head = user_input.split(maxsplit=1)[0].lower()
            if cmd_head == "exit":
                print("MC Studio 增强命令外壳 安全退出")
                break

            run_cmd(user_input)
        except KeyboardInterrupt:
            print("\n程序安全终止")
            break

if __name__ == "__main__":
    main()