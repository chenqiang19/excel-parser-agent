"""中文转英文翻译工具"""
import re
from typing import Optional

from src.utils.logging import get_logger

logger = get_logger(__name__)


class ChineseTranslator:
    """中文转英文翻译器"""
    
    def __init__(self):
        """初始化翻译器"""
        self.logger = get_logger(__name__)
        self._init_translator()
    
    def _init_translator(self):
        """初始化翻译引擎"""
        try:
            # 尝试使用 pypinyin（推荐）
            from pypinyin import lazy_pinyin, Style
            self.use_pinyin = True
            self.pinyin_func = lazy_pinyin
            self.logger.info("使用 pypinyin 进行中文转拼音")
        except ImportError:
            try:
                # 尝试使用 zhconv（中文转换）
                import zhconv
                self.use_pinyin = False
                self.logger.warning("pypinyin 未安装，使用简单映射表")
            except ImportError:
                self.use_pinyin = False
                self.logger.warning("未安装中文处理库，将使用简单映射")
    
    def translate_to_english(self, text: str, max_length: int = 50) -> str:
        """
        将中文文本转换为英文（拼音）
        
        Args:
            text: 原始文本（可能包含中文）
            max_length: 最大长度限制
            
        Returns:
            转换后的英文文本
        """
        if not text:
            return "unnamed"
        
        # 检查是否包含中文
        if not self._has_chinese(text):
            # 如果不包含中文，直接清理并返回
            return self._clean_text(text)
        
        # 包含中文，进行转换
        if self.use_pinyin:
            try:
                from pypinyin import lazy_pinyin
                # 转换为拼音
                pinyin_list = lazy_pinyin(text, style=0)  # 0 = 不带声调
                # 连接拼音，使用下划线
                result = "_".join(pinyin_list)
                # 清理结果
                result = self._clean_text(result)
                # 限制长度
                if len(result) > max_length:
                    result = result[:max_length].rstrip('_')
                return result if result else "unnamed"
            except Exception as e:
                self.logger.warning(f"拼音转换失败: {str(e)}，使用简单映射")
                return self._translate_simple(text, max_length)
        else:
            return self._translate_simple(text, max_length)
    
    def _has_chinese(self, text: str) -> bool:
        """检查文本是否包含中文"""
        return bool(re.search(r'[\u4e00-\u9fff]', text))
    
    def _clean_text(self, text: str) -> str:
        """
        清理文本，只保留字母、数字、下划线
        
        Args:
            text: 原始文本
            
        Returns:
            清理后的文本
        """
        # 移除特殊字符，只保留字母、数字、下划线
        text = re.sub(r'[^\w]', '_', str(text))
        # 移除连续的下划线
        text = re.sub(r'_+', '_', text)
        # 移除首尾下划线
        text = text.strip('_')
        # 转换为小写
        text = text.lower()
        # 确保不以数字开头
        if text and text[0].isdigit():
            text = f"col_{text}"
        return text if text else "unnamed"
    
    def _translate_simple(self, text: str, max_length: int) -> str:
        """
        简单的中文翻译（使用常见词汇映射）
        
        Args:
            text: 原始文本
            max_length: 最大长度
            
        Returns:
            转换后的文本
        """
        # 常见中文词汇映射
        common_mapping = {
            '姓名': 'name',
            '名字': 'name',
            '年龄': 'age',
            '性别': 'gender',
            '地址': 'address',
            '电话': 'phone',
            '手机': 'mobile',
            '邮箱': 'email',
            '邮件': 'email',
            '日期': 'date',
            '时间': 'time',
            '金额': 'amount',
            '价格': 'price',
            '数量': 'quantity',
            '编号': 'id',
            '代码': 'code',
            '名称': 'name',
            '类型': 'type',
            '状态': 'status',
            '备注': 'remark',
            '说明': 'description',
            '描述': 'description',
            '创建': 'create',
            '更新': 'update',
            '删除': 'delete',
        }
        
        # 尝试直接匹配
        text_lower = text.lower()
        for chinese, english in common_mapping.items():
            if chinese in text:
                text = text.replace(chinese, english)
        
        # 如果还有中文，使用拼音（如果可用）或使用编号
        if self._has_chinese(text):
            # 提取所有中文字符，转换为拼音或使用编号
            chinese_chars = re.findall(r'[\u4e00-\u9fff]+', text)
            if chinese_chars:
                # 对每个中文片段进行转换
                for chinese in chinese_chars:
                    if self.use_pinyin:
                        try:
                            from pypinyin import lazy_pinyin
                            pinyin = "_".join(lazy_pinyin(chinese, style=0))
                            text = text.replace(chinese, pinyin)
                        except:
                            # 如果拼音失败，使用编号
                            text = text.replace(chinese, 'cn')
                    else:
                        text = text.replace(chinese, 'cn')
        
        result = self._clean_text(text)
        if len(result) > max_length:
            result = result[:max_length].rstrip('_')
        return result if result else "unnamed"
    
    def translate_table_name(self, file_name: str, sheet_name: str) -> str:
        """
        翻译表名（从文件名和sheet名生成）
        
        Args:
            file_name: 文件名（不含扩展名）
            sheet_name: 工作表名称
            
        Returns:
            翻译后的表名
        """
        # 翻译文件名
        file_part = self.translate_to_english(file_name, max_length=30)
        # 翻译sheet名
        sheet_part = self.translate_to_english(sheet_name, max_length=20)
        
        # 组合表名
        table_name = f"{file_part}_{sheet_part}".lower()
        # 清理
        table_name = re.sub(r'_+', '_', table_name).strip('_')
        
        # 确保不以数字开头
        if table_name and table_name[0].isdigit():
            table_name = f"t_{table_name}"
        
        return table_name if table_name else "excel_table"
    
    def translate_column_name(self, header: str) -> str:
        """
        翻译列名
        
        Args:
            header: 原始列名
            
        Returns:
            翻译后的列名
        """
        return self.translate_to_english(header, max_length=50)


# 全局翻译器实例
_translator: Optional[ChineseTranslator] = None


def get_translator() -> ChineseTranslator:
    """获取全局翻译器实例"""
    global _translator
    if _translator is None:
        _translator = ChineseTranslator()
    return _translator

