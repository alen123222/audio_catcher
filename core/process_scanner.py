import psutil
from typing import List, Dict

class ProcessScanner:
    """系统进程扫描器，用于获取正在运行的播放器和应用"""

    # 常见音乐播放器及浏览器进程名
    KNOWN_PLAYERS = {
        "cloudmusic.exe": "网易云音乐",
        "qqmusic.exe": "QQ音乐",
        "kugou.exe": "酷狗音乐",
        "kuwo.exe": "酷我音乐",
        "spotify.exe": "Spotify",
        "foobar2000.exe": "foobar2000",
        "potplayer64.exe": "PotPlayer",
        "potplayermini64.exe": "PotPlayer",
        "vlc.exe": "VLC Media Player",
        "chrome.exe": "Google Chrome",
        "msedge.exe": "Microsoft Edge",
        "firefox.exe": "Firefox",
    }

    @staticmethod
    def get_audio_processes() -> List[Dict]:
        """获取可能播放音频的活动进程列表"""
        processes = []
        seen_names = set()

        for proc in psutil.process_iter(['pid', 'name', 'exe']):
            try:
                pinfo = proc.info
                pname = pinfo['name']
                if not pname:
                    continue

                pname_lower = pname.lower()

                # 优先匹配已知播放器
                is_known = pname_lower in ProcessScanner.KNOWN_PLAYERS
                display_name = ProcessScanner.KNOWN_PLAYERS.get(pname_lower, pname)

                # 去重同名子进程（仅展示首个主进程 PID）
                if pname_lower in seen_names and not is_known:
                    continue

                seen_names.add(pname_lower)

                processes.append({
                    'pid': pinfo['pid'],
                    'name': pname,
                    'display_name': display_name,
                    'is_player': is_known,
                    'exe': pinfo['exe'] or ''
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                pass

        # 已知播放器排在前面
        processes.sort(key=lambda x: (not x['is_player'], x['display_name'].lower()))
        return processes
