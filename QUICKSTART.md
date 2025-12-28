# 快速启动指南

## 1. 环境准备

### 安装 Python 依赖

```bash
pip install -r requirements.txt
```

### 配置环境变量

复制 `env.example` 为 `.env`：

```bash
cp env.example .env
```

编辑 `.env` 文件，至少配置以下内容：

```env
# MySQL 数据库配置
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_password
MYSQL_DATABASE=excel_data

# LLM 配置（使用本地 Ollama）
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
LLM_MODEL=llama3.2
```

### 配置 Ollama（推荐）

1. **安装 Ollama**: 访问 [https://ollama.ai](https://ollama.ai) 下载并安装

2. **启动 Ollama 服务**:
   ```bash
   ollama serve
   ```

3. **下载模型**:
   ```bash
   ollama pull llama3.2
   # 或其他模型: qwen2.5, mistral 等
   ```

4. **验证 Ollama 运行**:
   ```bash
   ollama list
   ```

### 创建数据库

```sql
CREATE DATABASE excel_data CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

## 2. 准备 Excel 文件

将 Excel 文件放入 `data/excel_files/` 目录。

支持的格式：
- `.xlsx` (Excel 2007+)
- `.xls` (Excel 97-2003)

## 3. 运行

### 基本运行

```bash
python main.py
```

### 指定目录

```bash
python main.py --input-dir /path/to/excel/files
```

## 4. 审核流程

在人工审核模式下，程序会暂停并显示每个表的表结构，等待你的确认：

```
表名: example_sheet1
============================================================
列信息:
------------------------------------------------------------
  1. name                        VARCHAR(50)          NULL
  2. age                         INT                  NULL
  3. city                        VARCHAR(100)         NULL

主键: name

生成的 SQL:
------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `example_sheet1` (
  `name` VARCHAR(50),
  `age` INT,
  `city` VARCHAR(100)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
============================================================

表 'example_sheet1' 的审核结果:
  [a]pprove - 批准并创建表
  [r]eject - 拒绝并跳过
  [s]kip - 跳过（待后续处理）
请输入选择 (a/r/s):
```

输入 `a` 批准，`r` 拒绝，或 `s` 跳过。

## 5. 自动审核模式

如果不想手动审核，可以在 `.env` 中设置：

```env
REVIEW_MODE=auto
AUTO_APPROVE=true
```

## 6. 查看结果

程序执行完成后，会显示：

- 创建的表列表
- 每个表插入的行数
- 任何错误信息
- 审核状态

## 故障排除

### 数据库连接失败

- 检查 MySQL 服务是否运行
- 验证 `.env` 中的数据库配置
- 确认数据库用户有创建表的权限

### Excel 解析失败

- 检查 Excel 文件格式是否正确
- 确认文件没有损坏
- 查看日志文件 `logs/app.log` 获取详细错误信息

### 表结构生成错误

- 检查 Excel 文件是否包含有效的表头
- 确认数据格式是否一致
- 查看日志了解具体错误

## 下一步

- 查看 [README.md](README.md) 了解详细功能
- 查看 [example_usage.py](example_usage.py) 了解编程接口
- 自定义解析策略和表结构生成逻辑

