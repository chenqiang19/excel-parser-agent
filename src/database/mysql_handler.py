"""MySQL 数据库操作"""
import pymysql
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from sqlalchemy import create_engine, text, inspect
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import QueuePool
import pandas as pd

from src.config.settings import settings
from src.utils.logging import get_logger
from src.utils.translation import get_translator
from src.excel_parser.parser import ExcelParseResult

logger = get_logger(__name__)
translator = get_translator()


@dataclass
class TableSchema:
    """数据库表结构"""
    table_name: str
    columns: List[Dict[str, Any]]
    primary_key: Optional[str] = None
    indexes: List[str] = None
    
    def __post_init__(self):
        if self.indexes is None:
            self.indexes = []
    
    def to_sql(self) -> str:
        """生成 CREATE TABLE SQL 语句"""
        column_defs = []
        for col in self.columns:
            col_def = f"`{col['name']}` {col['type']}"
            if col.get('nullable', True) is False:
                col_def += " NOT NULL"
            if col.get('default') is not None:
                col_def += f" DEFAULT {col['default']}"
            column_defs.append(col_def)
        
        sql = f"CREATE TABLE IF NOT EXISTS `{self.table_name}` (\n"
        sql += ",\n".join(f"  {defn}" for defn in column_defs)
        
        if self.primary_key:
            sql += f",\n  PRIMARY KEY (`{self.primary_key}`)"
        
        sql += "\n) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;"
        
        return sql


