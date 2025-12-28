"""人工审核管理器"""
from typing import Literal
from src.database.mysql_handler import TableSchema
from src.config.settings import settings
from src.utils.logging import get_logger

logger = get_logger(__name__)


class ReviewManager:
    """审核管理器"""
    
    def __init__(self):
        """初始化审核管理器"""
        self.logger = get_logger(__name__)
    
    def review_schema(self, schema: TableSchema) -> Literal["approved", "rejected", "pending"]:
        """
        审核表结构
        
        Args:
            schema: 表结构
            
        Returns:
            审核结果: "approved", "rejected", "pending"
        """
        # 显示表结构信息
        self._display_schema(schema)
        
        # 获取用户输入
        if settings.review_mode == "auto":
            return "approved"
        
        # 人工审核模式
        while True:
            try:
                user_input = input(
                    f"\n表 '{schema.table_name}' 的审核结果:\n"
                    f"  [a]pprove - 批准并创建表\n"
                    f"  [r]eject - 拒绝并跳过\n"
                    f"  [s]kip - 跳过（待后续处理）\n"
                    f"请输入选择 (a/r/s): "
                ).strip().lower()
                
                if user_input in ['a', 'approve']:
                    return "approved"
                elif user_input in ['r', 'reject']:
                    return "rejected"
                elif user_input in ['s', 'skip']:
                    return "pending"
                else:
                    print("无效输入，请重新输入")
            except (EOFError, KeyboardInterrupt):
                self.logger.warning("用户中断审核")
                return "pending"
    
    def _display_schema(self, schema: TableSchema):
        """显示表结构信息"""
        print("\n" + "=" * 60)
        print(f"表名: {schema.table_name}")
        print("=" * 60)
        print("\n列信息:")
        print("-" * 60)
        
        for i, col in enumerate(schema.columns, 1):
            nullable = "NULL" if col.get('nullable', True) else "NOT NULL"
            default = f" DEFAULT {col['default']}" if col.get('default') else ""
            print(f"  {i}. {col['name']:<30} {col['type']:<20} {nullable}{default}")
        
        if schema.primary_key:
            print(f"\n主键: {schema.primary_key}")
        
        print("\n生成的 SQL:")
        print("-" * 60)
        print(schema.to_sql())
        print("=" * 60)
    
    def batch_review(self, schemas: list[TableSchema]) -> dict[str, Literal["approved", "rejected", "pending"]]:
        """
        批量审核表结构
        
        Args:
            schemas: 表结构列表
            
        Returns:
            审核结果字典
        """
        results = {}
        
        for schema in schemas:
            results[schema.table_name] = self.review_schema(schema)
        
        return results

