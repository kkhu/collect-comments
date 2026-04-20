"""
评论爬虫 - 命令行入口

功能:
- 解析命令行参数
- 支持配置文件中的源列表爬取
- 初始化爬虫
- 执行爬取流程
- 输出结果

用法:
    python main.py --url "https://www.youtube.com/watch?v=xxx" --max 100
    python main.py --url "https://www.youtube.com/watch?v=xxx" --proxy "http://127.0.0.1:7897"
    python main.py --url "https://www.youtube.com/watch?v=xxx" --export-csv comments.csv
    python main.py --sources           # 从配置文件读取源列表爬取
    python main.py --sources --max 50  # 从配置文件读取并限制每条最多50条评论
"""

import argparse
import sys
import yaml
from pathlib import Path

from agents.spider_agent import CommentSpiderAgent
from utils.logger import get_logger


logger = get_logger(__name__)

DEFAULT_CONFIG_PATH = Path(__file__).parent / "config" / "sources.yaml"

def load_sources(config_path: str = None) -> dict:
    """加载配置文件中的源列表"""
    if config_path is None:
        config_path = DEFAULT_CONFIG_PATH
    else:
        config_path = Path(config_path)

    if not config_path.exists():
        logger.warning(f"配置文件不存在: {config_path}")
        return {"sources": [], "defaults": {}}

    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def scrape_source(source: dict, defaults: dict, args) -> int:
    """爬取单个源"""
    url = source.get("url")
    max_comments = source.get("max_comments", defaults.get("max_comments", args.max))
    timeout = source.get("timeout", defaults.get("timeout", args.timeout))
    delay = source.get("delay", defaults.get("delay", args.delay))
    headless = source.get("headless", defaults.get("headless", args.headless))
    proxy = source.get("proxy", defaults.get("proxy", args.proxy))

    enabled = source.get("enabled", True)
    if not enabled:
        logger.info(f"跳过禁用源: {url}")
        return 0

    logger.info(f"开始爬取: {url}")
    logger.info(f"最大评论数: {max_comments}")

    if proxy:
        logger.info(f"代理服务器: {proxy}")

    try:
        agent = CommentSpiderAgent(
            url=url,
            max_comments=max_comments,
            timeout=timeout,
            delay=delay,
            headless=headless,
            proxy=proxy,
        )

        comments = agent.scrape_comments()
        summary = agent.get_summary()

        print("\n" + "="*50)
        print(f"爬取完成!")
        print(f"  标题: {summary['topic_title']}")
        print(f"  日期: {summary['topic_date']}")
        print(f"  评论数: {summary['total_comments']}")
        print("="*50)

        filepath = agent.save()
        print(f"\n数据已保存至: {filepath}")

        return len(comments)

    except Exception as e:
        logger.error(f"爬取失败: {e}")
        return 0