class MySQLHandler:
    """MySQL 数据库处理器"""
    
    def __init__(self):
        """初始化数据库连接"""
        self.logger = get_logger(__name__)
        self.connection_string = (
            f"mysql+pymysql://{settings.mysql_user}:{settings.mysql_password}"
            f"@{settings.mysql_host}:{settings.mysql_port}/{settings.mysql_database}"
            f"?charset=utf8mb4"
        )
        self.engine = None
        self._connect()
    
    def _connect(self):
        """建立数据库连接"""
        try:
            self.engine = create_engine(
                self.connection_string,
                poolclass=QueuePool,
                pool_size=5,
                max_overflow=10,
                pool_pre_ping=True,
                echo=False
            )
            # 测试连接
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            self.logger.info("数据库连接成功")
        except Exception as e:
            self.logger.error(f"数据库连接失败: {str(e)}", exc_info=True)
            raise
    
    def generate_table_schema(
        self, 
        parse_result: ExcelParseResult,
        table_name: Optional[str] = None
    ) -> TableSchema:
        """
        根据 Excel 解析结果生成表结构
        
        Args:
            parse_result: Excel 解析结果
            table_name: 表名，如果为 None 则自动生成
            
        Returns:
            表结构对象
        """
        if table_name is None:
            # 从文件名生成表名（支持中文文件名和sheet名）
            file_stem = parse_result.file_path.stem
            sheet_name = parse_result.sheet_name
            # 使用翻译器将中文转换为英文
            table_name = translator.translate_table_name(file_stem, sheet_name)
        
        columns = []
        
        # 分析每列的数据类型
        for header in parse_result.headers:
            col_info = self._analyze_column(parse_result.data, header)
            columns.append(col_info)
        
        # 尝试找到主键（通常是第一列，且值唯一）
        primary_key = None
        if columns and len(parse_result.data) > 0:
            first_col = columns[0]['name']
            values = [row.get(first_col) for row in parse_result.data if row.get(first_col) is not None]
            if len(values) == len(set(values)) and len(values) > 0:
                primary_key = first_col
        
        return TableSchema(
            table_name=table_name,
            columns=columns,
            primary_key=primary_key
        )
    
    def _analyze_column(self, data: List[Dict[str, Any]], column_name: str) -> Dict[str, Any]:
        """
        分析列的数据类型
        
        Args:
            data: 数据列表
            column_name: 列名
            
        Returns:
            列信息字典
        """
        values = [row.get(column_name) for row in data if row.get(column_name) is not None]
        
        if not values:
            # 如果没有数据，默认使用 VARCHAR
            return {
                "name": column_name,
                "type": "VARCHAR(255)",
                "nullable": True,
                "default": None
            }
        
        # 分析数据类型
        is_int = all(isinstance(v, (int, float)) and v == int(v) for v in values)
        is_float = all(isinstance(v, (int, float)) for v in values)
        is_bool = all(isinstance(v, bool) for v in values)
        is_date = all(isinstance(v, str) and self._is_date_string(v) for v in values)
        
        # 确定 MySQL 类型
        if is_bool:
            mysql_type = "BOOLEAN"
        elif is_int:
            max_val = max(abs(int(v)) for v in values)
            if max_val < 127:
                mysql_type = "TINYINT"
            elif max_val < 32767:
                mysql_type = "SMALLINT"
            elif max_val < 2147483647:
                mysql_type = "INT"
            else:
                mysql_type = "BIGINT"
        elif is_float:
            mysql_type = "DOUBLE"
        elif is_date:
            mysql_type = "DATETIME"
        else:
            # 字符串类型，计算最大长度
            max_length = max(len(str(v)) for v in values)
            if max_length < 255:
                mysql_type = f"VARCHAR({max(max_length * 2, 50)})"
            elif max_length < 65535:
                mysql_type = "TEXT"
            else:
                mysql_type = "LONGTEXT"
        
        return {
            "name": column_name,
            "type": mysql_type,
            "nullable": True,
            "default": None
        }
    
    def _is_date_string(self, value: str) -> bool:
        """判断字符串是否为日期格式"""
        import re
        date_patterns = [
            r'\d{4}-\d{2}-\d{2}',
            r'\d{4}/\d{2}/\d{2}',
            r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}',
        ]
        return any(re.match(pattern, value) for pattern in date_patterns)
    
    def _sanitize_table_name(self, name: str) -> str:
        """
        清理表名，确保符合 MySQL 规范
        注意：现在表名已经通过翻译器处理，这个方法主要用于兼容性
        """
        import re
        # 只保留字母、数字、下划线
        name = re.sub(r'[^\w]', '_', name)
        # 移除连续下划线
        name = re.sub(r'_+', '_', name)
        # 移除首尾下划线
        name = name.strip('_')
        # 确保不以数字开头
        if name and name[0].isdigit():
            name = f"t_{name}"
        # 如果为空，使用默认名称
        if not name:
            name = "excel_table"
        return name
    
    def create_table(self, schema: TableSchema, if_exists: str = "replace") -> bool:
        """
        创建数据库表
        
        Args:
            schema: 表结构
            if_exists: 如果表已存在，如何处理 ("replace", "append", "fail")
            
        Returns:
            是否成功
        """
        try:
            with self.engine.connect() as conn:
                # 检查表是否存在
                inspector = inspect(self.engine)
                table_exists = inspector.has_table(schema.table_name)
                
                if table_exists:
                    if if_exists == "replace":
                        self.logger.info(f"表 {schema.table_name} 已存在，删除旧表")
                        conn.execute(text(f"DROP TABLE IF EXISTS `{schema.table_name}`"))
                        conn.commit()
                    elif if_exists == "fail":
                        raise ValueError(f"表 {schema.table_name} 已存在")
                    elif if_exists == "append":
                        self.logger.info(f"表 {schema.table_name} 已存在，追加数据")
                        return True
                
                # 创建表
                sql = schema.to_sql()
                self.logger.info(f"创建表 {schema.table_name}")
                self.logger.debug(f"SQL: {sql}")
                conn.execute(text(sql))
                conn.commit()
                
                self.logger.info(f"表 {schema.table_name} 创建成功")
                return True
                
        except Exception as e:
            self.logger.error(f"创建表失败: {str(e)}", exc_info=True)
            raise
    
    def insert_data(
        self, 
        table_name: str, 
        data: List[Dict[str, Any]],
        batch_size: int = 1000
    ) -> int:
        """
        插入数据到数据库
        
        Args:
            table_name: 表名
            data: 数据列表
            batch_size: 批量插入大小
            
        Returns:
            插入的行数
        """
        if not data:
            self.logger.warning("没有数据需要插入")
            return 0
        
        try:
            df = pd.DataFrame(data)
            
            # 分批插入
            total_rows = 0
            for i in range(0, len(df), batch_size):
                batch_df = df.iloc[i:i + batch_size]
                batch_df.to_sql(
                    name=table_name,
                    con=self.engine,
                    if_exists='append',
                    index=False,
                    method='multi',
                    chunksize=batch_size
                )
                total_rows += len(batch_df)
                self.logger.info(f"已插入 {total_rows}/{len(df)} 行数据")
            
            self.logger.info(f"数据插入完成，共插入 {total_rows} 行")
            return total_rows
            
        except Exception as e:
            self.logger.error(f"插入数据失败: {str(e)}", exc_info=True)
            raise
    
    def table_exists(self, table_name: str) -> bool:
        """检查表是否存在"""
        inspector = inspect(self.engine)
        return inspector.has_table(table_name)
    
    def get_table_info(self, table_name: str) -> Dict[str, Any]:
        """获取表信息"""
        inspector = inspect(self.engine)
        if not inspector.has_table(table_name):
            raise ValueError(f"表 {table_name} 不存在")
        
        columns = inspector.get_columns(table_name)
        return {
            "table_name": table_name,
            "columns": columns,
            "row_count": self._get_row_count(table_name)
        }
    
    def _get_row_count(self, table_name: str) -> int:
        """获取表的行数"""
        with self.engine.connect() as conn:
            result = conn.execute(text(f"SELECT COUNT(*) FROM `{table_name}`"))
            return result.scalar()
    
    def close(self):
        """关闭数据库连接"""
        if self.engine:
            self.engine.dispose()
            self.logger.info("数据库连接已关闭")

