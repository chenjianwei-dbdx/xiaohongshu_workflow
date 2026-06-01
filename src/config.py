"""工作流配置。

敏感配置从环境变量读取，避免把 cookie 或 API key 写进仓库。
"""

import os


# Cookie 配置（用于采集和上传，如后续恢复采集功能再使用）
XHS_COOKIE = os.environ.get("XHS_COOKIE", "")

# MiniMax API 配置
MINIMAX_API_KEY = os.environ.get("MINIMAX_API_KEY", "")
MINIMAX_BASE_URL = os.environ.get("MINIMAX_BASE_URL", "https://api.minimaxi.com/v1")

# social-auto-upload 配置
SAU_PATH = os.environ.get("SAU_PATH", "/Users/cjwdsg/projects/social-auto-upload")
SAU_ACCOUNT = os.environ.get("SAU_ACCOUNT", "default")

# 保留给旧工具兼容
XHS_DOWNLOADER_PATH = os.environ.get("XHS_DOWNLOADER_PATH", "")
