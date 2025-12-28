# 中文转英文功能说明

## 概述

Agent 现在完全支持中文表头、文件名和工作表名称，会自动将中文转换为英文（拼音），确保生成的数据库表名和列名都是英文。

## 功能特性

- ✅ **中文表头转英文**: 自动将 Excel 表头中的中文转换为英文（拼音）
- ✅ **中文文件名转英文**: 自动将中文文件名转换为英文
- ✅ **中文工作表名转英文**: 自动将中文工作表名称转换为英文
- ✅ **智能翻译**: 使用 pypinyin 库进行拼音转换
- ✅ **常见词汇映射**: 内置常见中文词汇的英文映射（如：姓名→name，年龄→age）

## 安装依赖

确保安装了 `pypinyin` 库：

```bash
pip install pypinyin
```

如果未安装，系统会使用简单的映射表，但效果可能不如拼音转换。

## 使用示例

### 示例 1: 中文表头

**Excel 文件内容：**
```
| 姓名 | 年龄 | 城市 | 电话 |
|------|------|------|------|
| 张三 | 25   | 北京 | 138  |
```

**生成的数据库表结构：**
```sql
CREATE TABLE `example_sheet1` (
  `xing_ming` VARCHAR(50),    -- 姓名 → xing_ming
  `nian_ling` INT,            -- 年龄 → nian_ling
  `cheng_shi` VARCHAR(100),    -- 城市 → cheng_shi
  `dian_hua` VARCHAR(50)      -- 电话 → dian_hua
);
```

### 示例 2: 常见词汇映射

**Excel 文件内容：**
```
| 姓名 | 年龄 | 邮箱 | 创建日期 |
|------|------|------|----------|
| 李四 | 30   | l@example.com | 2024-01-01 |
```

**生成的数据库表结构：**
```sql
CREATE TABLE `example_sheet1` (
  `name` VARCHAR(50),         -- 姓名 → name (映射)
  `age` INT,                  -- 年龄 → age (映射)
  `email` VARCHAR(100),       -- 邮箱 → email (映射)
  `create_date` DATETIME      -- 创建日期 → create_date (部分映射+拼音)
);
```

### 示例 3: 中文文件名和工作表名

**文件结构：**
- 文件名: `员工信息.xlsx`
- 工作表名: `基本信息`

**生成的表名：**
```sql
CREATE TABLE `yuan_gong_xin_xi_ji_ben_xin_xi` (
  ...
);
```

## 翻译规则

### 1. 表头翻译

- **纯英文**: 保持不变，只进行清理
- **纯中文**: 转换为拼音（如：姓名 → xing_ming）
- **中英混合**: 中文部分转拼音，英文部分保留
- **常见词汇**: 优先使用映射表（如：姓名 → name）

### 2. 文件名和工作表名翻译

- 文件名和工作表名分别翻译
- 使用下划线连接：`{文件名}_{工作表名}`
- 转换为小写
- 移除特殊字符

### 3. 命名规范

- 所有名称转换为小写
- 使用下划线分隔单词
- 移除连续下划线
- 确保不以数字开头（如果以数字开头，添加 `t_` 前缀）
- 最大长度限制（表名50字符，列名50字符）

## 常见词汇映射表

系统内置了以下常见词汇的映射：

| 中文 | 英文 |
|------|------|
| 姓名/名字 | name |
| 年龄 | age |
| 性别 | gender |
| 地址 | address |
| 电话/手机 | phone/mobile |
| 邮箱/邮件 | email |
| 日期 | date |
| 时间 | time |
| 金额/价格 | amount/price |
| 数量 | quantity |
| 编号/代码 | id/code |
| 名称 | name |
| 类型 | type |
| 状态 | status |
| 备注 | remark |
| 说明/描述 | description |
| 创建/更新/删除 | create/update/delete |

## 配置

翻译功能是自动启用的，无需额外配置。如果安装了 `pypinyin`，会自动使用拼音转换；否则使用简单映射表。

## 注意事项

1. **拼音转换**: 使用 pypinyin 库进行转换，确保安装该库以获得最佳效果
2. **长度限制**: 表名和列名有长度限制，过长的名称会被截断
3. **特殊字符**: 所有特殊字符都会被转换为下划线
4. **唯一性**: 如果多个中文词汇转换为相同的拼音，可能会产生冲突（系统会处理）

## 故障排除

### 问题 1: 翻译结果不理想

**解决方案**: 确保安装了 `pypinyin` 库
```bash
pip install pypinyin
```

### 问题 2: 表名或列名过长

**解决方案**: 系统会自动截断过长的名称，确保符合 MySQL 规范

### 问题 3: 中文显示为乱码

**解决方案**: 确保 Excel 文件使用 UTF-8 编码，或使用支持中文的编码格式

## 示例代码

```python
from src.utils.translation import get_translator

translator = get_translator()

# 翻译表头
column_name = translator.translate_column_name("姓名")
print(column_name)  # 输出: name 或 xing_ming

# 翻译表名
table_name = translator.translate_table_name("员工信息", "基本信息")
print(table_name)  # 输出: yuan_gong_xin_xi_ji_ben_xin_xi
```

## 技术实现

- **拼音转换**: 使用 `pypinyin` 库的 `lazy_pinyin` 函数
- **词汇映射**: 内置常见词汇映射表
- **文本清理**: 正则表达式清理特殊字符
- **长度控制**: 自动截断过长的名称

