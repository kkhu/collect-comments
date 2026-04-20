"""
评论爬虫 Agent (CommentSpiderAgent) - Playwright 版本

负责:
- 协调各个模块完成评论爬取工作
- 自动化流程控制
- 网站类型检测
- 滚动加载评论

依赖:
- agents.spider_core: Playwright 浏览器
- agents.comment_parser: 评论解析
- agents.data_storage: 数据存储
"""

import time
from typing import Optional, List, Dict

from config.settings import DEFAULT_MAX_COMMENTS, DEFAULT_DELAY, DEFAULT_TIMEOUT, DEFAULT_MAX_SCROLLS
from agents.spider_core import SpiderCore
from agents.comment_parser import CommentParser
from agents.data_storage import DataStorage
from utils.logger import get_logger


logger = get_logger(__name__)


class CommentSpiderAgent:
    """
    评论爬虫主类
    
    协调整个爬取流程:
    1. 初始化浏览器
    2. 访问目标网页
    3. 滚动加载评论（Playwright 自动穿透 Shadow DOM）
    4. 解析评论
    5. 保存数据
    """
    
    def __init__(
        self,
        url: str,
        max_comments: int = DEFAULT_MAX_COMMENTS,
        timeout: int = DEFAULT_TIMEOUT,
        delay: int = DEFAULT_DELAY,
        headless: bool = True,
        proxy: str = None,
    ):
        """
        初始化爬虫 Agent
        
        Args:
            url: 目标网页 URL
            max_comments: 最大评论数，0 表示不限制
            timeout: 元素等待超时
            delay: 请求延迟
            headless: 无头模式
            proxy: 代理服务器
        """
        self.url = url
        self.max_comments = max_comments
        self.timeout = timeout
        self.delay = delay
        self.headless = headless
        self.proxy = proxy
        
        # 初始化子模块
        self.spider_core = SpiderCore(timeout, delay, headless, proxy)
        self.parser = CommentParser()
        self.storage = DataStorage()
        
        # 存储结果
        self.comments: List[Dict] = []
        self.topic_title: Optional[str] = None
        self.topic_date: Optional[str] = None
        self.max_scrolls = DEFAULT_MAX_SCROLLS

    def _detect_site_type(self) -> str:
        """检测网站类型"""
        if "youtube.com" in self.url:
            return "youtube"
        elif "twitter.com" in self.url or "x.com" in self.url:
            return "twitter"
        elif "bilibili.com" in self.url:
            return "bilibili"
        else:
            return "generic"

    def scrape_comments(self) -> List[Dict]:
        """
        执行评论爬取流程
        
        Returns:
            爬取到的评论列表
        """
        logger.info(f"Starting to scrape comments from: {self.url}")
        logger.info(f"Max comments: {self.max_comments}")
        
        # 初始化浏览器
        self.spider_core.init()
        
        try:
            # 访问目标网页
            self.spider_core.get(self.url)
            
            # 等待页面加载
            time.sleep(5)
            
            # 检测网站类型
            site_type = self._detect_site_type()
            logger.info(f"Detected site type: {site_type}")
            
            # 滚动加载评论
            self._scroll_and_load_comments()
            
            # 解析评论
            page = self.spider_core.page
            
            if site_type == "youtube":
                self.topic_title, self.topic_date, self.comments = self.parser.parse_youtube(page)
            else:
                logger.warning(f"Unsupported site type: {site_type}")
                return []
            
            # 限制评论数量
            if self.max_comments > 0 and len(self.comments) > self.max_comments:
                self.comments = self.comments[:self.max_comments]
                logger.info(f"Limited to {self.max_comments} comments")
            
            logger.info(f"Scraped {len(self.comments)} comments total")
            return self.comments
            
        except Exception as e:
            logger.error(f"Error scraping comments: {e}")
            raise
        finally:
            self.spider_core.close()

    def _scroll_and_load_comments(self):
        """
        滚动加载评论
        先点击展开评论区域，然后滚动加载更多
        """
        logger.info("Scrolling to load comments...")

        page = self.spider_core.page

        # 尝试先点击评论按钮展开评论
        comment_button_selectors = [
            "yt-formatted-string:has-text('Comments')",
            "a[href='#comments']",
            "#comments",
            "ytd-comments button"
        ]

        for selector in comment_button_selectors:
            try:
                btn = page.locator(selector)
                if btn.count() > 0:
                    btn.first.click()
                    logger.info(f"Clicked comment button: {selector}")
                    time.sleep(3)
                    break
            except:
                continue

        # 检查是否已有评论
        try:
            initial_elements = page.locator(">>> ytd-comment-thread-renderer")
            initial_count = initial_elements.count()
            logger.info(f"Initial comment elements: {initial_count}")

            if initial_count > 0:
                logger.info("Comments already loaded")
                return
        except:
            pass

        # 滚动加载
        for scroll_count in range(self.max_scrolls):
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            time.sleep(2)

            # 检查评论数量 - 使用穿透选择器
            try:
                elements = page.locator(">>> ytd-comment-thread-renderer")
                new_count = elements.count()
            except:
                new_count = 0

            logger.info(f"Scroll {scroll_count + 1}: found {new_count} comments")

            if new_count == 0:
                logger.info("No more comments to load")
                break

            if self.max_comments > 0 and new_count >= self.max_comments:
                logger.info(f"Reached max comments: {self.max_comments}")
                break

        logger.info(f"Finished scrolling")

    def save(self) -> str:
        """保存爬取的数据"""
        if not self.topic_title:
            self.topic_title = "Unknown"
        
        filepath = self.storage.save(self.url, self.topic_title, self.comments, self.topic_date)
        logger.info(f"Data saved to: {filepath}")
        return str(filepath)

    def export_to_json(self) -> str:
        """导出为 JSON"""
        return self.save()

    def export_to_csv(self, filepath: str):
        """导出为 CSV"""
        import pandas as pd
        
        df = pd.DataFrame(self.comments)
        df.to_csv(filepath, index=False, encoding="utf-8-sig")
        logger.info(f"Data exported to CSV: {filepath}")

    def get_summary(self) -> Dict:
        """获取爬取结果摘要"""
        return {
            "url": self.url,
            "topic_title": self.topic_title,
            "topic_date": self.topic_date,
            "total_comments": len(self.comments),
            "max_comments": self.max_comments,
        }


# 入口点
if __name__ == "__main__":
    agent = CommentSpiderAgent(
        url="https://www.youtube.com/watch?v=DmFdxaLgD70",
        max_comments=10
    )
    
    comments = agent.scrape_comments()
    print(f"\nScraped {len(comments)} comments")
    print(f"Topic: {agent.topic_title}")
    
    if comments:
        filepath = agent.save()
        print(f"Saved to: {filepath}")