"""使用示例"""
from pathlib import Path
from src.agent.excel_agent import ExcelParserAgent
from src.config.settings import settings

def example_basic_usage():
    """基本使用示例"""
    # 创建 Agent
    agent = ExcelParserAgent()
    
    # 运行 Agent
    result = agent.run(str(settings.excel_input_dir))
    
    # 查看结果
    print(f"执行成功: {result['success']}")
    print(f"创建的表: {result['created_tables']}")
    print(f"插入的行数: {result['inserted_rows']}")
    
    if result['errors']:
        print(f"错误: {result['errors']}")


def example_custom_directory():
    """自定义目录示例"""
    agent = ExcelParserAgent()
    
    # 指定自定义目录
    custom_dir = Path("./custom_excel_files")
    result = agent.run(str(custom_dir))
    
    print(f"执行结果: {result}")


if __name__ == "__main__":
    example_basic_usage()