def main():
    """
    主函数
    
    参数:
        --url:       目标 URL（与 --sources 二选一）
        --sources:    从配置文件读取源列表爬取
        --max:       最大评论数（默认 0，全量）
        --timeout:    超时时间（默认 30 秒）
        --delay:     请求延迟（默认 2 秒）
        --headless:   无头模式（默认 True）
        --proxy:     代理服务器
        --export-csv: 导出 CSV 路径
        --config:    配置文件路径（默认 config/sources.yaml）
    
    返回:
        0: 成功
        1: 失败
    """
    # ==================== 参数解析 ====================
    
    parser = argparse.ArgumentParser(
        description="网页评论爬虫工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
    # 默认从配置文件爬取源列表
    python main.py
    python main.py --max 50
    
    # 爬取单个URL
    python main.py --url "https://www.youtube.com/watch?v=DmFdxaLgD70"
    python main.py --url "https://www.youtube.com/watch?v=DmFdxaLgD70" --max 50
        """
    )
    
    # 目标 URL
    parser.add_argument(
        "--url", 
        type=str, 
        default=None, 
        help="目标网页 URL（不指定时使用配置文件）"
    )
    
    # 强制使用配置文件
    parser.add_argument(
        "--sources", 
        action="store_true", 
        default=False, 
        help="强制从配置文件读取源列表"
    )
    
    # 配置文件路径
    parser.add_argument(
        "--config", 
        type=str, 
        default=None, 
        help="配置文件路径（默认 config/sources.yaml）"
    )
    
    # 最大评论数，0 表示不限制
    parser.add_argument(
        "--max", 
        type=int, 
        default=0, 
        help="最大评论数 (默认: 0，全量)"
    )
    
    # 超时时间
    parser.add_argument(
        "--timeout", 
        type=int, 
        default=30, 
        help="超时时间 (默认: 30秒)"
    )
    
    # 请求延迟
    parser.add_argument(
        "--delay", 
        type=int, 
        default=2, 
        help="请求延迟 (默认: 2秒)"
    )
    
    # 无头模式
    parser.add_argument(
        "--headless", 
        action="store_true", 
        default=True, 
        help="无头模式运行 (默认: True)"
    )
    
    # 代理服务器
    parser.add_argument(
        "--proxy", 
        type=str, 
        default=None, 
        help="代理服务器地址"
    )
    
    # 导出 CSV
    parser.add_argument(
        "--export-csv", 
        type=str, 
        help="导出为 CSV 文件的路径"
    )
    
    # 解析参数
    args = parser.parse_args()
    
    # 验证参数：默认使用配置文件
    if args.url and args.sources:
        print("错误: 不能同时使用 --url 和 --sources")
        return 1
    
    # 如果没有指定 --url 且没有指定 --sources，默认使用配置文件
    if not args.url and not args.sources:
        args.sources = True
    
    # ==================== 执行爬取 ====================
    
    # 模式1: 从配置文件读取源列表
    if args.sources:
        config_path = args.config
        config = load_sources(config_path)
        sources = config.get("sources", [])
        defaults = config.get("defaults", {})
        
        if not sources:
            print("错误: 配置文件中没有找到源列表")
            return 1
        
        print(f"\n从配置文件加载了 {len(sources)} 个源")
        
        total_comments = 0
        success_count = 0
        
        for i, source in enumerate(sources, 1):
            url = source.get("url", "")
            if not url:
                continue
            
            print(f"\n{'='*60}")
            print(f"正在处理第 {i}/{len(sources)} 个源: {url}")
            print(f"{'='*60}")
            
            count = scrape_source(source, defaults, args)
            if count > 0:
                success_count += 1
                total_comments += count
        
        print(f"\n{'='*60}")
        print(f"批量爬取完成!")
        print(f"成功: {success_count}/{len(sources)} 个源")
        print(f"总评论数: {total_comments}")
        print(f"{'='*60}")
        
        return 0
    
    # 模式2: 单个URL爬取
    logger.info(f"目标 URL: {args.url}")
    logger.info(f"最大评论数: {args.max}")
    
    if args.proxy:
        logger.info(f"代理服务器: {args.proxy}")
    
    try:
        # 1. 创建爬虫实例
        agent = CommentSpiderAgent(
            url=args.url,
            max_comments=args.max,
            timeout=args.timeout,
            delay=args.delay,
            headless=args.headless,
            proxy=args.proxy,
        )
        
        # 2. 执行爬取
        comments = agent.scrape_comments()
        
        # 3. 获取摘要信息
        summary = agent.get_summary()
        
        # 4. 显示结果
        print("\n" + "="*50)
        print(f"爬取完成!")
        print(f"  标题: {summary['topic_title']}")
        print(f"  日期: {summary['topic_date']}")
        print(f"  评论数: {summary['total_comments']}")
        print("="*50)
        
        # 5. 保存 JSON
        filepath = agent.save()
        print(f"\n数据已保存至: {filepath}")
        
        # 6. 导出 CSV（可选）
        if args.export_csv:
            agent.export_to_csv(args.export_csv)
            print(f"CSV 已导出至: {args.export_csv}")
        
        return 0  # 成功
        
    # ==================== 错误处理 ====================
    
    except KeyboardInterrupt:
        # 用户中断（如 Ctrl+C）
        logger.info("用户中断操作")
        return 1
        
    except Exception as e:
        # 其他错误
        logger.error(f"爬取失败: {e}")
        return 1


# ==================== 入口点 ====================

if __name__ == "__main__":
    """
    程序入口
    
    使用 sys.exit() 返回状态码:
    - 0: 正常退出
    - 1: 异常退出
    """
    sys.exit(main())