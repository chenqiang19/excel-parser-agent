"""Excel 解析 Agent 主入口"""
import argparse
import sys
from pathlib import Path

from src.agent.excel_agent import ExcelParserAgent
from src.config.settings import settings
from src.utils.logging import get_logger

logger = get_logger(__name__)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="Excel 解析 Agent - 自动解析 Excel 文件并导入 MySQL 数据库"
    )
    
    parser.add_argument(
        "--input-dir",
        type=str,
        default=str(settings.excel_input_dir),
        help=f"Excel 文件目录 (默认: {settings.excel_input_dir})"
    )
    
    parser.add_argument(
        "--config",
        type=str,
        help="配置文件路径 (.env)"
    )
    
    args = parser.parse_args()
    
    # 验证输入目录
    input_dir = Path(args.input_dir)
    if not input_dir.exists():
        logger.error(f"输入目录不存在: {input_dir}")
        sys.exit(1)
    
    if not input_dir.is_dir():
        logger.error(f"输入路径不是目录: {input_dir}")
        sys.exit(1)
    
    # 创建 Agent 并运行
    try:
        logger.info("=" * 60)
        logger.info("Excel 解析 Agent 启动")
        logger.info("=" * 60)
        logger.info(f"输入目录: {input_dir}")
        logger.info(f"数据库: {settings.mysql_host}:{settings.mysql_port}/{settings.mysql_database}")
        logger.info(f"审核模式: {settings.review_mode}")
        logger.info("=" * 60)
        
        agent = ExcelParserAgent()
        result = agent.run(str(input_dir))
        
        # 显示结果
        logger.info("\n" + "=" * 60)
        logger.info("执行结果")
        logger.info("=" * 60)
        
        if result['success']:
            logger.info("✓ 执行成功")
        else:
            logger.error("✗ 执行失败")
        
        logger.info(f"\n创建的表: {len(result['created_tables'])}")
        for table in result['created_tables']:
            rows = result['inserted_rows'].get(table, 0)
            logger.info(f"  - {table}: {rows} 行数据")
        
        if result['errors']:
            logger.error(f"\n错误 ({len(result['errors'])}):")
            for error in result['errors']:
                logger.error(f"  - {error}")
        
        logger.info("\n审核状态:")
        for table, status in result['review_status'].items():
            status_icon = {
                "approved": "✓",
                "rejected": "✗",
                "pending": "○"
            }.get(status, "?")
            logger.info(f"  {status_icon} {table}: {status}")
        
        logger.info("=" * 60)
        
        sys.exit(0 if result['success'] else 1)
        
    except KeyboardInterrupt:
        logger.warning("\n用户中断执行")
        sys.exit(1)
    except Exception as e:
        logger.error(f"执行失败: {str(e)}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()

