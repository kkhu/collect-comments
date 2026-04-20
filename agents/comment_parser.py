"""
评论解析模块 (CommentParser) - Playwright 版本

负责:
- 使用 Playwright 自动穿透 Shadow DOM
- 提取 YouTube 视频评论
- 通用评论解析

依赖:
- playwright: 浏览器自动化
"""

import re
import uuid
from typing import Optional, List, Dict

from playwright.sync_api import Page

from utils.logger import get_logger


logger = get_logger(__name__)


class CommentParser:
    """
    评论解析器
    
    在 Playwright 环境下运行，可以自动穿透 Shadow DOM
    
    数据字段:
    - topic_title: 视频/文章标题
    - topic_date: 视频发布日期
    - comment_time: 评论时间
    - content: 评论内容
    - author: 评论作者
    - likes: 点赞数
    - comment_id: 评论ID
    - parent_id: 父评论ID
    """
    
    def __init__(self):
        """初始化评论解析器"""
        pass

    def _clean_text(self, text: str) -> str:
        """清理文本中的 HTML 噪音"""
        import re
        text = re.sub(r'\s+', ' ', text)
        noise = [
            '顯示較少', '閱讀更多', '喜歡', '不喜欢', '回覆',
            'Show less', 'Read more', 'Like', 'Dislike', 'Reply',
            '不喜歡', '則回覆', '隱藏回覆', '已編輯'
        ]
        for n in noise:
            text = text.replace(n, '')
        # 移除 @username 时间等前缀
        text = re.sub(r'@\w+\s+', '', text)
        text = re.sub(r'\d+\s*日前\s*', '', text)
        text = re.sub(r'\d+\s*日?\s*前\s*', '', text)
        # 移除 "不", "229 则回覆" 等噪音
        text = re.sub(r'\s*不\s*$', '', text)
        text = re.sub(r'\s*\d+\s*則.*', '', text)
        # 移除点赞数 包括 K 单位, 纯数字
        text = re.sub(r'[\d,.]+\s*K\s*不', '', text, flags=re.I)
        text = re.sub(r'[\d,.]+\s*K\s*$', '', text, flags=re.I)
        text = re.sub(r'\s+\d+\s*不$', '', text)
        text = re.sub(r'\s+\d+$', '', text)
        text = text.replace('()', '')
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()
        return text.strip()

    def _extract_author(self, text: str) -> str:
        """从评论文本中提取作者名（@用户名）"""
        import re
        match = re.search(r'@(\w+)', text)
        if match:
            return match.group(1)
        return ""

    def _extract_likes(self, text: str) -> int:
        """从文本中提取点赞数"""
        import re
        # 匹配 "7K", "2.4K", "625", "1.2K" 等格式
        patterns = [
            r'([\d,.]+)\s*K(?=[^\d]|$)',  # 7K, 2.4K
            r'([\d]+)(?=\s*K\s*喜歡|\s*K\s*like)',  # 带单位K的点赞
            r'喜歡\s*([\d,.]+)',
            r'like\s*([\d,.]+)',
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.I)
            if match:
                num_str = match.group(1).replace(',', '')
                try:
                    if 'K' in text[match.start():match.start()+10]:
                        count = float(num_str) * 1000
                    else:
                        count = float(num_str)
                    return int(count)
                except:
                    pass
        return 0

    def _extract_time(self, text: str) -> str:
        """从文本中提取评论时间"""
        import re
        patterns = [
            r'(\d+\s*(日|天|周|月|年|小时|分钟|秒|day|week|month|year|hour|min|sec)\s*前?)',
            r'(\d+\s*(日|天|周|月|年|hour|day|week|month|year)\s*ago)'
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.I)
            if match:
                return match.group(1)
        return ""

    def parse_youtube(self, page: Page) -> tuple[Optional[str], Optional[str], list[dict]]:
        """
        解析 YouTube 视频评论（使用JavaScript穿透Shadow DOM）

        Args:
            page: Playwright 页面对象

        Returns:
            元组 (视频标题, 发布日期, 评论列表)
        """
        # 1. 获取视频标题
        topic_title = page.evaluate("""() => {
            const el = document.querySelector('#above-the-fold #title yt-formatted-string');
            return el ? el.textContent.trim() : '';
        }""") or "Unknown"
        topic_title = topic_title.replace(" - YouTube", "").strip()

        # 2. 获取视频发布日期
        topic_date = page.evaluate("""() => {
            const el = document.querySelector('#above-the-fold #bottom-row #info span:nth-child(3)');
            return el ? el.textContent.trim() : '';
        }""") or ""

        logger.info(f"Video title: {topic_title}, Date: {topic_date}")

        # 3. 使用 Playwright locator 获取评论数据（可穿透 Shadow DOM）
        comment_elements = page.locator("ytd-comment-thread-renderer")
        count = comment_elements.count()
        logger.info(f"Found {count} comment elements")

        comments_data = []
        for i in range(min(count, 50)):
            try:
                element = comment_elements.nth(i)
                # 使用 .first 避免 strict mode violation
                author_el = element.locator("#author-text span").first
                content_el = element.locator("#content-text").first
                time_el = element.locator("#published-time-text a").first
                likes_el = element.locator("#vote-count-middle").first

                author = author_el.text_content() if author_el.count() > 0 else ""
                content = content_el.text_content() if content_el.count() > 0 else ""
                time_text = time_el.text_content() if time_el.count() > 0 else ""
                likes_text = likes_el.text_content() if likes_el.count() > 0 else "0"

                comments_data.append({
                    "author": author,
                    "content": content,
                    "comment_time": time_text,
                    "likes": likes_text,
                    "index": i
                })
            except Exception as e:
                logger.warning(f"Error getting comment {i}: {e}")
                continue

        # 4. 清洗并构建评论列表
        comments: List[Dict] = []
        for cd in comments_data:
            # 处理author: 移除@前缀
            author = cd['author'].replace('@', '').strip()
            if not author:
                continue

            # 清洗content
            content = self._clean_text(cd['content'])
            if not content or len(content) < 5:
                continue

            # 清洗comment_time: 移除换行和多余空格
            import re
            comment_time = re.sub(r'\s+', ' ', cd['comment_time']).strip()

            # 转换likes为整数
            try:
                likes_str = cd['likes'].strip()
                if not likes_str:
                    likes = 0
                elif 'K' in likes_str.upper():
                    # 处理 K 格式: 7K -> 7000, 2.4K -> 2400
                    import re
                    match = re.search(r'([\d.]+)\s*K', likes_str, re.I)
                    if match:
                        num = match.group(1)
                        if '.' in num:
                            likes = int(float(num) * 1000)
                        else:
                            likes = int(num) * 1000
                    else:
                        likes = 0
                else:
                    likes = int(float(likes_str)) if likes_str else 0
            except:
                likes = 0

            comments.append({
                "topic_title": topic_title,
                "topic_date": topic_date,
                "comment_time": comment_time,
                "content": content[:500],
                "author": author,
                "likes": likes,
                "comment_id": str(cd['index']),
                "parent_id": None
            })

        logger.info(f"Parsed {len(comments)} comments from YouTube")
        return topic_title, topic_date, comments
        
    def parse_generic(self, page: Page, config: dict) -> list[dict]:
        """
        通用评论解析
        
        Args:
            page: Playwright 页面对象
            config: 配置字典
            
        Returns:
            评论列表
        """
        comments = []
        
        container_selector = config.get("comment_selector", ".comment-item")
        
        try:
            elements = page.locator(container_selector)
            count = elements.count()
            
            for i in range(count):
                try:
                    element = elements.nth(i)
                    text = element.text_content() or ""
                    
                    if text:
                        comments.append({
                            "topic_title": config.get("topic_title", ""),
                            "topic_date": config.get("topic_date", ""),
                            "comment_time": "",
                            "content": text[:500],
                            "author": f"User_{i+1}",
                            "likes": 0,
                            "comment_id": str(uuid.uuid4()),
                            "parent_id": None
                        })
                except:
                    continue
                    
        except Exception as e:
            logger.warning(f"Generic parsing failed: {e}")
        
        return comments