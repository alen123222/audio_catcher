import os
import shutil
import subprocess
import sys

def remove_readonly(func, path, excinfo):
    import stat
    try:
        os.chmod(path, stat.S_IWRITE)
        func(path)
    except Exception:
        pass

def build():
    print("=== 开始构建 AudioCatcher 可执行文件 (.exe) ===")
    
    # 先关闭可能在后台运行的 AudioCatcher.exe 进程，解除文件锁定
    try:
        subprocess.run(["taskkill", "/F", "/IM", "AudioCatcher.exe"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass

    # 清理旧 dist 目录
    dist_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dist")
    if os.path.exists(dist_dir):
        try:
            shutil.rmtree(dist_dir, onerror=remove_readonly)
        except Exception as e:
            print(f"清理旧 dist 目录提示: {e}")

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--name=AudioCatcher",
        "--noconfirm",
        "--onedir",
        "--windowed",
        "--add-data=gui/style.qss;gui",
        "main.py"
    ]
    
    print(f"执行构建命令: {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=os.path.dirname(os.path.abspath(__file__)))
    
    if result.returncode == 0:
        print("\n[SUCCESS] 构建成功！")
        output_path = os.path.join(dist_dir, "AudioCatcher")
        print(f"打包文件输出位置: {output_path}")
    else:
        print("\n[FAILED] 构建失败，请检查上面输出的日志信息。")

if __name__ == "__main__":
    build()
