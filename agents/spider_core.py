"""
爬虫核心模块 (SpiderCore) - Playwright 版本

负责:
- 初始化和管理 Playwright 浏览器
- 页面加载和导航
- 自动化等待和交互
- Shadow DOM 自动穿透

依赖:
- playwright: 浏览器自动化
"""

import random
import time
from typing import Optional

from playwright.sync_api import sync_playwright, Browser, Page, BrowserContext

from config.settings import USER_AGENTS, DEFAULT_TIMEOUT, DEFAULT_DELAY
from utils.logger import get_logger


logger = get_logger(__name__)


class SpiderCore:
    """
    爬虫核心类 - Playwright 实现
    
    特性:
    - 自动等待元素加载
    - 自动穿透 Shadow DOM（使用 >>>）
    - 更好的性能
    """
    
    def __init__(
        self,
        timeout: int = DEFAULT_TIMEOUT,
        delay: int = DEFAULT_DELAY,
        headless: bool = True,
        proxy: str = None,
    ):
        """
        初始化爬虫核心
        
        Args:
            timeout: 元素等待超时时间（秒）
            delay: 页面加载后等待时间（秒）
            headless: 是否使用无头模式
            proxy: 代理服务器地址
        """
        self.timeout = timeout
        self.delay = delay
        self.headless = headless
        self.proxy = proxy
        
        self.playwright: Optional[sync_playwright] = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None

    def _get_random_user_agent(self) -> str:
        """随机选择 User-Agent"""
        return random.choice(USER_AGENTS)

    def _create_browser(self):
        """创建 Playwright 浏览器"""
        self.playwright = sync_playwright().start()
        
        # 启动 Chromium 浏览器
        launch_options = {
            "headless": self.headless,
        }
        
        # 代理配置（如果提供）
        if self.proxy:
            launch_options["proxy"] = {
                "server": self.proxy
            }
            logger.info(f"Using proxy: {self.proxy}")
        
        self.browser = self.playwright.chromium.launch(**launch_options)
        
        # 创建浏览器上下文
        context_options = {
            "user_agent": self._get_random_user_agent(),
            "viewport": {"width": 1920, "height": 1080},
            "ignore_https_errors": True,
        }
        
        # 如果没有代理，使用系统代理设置
        if not self.proxy:
            # Playwright 会自动使用系统代理
            logger.info("Using system proxy settings")
        
        self.context = self.browser.new_context(**context_options)
        
        # 注入脚本隐藏 webdriver 特征
        self.context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)
        
        # 创建页面
        self.page = self.context.new_page()
        
        # 设置默认超时
        self.page.set_default_timeout(self.timeout * 1000)
        
        logger.info("Playwright browser initialized")
        return self

    def init(self):
        """初始化浏览器"""
        if self.browser is None:
            self._create_browser()
        return self

    def get(self, url: str) -> str:
        """
        访问指定 URL
        
        Args:
            url: 目标网页 URL
            
        Returns:
            页面的 HTML 内容
        """
        if self.page is None:
            self.init()
        
        logger.info(f"Fetching URL: {url}")
        
        try:
            # 使用 domcontentloaded 代替 networkidle（YouTube 动态内容多）
            response = self.page.goto(url, wait_until="domcontentloaded", timeout=90000)
            
            if response and response.status >= 400:
                logger.warning(f"Page returned status: {response.status}")
            
            # 等待页面基本加载
            time.sleep(self.delay)
            
            # 额外等待，确保动态内容加载
            time.sleep(3)
            
            return self.page.content()
        except Exception as e:
            logger.error(f"Failed to fetch URL: {e}")
            raise

    def wait_for_element(self, selector: str):
        """
        等待元素出现
        
        Args:
            selector: CSS 选择器
        """
        if self.page is None:
            raise RuntimeError("Page not initialized. Call init() first.")
        
        # Playwright 自动等待
        self.page.wait_for_selector(selector, timeout=self.timeout * 1000)

    def scroll_to_bottom(self, scroll_pause: float = 1.0):
        """
        滚动到页面底部
        
        Args:
            scroll_pause: 每次滚动后等待时间（秒）
        """
        if self.page is None:
            return
        
        # 获取初始高度
        last_height = self.page.evaluate("document.body.scrollHeight")
        
        while True:
            # 滚动到底部
            self.page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            
            time.sleep(scroll_pause)
            
            # 获取新高度
            new_height = self.page.evaluate("document.body.scrollHeight")
            
            if new_height == last_height:
                break
            
            last_height = new_height

    def evaluate(self, script: str):
        """
        在页面上下文中执行 JavaScript
        
        Args:
            script: JavaScript 代码
            
        Returns:
            执行结果
        """
        if self.page is None:
            raise RuntimeError("Page not initialized")
        
        return self.page.evaluate(script)

    def close(self):
        """关闭浏览器，释放资源"""
        if self.page:
            self.page.close()
            self.page = None
        
        if self.context:
            self.context.close()
            self.context = None
        
        if self.browser:
            self.browser.close()
            self.browser = None
        
        if self.playwright:
            self.playwright.stop()
            self.playwright = None
        
        logger.info("Playwright browser closed")

    def __enter__(self):
        """上下文管理器入口"""
        self.init()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器退出"""
        self.close()