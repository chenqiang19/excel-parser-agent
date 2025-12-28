# Excel 解析 Agent

基于 LangGraph 框架构建的智能 Excel 解析 Agent，能够自动解析不同格式的 Excel 文件，生成 MySQL 数据库表结构，并将数据导入数据库。支持人工审核机制，确保数据导入的准确性。

## 功能特性

- ✅ **多格式支持**: 支持标准表头、合并表头、多行表头等多种 Excel 格式
- ✅ **中文支持**: 自动将中文表头、文件名、工作表名转换为英文（拼音）
- ✅ **智能表结构生成**: 自动分析数据类型，生成合适的 MySQL 表结构
- ✅ **人工审核机制**: 在创建表之前支持人工审核表结构
- ✅ **LangGraph Agent**: 使用 LangGraph 构建工作流，流程清晰可控
- ✅ **批量处理**: 支持批量处理目录下的所有 Excel 文件
- ✅ **错误处理**: 完善的错误处理和日志记录

## 项目结构

```
agent-excel-parser/
├── src/
│   ├── agent/              # LangGraph Agent
│   │   ├── excel_agent.py  # 主 Agent 实现
│   │   └── review.py       # 审核管理器
│   ├── config/             # 配置模块
│   │   └── settings.py     # 配置管理
│   ├── database/           # 数据库操作
│   │   └── mysql_handler.py # MySQL 处理器
│   ├── excel_parser/       # Excel 解析器
│   │   └── parser.py       # Excel 解析实现
│   └── utils/              # 工具函数
│       └── logging.py      # 日志工具
├── data/
│   ├── excel_files/        # Excel 文件目录（输入）
│   └── output/             # 输出目录
├── main.py                 # 主入口文件
├── requirements.txt        # 依赖列表
├── .env.example           # 环境变量示例
└── README.md              # 项目文档
```

## 安装

### 1. 克隆项目

```bash
cd agent-excel-parser
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置环境变量

复制 `env.example` 为 `.env` 并修改配置：

```bash
cp env.example .env
```

编辑 `.env` 文件，配置以下内容：

```env
# MySQL 数据库配置
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_password
MYSQL_DATABASE=excel_data

# LLM 配置
# 选择 LLM 提供商: ollama 或 openai
LLM_PROVIDER=ollama

# Ollama 配置（本地模型，推荐）
OLLAMA_BASE_URL=http://localhost:11434
LLM_MODEL=llama3.2

# OpenAI 配置（可选，如果使用 OpenAI）
# OPENAI_API_KEY=your_openai_api_key
# OPENAI_BASE_URL=https://api.openai.com/v1
# LLM_MODEL=gpt-4o-mini

# 文件路径配置
EXCEL_INPUT_DIR=./data/excel_files
OUTPUT_DIR=./data/output

# 审核配置
REVIEW_MODE=manual  # manual 或 auto
AUTO_APPROVE=false
```

### 4.1. 配置 Ollama（推荐）

如果使用本地 Ollama 模型：

1. **安装 Ollama**: 访问 [https://ollama.ai](https://ollama.ai) 下载并安装

2. **启动 Ollama 服务**:
   ```bash
   ollama serve
   ```

3. **下载模型**（选择一个）:
   ```bash
   # 推荐模型
   ollama pull llama3.2
   # 或
   ollama pull qwen2.5
   # 或
   ollama pull mistral
   ```

4. **配置 `.env` 文件**:
   ```env
   LLM_PROVIDER=ollama
   OLLAMA_BASE_URL=http://localhost:11434
   LLM_MODEL=llama3.2  # 使用你下载的模型名称
   ```

### 4.2. 配置 OpenAI（可选）

如果使用 OpenAI API：

```env
LLM_PROVIDER=openai
OPENAI_API_KEY=your_openai_api_key
OPENAI_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4o-mini
```

### 4. 创建数据库

```sql
CREATE DATABASE excel_data CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

## 使用方法

### 基本使用

```bash
python main.py --input-dir ./data/excel_files
```

### 指定输入目录

```bash
python main.py --input-dir /path/to/excel/files
```

### 自动审核模式

在 `.env` 文件中设置：

```env
REVIEW_MODE=auto
AUTO_APPROVE=true
```

## 工作流程

Agent 使用 LangGraph 构建了以下工作流程：

1. **扫描文件** (`scan_files`)
   - 扫描指定目录下的所有 Excel 文件（.xlsx, .xls）

2. **解析 Excel** (`parse_excel`)
   - 使用多种策略解析 Excel 文件
   - 支持标准表头、合并表头、多行表头等格式
   - 提取表头和数据

