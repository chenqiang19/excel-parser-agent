"""项目配置"""
import os
from pathlib import Path
from pydantic_settings import BaseSettings
from pydantic import field_validator
from typing import Optional, Union


class Settings(BaseSettings):
    """项目统一配置对象"""
    
    # MySQL 数据库配置
    mysql_host: str = "localhost"
    mysql_port: int = 3306
    mysql_user: str = "root"
    mysql_password: str = ""
    mysql_database: str = "excel_data"
    
    # LLM 配置
    llm_provider: str = "ollama"  # ollama 或 openai
    openai_api_key: Optional[str] = None
    openai_base_url: str = "https://api.openai.com/v1"
    ollama_base_url: str = "http://localhost:11434"
    llm_model: str = "llama3.2"  # Ollama 模型名称，如 llama3.2, qwen2.5, 等
    
    # 文件路径配置
    base_dir: Path = Path(__file__).resolve().parents[2]
    excel_input_dir: Union[str, Path] = None
    output_dir: Union[str, Path] = None
    
    # 审核配置
    review_mode: str = "manual"  # manual 或 auto
    auto_approve: bool = False
    
    # 日志配置
    log_level: str = "INFO"
    log_file: Optional[Union[str, Path]] = None
    
    @field_validator('excel_input_dir', mode='before')
    @classmethod
    def validate_excel_input_dir(cls, v):
        if v is None:
            return Path(__file__).resolve().parents[2] / "data" / "excel_files"
        return Path(v) if isinstance(v, str) else v
    
    @field_validator('output_dir', mode='before')
    @classmethod
    def validate_output_dir(cls, v):
        if v is None:
            return Path(__file__).resolve().parents[2] / "data" / "output"
        return Path(v) if isinstance(v, str) else v
    
    @field_validator('log_file', mode='before')
    @classmethod
    def validate_log_file(cls, v):
        if v is None:
            return Path(__file__).resolve().parents[2] / "logs" / "app.log"
        return Path(v) if isinstance(v, str) else v
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# 创建配置实例
settings = Settings()

# 确保必要的目录存在
settings.excel_input_dir.mkdir(parents=True, exist_ok=True)
settings.output_dir.mkdir(parents=True, exist_ok=True)
if settings.log_file:
    settings.log_file.parent.mkdir(parents=True, exist_ok=True)

