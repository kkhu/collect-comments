"""
数据存储模块 (DataStorage)

负责:
- 将爬取的评论数据保存到 JSON 文件
- 按域名分类存储
- 自动生成文件名（标题+日期+自增序号）
- 数据去重和更新

依赖:
- json: 数据序列化
- pathlib: 路径操作
- urllib.parse: URL 解析
"""

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict

from config.settings import DB_DIR
from utils.logger import get_logger


logger = get_logger(__name__)


class DataStorage:
    """
    数据存储类
    
    负责将评论数据持久化到文件系统，支持:
    - JSON 格式存储
    - 按域名分类目录
    - 文件名自动生成规则
    - 增量更新
    
    存储结构:
        db/
        └── youtube.com/
            ├── 视频标题_2026-04_001.json
            └── 视频标题_2026-04_002.json
    """
    
    def __init__(self, db_dir: Path = DB_DIR):
        """
        初始化存储模块
        
        Args:
            db_dir: 存储根目录，默认使用配置中的 DB_DIR
        """
        self.db_dir = db_dir
        # 确保目录存在（递归创建）
        self.db_dir.mkdir(parents=True, exist_ok=True)

    def _sanitize_filename(self, name: str) -> str:
        """
        清理文件名
        
        移除文件名中不合法的字符:
        - Windows: \\ / : * ? " < > |
        
        Args:
            name: 原始文件名
            
        Returns:
            清理后的安全文件名
        """
        # 移除非法字符
        name = re.sub(r'[\\/:*?<>|]', '', name)
        # 去除首尾空白
        name = name.strip()
        # 限制长度（避免文件名过长）
        if len(name) > 50:
            name = name[:50]
        return name

    def _get_domain_dir(self, url: str) -> Path:
        """
        获取域名目录
        
        从 URL 中提取域名，创建对应的子目录
        
        Args:
            url: 目标网页 URL
            
        Returns:
            域名对应的目录路径
        """
        from urllib.parse import urlparse
        
        # 提取域名（如 www.youtube.com）
        domain = urlparse(url).netloc
        
        # 创建域名目录
        domain_dir = self.db_dir / domain
        domain_dir.mkdir(parents=True, exist_ok=True)
        
        return domain_dir

    def _generate_filename(self, topic_title: str) -> str:
        """
        生成文件名
        
        文件名格式: {标题}_{年月}_{自增序号}.json
        
        示例:
            - 首次保存: 视频标题_2026-04_001.json
            - 再次保存: 视频标题_2026-04_002.json
            
        Args:
            topic_title: 视频/文章标题
            
        Returns:
            生成的 JSON 文件名
        """
        # 生成日期字符串
        date_str = datetime.now().strftime("%Y-%m-%d")
        
        # 清理标题
        safe_title = self._sanitize_filename(topic_title)
        base_name = f"{safe_title}_{date_str}"
        
        # 检查已存在的文件
        domain_dir = self.db_dir
        existing = list(domain_dir.glob(f"{safe_title}_{date_str}_*.json"))
        
        if existing:
            # 找到最大序号
            max_num = 0
            for f in existing:
                # 从文件名中提取序号
                match = re.search(r'_(\d+)\.json$', f.name)
                if match:
                    max_num = max(max_num, int(match.group(1)))
            # 生成下一个序号
            return f"{base_name}_{max_num + 1:03d}.json"
        else:
            # 首次保存
            return f"{base_name}_001.json"

    def save(self, url: str, topic_title: str, comments: List[Dict], topic_date: str = None) -> Path:
        """
        保存评论到 JSON 文件
        
        保存格式:
        {
            "url": "视频URL",
            "topic_title": "视频标题",
            "topic_date": "视频发布日期",
            "crawled_at": "爬取时间(ISO格式)",
            "comment_count": 评论数量,
            "comments": [
                {
                    "comment_time": "...",
                    "content": "...",
                    "author": "...",
                    "likes": 0,
                    "comment_id": "...",
                    "parent_id": null
                },
                ...
            ]
        }
        
        Args:
            url: 视频/文章 URL
            topic_title: 视频/文章标题
            comments: 评论列表
            topic_date: 视频发布日期（可选）
            
        Returns:
            保存的文件路径
        """
        # 获取域名目录
        domain_dir = self._get_domain_dir(url)
        
        # 生成文件名
        filename = self._generate_filename(topic_title)
        filepath = domain_dir / filename
        
        # 从评论中提取 topic_date（如果没有传入）
        if topic_date is None and comments:
            topic_date = comments[0].get("topic_date", "")
        
        # 清理评论：移除 topic_title 和 topic_date（已提取到外层）
        cleaned_comments = []
        for c in comments:
            cleaned = {k: v for k, v in c.items() if k not in ("topic_title", "topic_date")}
            cleaned_comments.append(cleaned)
        
        # 构造数据结构
        data = {
            "url": url,
            "topic_title": topic_title,
            "topic_date": topic_date,
            "crawled_at": datetime.now().isoformat(),
            "comment_count": len(comments),
            "comments": cleaned_comments
        }
        
        # 写入 JSON 文件
        # ensure_ascii=False: 保留中文等非 ASCII 字符
        # indent=2: 格式化缩进，便于阅读
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Saved {len(comments)} comments to {filepath}")
        return filepath

    def save_single(self, comment: Dict, url: str, topic_title: str, 
                    date_str: Optional[str] = None) -> Path:
        """
        增量保存单条评论
        
        将一条评论追加到现有文件中
        
        Args:
            comment: 单条评论数据
            url: 视频/文章 URL
            topic_title: 视频/文章标题
            date_str: 日期字符串，默认今天
            
        Returns:
            保存的文件路径
        """
        # 处理日期
        if date_str is None:
            date_str = datetime.now().strftime("%Y-%m-%d")
        
        # 清理标题并获取域名目录
        safe_title = self._sanitize_filename(topic_title)
        domain_dir = self._get_domain_dir(url)
        
        # 文件名: 标题_日期.json
        filename = f"{safe_title}_{date_str}.json"
        filepath = domain_dir / filename
        
        # 如果文件已存在，读取现有数据
        existing_data = {}
        if filepath.exists():
            with open(filepath, "r", encoding="utf-8") as f:
                existing_data = json.load(f)
        
        # 追加新评论
        comments = existing_data.get("comments", [])
        comments.append(comment)
        
        # 重新保存
        data = {
            "url": url,
            "topic_title": topic_title,
            "crawled_at": datetime.now().isoformat(),
            "comment_count": len(comments),
            "comments": comments
        }
        
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        return filepath