3. **生成表结构** (`generate_schema`)
   - 分析数据类型（整数、浮点数、字符串、日期等）
   - 自动生成 MySQL 表结构
   - 智能识别主键

4. **审核表结构** (`review_schema`)
   - 显示表结构预览
   - 支持人工审核（批准/拒绝/跳过）
   - 支持自动审核模式

5. **创建表** (`create_tables`)
   - 在 MySQL 数据库中创建表
   - 处理表已存在的情况

6. **插入数据** (`insert_data`)
   - 批量插入数据到数据库
   - 支持大数据量的分批插入

## Excel 格式支持

### 中文支持

Agent 完全支持中文表头、文件名和工作表名称，会自动转换为英文：

- **中文表头**: 自动转换为英文（拼音），如 "姓名" → "xing_ming" 或 "name"（如果匹配常见词汇）
- **中文文件名**: 自动转换为英文，如 "员工信息.xlsx" → "yuan_gong_xin_xi"
- **中文工作表名**: 自动转换为英文，如 "基本信息" → "ji_ben_xin_xi"

**示例：**
```
Excel 表头: 姓名 | 年龄 | 城市
生成的列名: name | age | cheng_shi
```

详细说明请参考 [CHINESE_TRANSLATION.md](CHINESE_TRANSLATION.md)

### 1. 标准表头（第一行作为表头）

```
| 姓名 | 年龄 | 城市 |
|------|------|------|
| 张三 | 25   | 北京 |
| 李四 | 30   | 上海 |
```

### 2. 合并表头（多行表头）

```
| 基本信息      | 联系方式      |
| 姓名 | 年龄 | 电话 | 邮箱 |
|------|------|------|------|
| 张三 | 25   | 138  | z@example.com |
```

### 3. 多行表头（智能检测）

Agent 会自动检测表头行数，适应各种复杂格式。

## 配置说明

### 数据库配置

- `MYSQL_HOST`: MySQL 服务器地址
- `MYSQL_PORT`: MySQL 端口
- `MYSQL_USER`: 数据库用户名
- `MYSQL_PASSWORD`: 数据库密码
- `MYSQL_DATABASE`: 数据库名称

### LLM 配置

Agent 支持两种 LLM 提供商：

**Ollama（推荐，本地模型）**:
- `LLM_PROVIDER`: 设置为 `ollama`
- `OLLAMA_BASE_URL`: Ollama 服务地址（默认: http://localhost:11434）
- `LLM_MODEL`: Ollama 模型名称（如: llama3.2, qwen2.5, mistral）

**OpenAI（可选）**:
- `LLM_PROVIDER`: 设置为 `openai`
- `OPENAI_API_KEY`: OpenAI API Key
- `OPENAI_BASE_URL`: API 基础 URL
- `LLM_MODEL`: 使用的模型名称

如果不配置 LLM 或配置失败，Agent 将使用规则引擎进行决策。

### 审核配置

- `REVIEW_MODE`: 审核模式
  - `manual`: 人工审核（默认）
  - `auto`: 自动审核
- `AUTO_APPROVE`: 是否自动批准所有表结构

## 示例

### 示例 1: 解析单个目录

```bash
# 将 Excel 文件放入 data/excel_files 目录
python main.py
```

### 示例 2: 指定目录

```bash
python main.py --input-dir /path/to/excel/files
```

### 示例 3: 使用 Python API

```python
from src.agent.excel_agent import ExcelParserAgent

agent = ExcelParserAgent()
result = agent.run("./data/excel_files")

print(f"成功: {result['success']}")
print(f"创建的表: {result['created_tables']}")
print(f"插入的行数: {result['inserted_rows']}")
```

## 错误处理

- 文件不存在或格式错误
- 数据库连接失败
- 表结构生成失败
- 数据插入失败

所有错误都会记录在日志中，并在最终结果中返回。

## 日志

日志文件默认保存在 `logs/app.log`，支持：
- 控制台彩色输出
- 文件轮转（10MB）
- 日志保留（7天）
- 自动压缩

## 开发

### 项目依赖

- `langgraph`: LangGraph 框架
- `langchain`: LangChain 核心库
- `pandas`: 数据处理
- `openpyxl`: Excel 文件读取
- `pymysql`: MySQL 数据库连接
- `sqlalchemy`: 数据库 ORM

### 扩展功能

1. **添加新的 Excel 格式支持**: 在 `src/excel_parser/parser.py` 中添加新的解析策略
2. **自定义表结构生成**: 修改 `src/database/mysql_handler.py` 中的 `generate_table_schema` 方法
3. **添加新的审核方式**: 扩展 `src/agent/review.py` 中的审核逻辑

## 许可证

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request！

