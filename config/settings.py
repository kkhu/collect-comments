"""
全局配置文件

包含:
- 路径配置
- 默认参数
- User-Agent 列表
- 日志配置

修改此文件可以全局修改爬虫行为
"""

import os
from pathlib import Path


# ==================== 路径配置 ====================

# 项目根目录
BASE_DIR = Path(__file__).resolve().parent.parent

# 数据输出目录（JSON 文件保存位置）
DB_DIR = BASE_DIR / "db"


# ==================== 默认参数 ====================

# 默认最大评论数
# 0 或负数表示不限制，爬取所有评论
# 正数表示限制评论数量
DEFAULT_MAX_COMMENTS = 0

# 最大滚动次数（防止无限滚动）
# 当无法加载更多评论时停止
DEFAULT_MAX_SCROLLS = 50

# 元素等待超时时间（秒）
DEFAULT_TIMEOUT = 30

# 请求延迟时间（秒）
# 两次请求之间的等待时间，防止过快被封
DEFAULT_DELAY = 2


# ==================== User-Agent 列表 ====================

# 随机选择 User-Agent 模拟不同浏览器
# 可以根据需要添加更多
USER_AGENTS = [
    # Chrome on Windows
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    
    # Chrome on macOS
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    
    # Firefox on Windows
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    
    # Safari on macOS
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15",
    
    # Chrome on Linux
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
]


# ==================== 日志配置 ====================

# 日志级别
# 可选: DEBUG, INFO, WARNING, ERROR, CRITICAL
LOG_LEVEL = "INFO"

# 日志格式
# %(asctime)s - 时间
# %(name)s - 模块名
# %(levelname)s - 日志级别
# %(message)s - 日志内容
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"