"""Excel 文件解析器"""
import pandas as pd
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from openpyxl import load_workbook
import re

from src.utils.logging import get_logger
from src.utils.translation import get_translator

logger = get_logger(__name__)
translator = get_translator()


@dataclass
class ExcelParseResult:
    """Excel 解析结果"""
    file_path: Path
    sheet_name: str
    headers: List[str]
    data: List[Dict[str, Any]]
    total_rows: int
    metadata: Dict[str, Any]
    
    def __post_init__(self):
        """验证数据"""
        if len(self.headers) == 0:
            raise ValueError("表头不能为空")
        if len(self.data) != self.total_rows:
            raise ValueError("数据行数与总行数不匹配")


class ExcelParser:
    """Excel 文件解析器，支持多种格式"""
    
    def __init__(self):
        """初始化解析器"""
        self.logger = get_logger(__name__)
    
    def parse_file(self, file_path: Path, sheet_name: Optional[str] = None) -> List[ExcelParseResult]:
        """
        解析 Excel 文件
        
        Args:
            file_path: Excel 文件路径
            sheet_name: 指定的工作表名称，如果为 None 则解析所有工作表
            
        Returns:
            解析结果列表
        """
        if not file_path.exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        self.logger.info(f"开始解析文件: {file_path}")
        
        try:
            # 使用 openpyxl 读取工作簿信息
            wb = load_workbook(file_path, read_only=True, data_only=True)
            sheet_names = [sheet_name] if sheet_name else wb.sheetnames
            wb.close()
            
            results = []
            for sheet in sheet_names:
                try:
                    result = self._parse_sheet(file_path, sheet)
                    results.append(result)
                except Exception as e:
                    self.logger.error(f"解析工作表 {sheet} 失败: {str(e)}", exc_info=True)
                    continue
            
            self.logger.info(f"文件解析完成，共解析 {len(results)} 个工作表")
            return results
            
        except Exception as e:
            self.logger.error(f"解析文件失败: {str(e)}", exc_info=True)
            raise
    
    def _parse_sheet(self, file_path: Path, sheet_name: str) -> ExcelParseResult:
        """
        解析单个工作表
        
        Args:
            file_path: Excel 文件路径
            sheet_name: 工作表名称
            
        Returns:
            解析结果
        """
        self.logger.info(f"解析工作表: {sheet_name}")
        
        # 尝试不同的解析策略
        strategies = [
            self._parse_with_header_row,
            self._parse_with_merged_header,
            self._parse_with_multiple_header_rows,
        ]
        
        for strategy in strategies:
            try:
                result = strategy(file_path, sheet_name)
                if result and len(result.headers) > 0:
                    self.logger.info(f"使用策略 {strategy.__name__} 成功解析工作表 {sheet_name}")
                    return result
            except Exception as e:
                self.logger.debug(f"策略 {strategy.__name__} 失败: {str(e)}")
                continue
        
        raise ValueError(f"无法解析工作表 {sheet_name}，所有策略都失败了")
    
    def _parse_with_header_row(self, file_path: Path, sheet_name: str) -> ExcelParseResult:
        """策略1: 标准表头行（第一行作为表头）"""
        df = pd.read_excel(file_path, sheet_name=sheet_name, header=0)
        
        # 保存原始列名（用于元数据）
        original_columns = list(df.columns)
        
        # 清理表头并转换为英文
        headers = [self._clean_header(str(col)) for col in df.columns]
        
        # 将DataFrame的列名改为转换后的英文列名
        # 这样 to_dict('records') 生成的字典key就是英文了
        df.columns = headers
        
        # 移除空行
        df = df.dropna(how='all')
        
        # 转换为字典列表（此时key已经是转换后的英文列名）
        data = df.to_dict('records')
        
        # 清理数据中的 NaN 值
        for row in data:
            for key in list(row.keys()):
                if pd.isna(row[key]):
                    row[key] = None
                else:
                    # 转换数据类型
                    row[key] = self._convert_value(row[key])
        
        return ExcelParseResult(
            file_path=file_path,
            sheet_name=sheet_name,
            headers=headers,
            data=data,
            total_rows=len(data),
            metadata={
                "strategy": "header_row",
                "original_columns": original_columns
            }
        )
    
    def _parse_with_merged_header(self, file_path: Path, sheet_name: str) -> ExcelParseResult:
        """策略2: 合并表头（多行表头合并）"""
        # 读取前两行作为可能的表头
        df_header = pd.read_excel(file_path, sheet_name=sheet_name, header=None, nrows=2)
        df_data = pd.read_excel(file_path, sheet_name=sheet_name, header=None, skiprows=2)
        
        # 合并表头
        headers = []
        for col_idx in range(len(df_header.columns)):
            header_parts = []
            for row_idx in range(len(df_header)):
                cell_value = df_header.iloc[row_idx, col_idx]
                if pd.notna(cell_value):
                    header_parts.append(str(cell_value).strip())
            
            if header_parts:
                header = "_".join(header_parts)
                headers.append(self._clean_header(header))
            else:
                headers.append(f"column_{col_idx + 1}")
        
        # 设置列名
        df_data.columns = headers[:len(df_data.columns)]
        
        # 移除空行
        df_data = df_data.dropna(how='all')
        
        # 转换为字典列表
        data = df_data.to_dict('records')
        
        # 清理数据
        for row in data:
            for key in list(row.keys()):
                if pd.isna(row[key]):
                    row[key] = None
                else:
                    row[key] = self._convert_value(row[key])
        
        return ExcelParseResult(
            file_path=file_path,
            sheet_name=sheet_name,
            headers=headers[:len(df_data.columns)],
            data=data,
            total_rows=len(data),
            metadata={
                "strategy": "merged_header",
                "header_rows": 2
            }
        )
    
    def _parse_with_multiple_header_rows(self, file_path: Path, sheet_name: str) -> ExcelParseResult:
        """策略3: 多行表头（智能检测表头行数）"""
        # 读取前5行进行分析
        df_sample = pd.read_excel(file_path, sheet_name=sheet_name, header=None, nrows=5)
        
        # 检测表头行（通常包含文本且不是纯数字）
        header_row_idx = 0
        for idx in range(min(3, len(df_sample))):
            row = df_sample.iloc[idx]
            text_count = sum(1 for val in row if pd.notna(val) and isinstance(val, str))
            if text_count > len(row) * 0.5:  # 如果超过一半是文本，可能是表头
                header_row_idx = idx
                break
        
        # 读取数据
        df = pd.read_excel(file_path, sheet_name=sheet_name, header=header_row_idx)
        
        # 保存原始列名（用于元数据）
        original_columns = list(df.columns)
        
        # 清理表头并转换为英文
        headers = [self._clean_header(str(col)) for col in df.columns]
        
        # 将DataFrame的列名改为转换后的英文列名
        # 这样 to_dict('records') 生成的字典key就是英文了
        df.columns = headers
        
        # 移除空行
        df = df.dropna(how='all')
        
        # 转换为字典列表（此时key已经是转换后的英文列名）
        data = df.to_dict('records')
        
        # 清理数据
        for row in data:
            for key in list(row.keys()):
                if pd.isna(row[key]):
                    row[key] = None
                else:
                    row[key] = self._convert_value(row[key])
        
        return ExcelParseResult(
            file_path=file_path,
            sheet_name=sheet_name,
            headers=headers,
            data=data,
            total_rows=len(data),
            metadata={
                "strategy": "multiple_header_rows",
                "header_row_index": header_row_idx,
                "original_columns": original_columns
            }
        )
    
    def _clean_header(self, header: str) -> str:
        """
        清理表头名称，将中文转换为英文
        
        Args:
            header: 原始表头（可能包含中文）
            
        Returns:
            清理后的表头（英文）
        """
        # 使用翻译器将中文转换为英文
        translated = translator.translate_column_name(header)
        return translated
    
    def _convert_value(self, value: Any) -> Any:
        """
        转换数据类型
        
        Args:
            value: 原始值
            
        Returns:
            转换后的值
        """
        if pd.isna(value):
            return None
        
        # 如果是 pandas 的 Timestamp，转换为字符串
        if isinstance(value, pd.Timestamp):
            return value.strftime('%Y-%m-%d %H:%M:%S')
        
        # 如果是 numpy 类型，转换为 Python 原生类型
        if hasattr(value, 'item'):
            return value.item()
        
        return value
    
    def parse_directory(self, directory: Path) -> List[ExcelParseResult]:
        """
        解析目录下的所有 Excel 文件
        
        Args:
            directory: 目录路径
            
        Returns:
            所有文件的解析结果
        """
        if not directory.exists():
            raise FileNotFoundError(f"目录不存在: {directory}")
        
        excel_files = list(directory.glob("*.xlsx")) + list(directory.glob("*.xls"))
        
        if not excel_files:
            self.logger.warning(f"目录中没有找到 Excel 文件: {directory}")
            return []
        
        all_results = []
        for file_path in excel_files:
            try:
                results = self.parse_file(file_path)
                all_results.extend(results)
            except Exception as e:
                self.logger.error(f"解析文件失败 {file_path}: {str(e)}", exc_info=True)
                continue
        
        self.logger.info(f"目录解析完成，共解析 {len(all_results)} 个工作表")
        return all_results

