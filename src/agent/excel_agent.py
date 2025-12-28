"""Excel 解析 Agent（基于 LangGraph）"""
from typing import TypedDict, Annotated, Literal, Optional
from langgraph.graph import StateGraph, END
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
import json

from src.config.settings import settings
from src.utils.logging import get_logger
from src.excel_parser.parser import ExcelParser, ExcelParseResult
from src.database.mysql_handler import MySQLHandler, TableSchema
from src.agent.review import ReviewManager

logger = get_logger(__name__)


class AgentState(TypedDict):
    """Agent 状态"""
    # 输入
    input_directory: str
    excel_files: list[str]
    
    # 解析结果
    parse_results: list[ExcelParseResult]
    
    # 表结构
    table_schemas: list[TableSchema]
    
    # 审核状态
    review_status: dict[str, Literal["pending", "approved", "rejected"]]
    
    # 执行结果
    created_tables: list[str]
    inserted_rows: dict[str, int]
    
    # 错误信息
    errors: list[str]
    fatal_error: bool  # 致命错误标志，如果为 True 则提前退出
    
    # 当前步骤
    current_step: str


class ExcelParserAgent:
    """Excel 解析 Agent"""
    
    def __init__(self):
        """初始化 Agent"""
        self.logger = get_logger(__name__)
        
        # 初始化组件
        self.parser = ExcelParser()
        self.db_handler = MySQLHandler()
        self.review_manager = ReviewManager()
        
        # 初始化 LLM（用于智能决策）
        self.llm = self._init_llm()
        
        # 构建状态图
        self.graph = self._build_graph()
        self.app = self.graph.compile()
    
    def _init_llm(self) -> Optional[BaseChatModel]:
        """
        初始化 LLM
        
        Returns:
            LLM 实例或 None
        """
        try:
            if settings.llm_provider.lower() == "ollama":
                from langchain_community.chat_models import ChatOllama
                
                self.logger.info(f"初始化 Ollama: {settings.ollama_base_url}, 模型: {settings.llm_model}")
                llm = ChatOllama(
                    model=settings.llm_model,
                    base_url=settings.ollama_base_url,
                    temperature=0,
                    num_ctx=4096  # 上下文窗口大小
                )
                self.logger.info("Ollama LLM 初始化成功")
                return llm
                
            elif settings.llm_provider.lower() == "openai":
                from langchain_openai import ChatOpenAI
                
                if not settings.openai_api_key:
                    self.logger.warning("未配置 OpenAI API Key，将使用规则引擎")
                    return None
                
                self.logger.info(f"初始化 OpenAI: {settings.openai_base_url}, 模型: {settings.llm_model}")
                llm = ChatOpenAI(
                    model=settings.llm_model,
                    api_key=settings.openai_api_key,
                    base_url=settings.openai_base_url,
                    temperature=0
                )
                self.logger.info("OpenAI LLM 初始化成功")
                return llm
            else:
                self.logger.warning(f"未知的 LLM 提供商: {settings.llm_provider}，将使用规则引擎")
                return None
        except ImportError as e:
            self.logger.warning(f"导入 LLM 库失败: {str(e)}，将使用规则引擎")
            return None
        except Exception as e:
            self.logger.warning(f"初始化 LLM 失败: {str(e)}，将使用规则引擎")
            return None
    
    def _build_graph(self) -> StateGraph:
        """构建 LangGraph 状态图"""
        workflow = StateGraph(AgentState)
        
        # 添加节点
        workflow.add_node("scan_files", self._scan_files)
        workflow.add_node("parse_excel", self._parse_excel)
        workflow.add_node("generate_schema", self._generate_schema)
        workflow.add_node("review_schema", self._review_schema)
        workflow.add_node("create_tables", self._create_tables)
        workflow.add_node("insert_data", self._insert_data)
        
        # 设置入口
        workflow.set_entry_point("scan_files")
        
        # 扫描文件后的条件分支（检查致命错误）
        workflow.add_conditional_edges(
            "scan_files",
            self._check_fatal_error,
            {
                "continue": "parse_excel",
                "abort": END
            }
        )
        
        # 解析 Excel 后的条件分支
        workflow.add_conditional_edges(
            "parse_excel",
            self._check_fatal_error,
            {
                "continue": "generate_schema",
                "abort": END
            }
        )
        
        # 生成表结构后的条件分支
        workflow.add_conditional_edges(
            "generate_schema",
            self._check_fatal_error,
            {
                "continue": "review_schema",
                "abort": END
            }
        )
        
        # 审核后的条件分支
        workflow.add_conditional_edges(
            "review_schema",
            self._should_proceed_after_review,
            {
                "approved": "create_tables",
                "rejected": END,
                "pending": END
            }
        )
        
        # 创建表后的条件分支
        workflow.add_conditional_edges(
            "create_tables",
            self._check_fatal_error,
            {
                "continue": "insert_data",
                "abort": END
            }
        )
        
        workflow.add_edge("insert_data", END)
        
        return workflow
    
    def _scan_files(self, state: AgentState) -> AgentState:
        """扫描 Excel 文件"""
        self.logger.info(f"扫描目录: {state['input_directory']}")
        state['current_step'] = "scan_files"
        
        from pathlib import Path
        input_dir = Path(state['input_directory'])
        
        if not input_dir.exists():
            error_msg = f"目录不存在: {input_dir}"
            self.logger.error(error_msg)
            state['errors'].append(error_msg)
            state['fatal_error'] = True  # 致命错误：目录不存在，无法继续
            return state
        
        if not input_dir.is_dir():
            error_msg = f"输入路径不是目录: {input_dir}"
            self.logger.error(error_msg)
            state['errors'].append(error_msg)
            state['fatal_error'] = True  # 致命错误：不是目录，无法继续
            return state
        
        # 查找所有 Excel 文件
        excel_files = list(input_dir.glob("*.xlsx")) + list(input_dir.glob("*.xls"))
        state['excel_files'] = [str(f) for f in excel_files]
        
        if len(state['excel_files']) == 0:
            error_msg = f"目录中没有找到 Excel 文件: {input_dir}"
            self.logger.warning(error_msg)
            state['errors'].append(error_msg)
            state['fatal_error'] = True  # 致命错误：没有文件可处理
            return state
        
        self.logger.info(f"找到 {len(state['excel_files'])} 个 Excel 文件")
        
        return state
    
    def _parse_excel(self, state: AgentState) -> AgentState:
        """解析 Excel 文件"""
        self.logger.info("开始解析 Excel 文件")
        state['current_step'] = "parse_excel"
        
        from pathlib import Path
        parse_results = []
        success_count = 0
        fail_count = 0
        
        for file_path in state['excel_files']:
            try:
                results = self.parser.parse_file(Path(file_path))
                parse_results.extend(results)
                success_count += 1
                self.logger.info(f"成功解析文件: {file_path}")
            except Exception as e:
                fail_count += 1
                error_msg = f"解析文件失败 {file_path}: {str(e)}"
                self.logger.error(error_msg, exc_info=True)
                state['errors'].append(error_msg)
        
        state['parse_results'] = parse_results
        self.logger.info(f"解析完成: 成功 {success_count} 个文件，失败 {fail_count} 个文件，共 {len(parse_results)} 个工作表")
        
        # 如果所有文件都解析失败，设置致命错误
        if len(parse_results) == 0 and len(state['excel_files']) > 0:
            error_msg = "所有 Excel 文件解析失败，无法继续"
            self.logger.error(error_msg)
            state['errors'].append(error_msg)
            state['fatal_error'] = True
        
        return state
    
    def _generate_schema(self, state: AgentState) -> AgentState:
        """生成表结构"""
        self.logger.info("开始生成表结构")
        state['current_step'] = "generate_schema"
        
        schemas = []
        success_count = 0
        fail_count = 0
        
        for parse_result in state['parse_results']:
            try:
                schema = self.db_handler.generate_table_schema(parse_result)
                schemas.append(schema)
                success_count += 1
                self.logger.info(f"生成表结构: {schema.table_name}")
            except Exception as e:
                fail_count += 1
                error_msg = f"生成表结构失败: {str(e)}"
                self.logger.error(error_msg, exc_info=True)
                state['errors'].append(error_msg)
        
        state['table_schemas'] = schemas
        
        self.logger.info(f"表结构生成完成: 成功 {success_count} 个，失败 {fail_count} 个")
        
        # 如果所有表结构生成失败，设置致命错误
        if len(schemas) == 0 and len(state['parse_results']) > 0:
            error_msg = "所有表结构生成失败，无法继续"
            self.logger.error(error_msg)
            state['errors'].append(error_msg)
            state['fatal_error'] = True
        else:
            # 初始化审核状态（只为成功生成的表结构）
            state['review_status'] = {
                schema.table_name: "pending"
                for schema in schemas
            }
        
        return state
    
    def _review_schema(self, state: AgentState) -> AgentState:
        """审核表结构"""
        self.logger.info("开始审核表结构")
        state['current_step'] = "review_schema"
        
        # 如果自动审核模式，直接批准
        if settings.auto_approve:
            self.logger.info("自动审核模式，自动批准所有表结构")
            for table_name in state['review_status']:
                state['review_status'][table_name] = "approved"
            return state
        
        # 人工审核模式
        for schema in state['table_schemas']:
            if state['review_status'][schema.table_name] == "pending":
                # 显示表结构信息
                review_result = self.review_manager.review_schema(schema)
                state['review_status'][schema.table_name] = review_result
                
                if review_result == "approved":
                    self.logger.info(f"表结构已批准: {schema.table_name}")
                elif review_result == "rejected":
                    self.logger.warning(f"表结构被拒绝: {schema.table_name}")
                else:
                    self.logger.info(f"表结构待审核: {schema.table_name}")
        
        return state
    
    def _check_fatal_error(self, state: AgentState) -> Literal["continue", "abort"]:
        """
        检查是否有致命错误
        
        Returns:
            "continue" 继续执行, "abort" 提前退出
        """
        if state.get('fatal_error', False):
            self.logger.error("检测到致命错误，提前退出工作流")
            return "abort"
        return "continue"
    
    def _should_proceed_after_review(self, state: AgentState) -> Literal["approved", "rejected", "pending"]:
        """判断审核后是否继续"""
        # 先检查致命错误
        if state.get('fatal_error', False):
            return "rejected"
        
        statuses = state['review_status'].values()
        
        if all(s == "approved" for s in statuses):
            return "approved"
        elif any(s == "rejected" for s in statuses):
            return "rejected"
        else:
            return "pending"
    
    def _create_tables(self, state: AgentState) -> AgentState:
        """创建数据库表"""
        self.logger.info("开始创建数据库表")
        state['current_step'] = "create_tables"
        
        created_tables = []
        approved_count = sum(1 for s in state['review_status'].values() if s == "approved")
        success_count = 0
        fail_count = 0
        
        for schema in state['table_schemas']:
            if state['review_status'].get(schema.table_name) == "approved":
                try:
                    self.db_handler.create_table(schema, if_exists="replace")
                    created_tables.append(schema.table_name)
                    success_count += 1
                    self.logger.info(f"表创建成功: {schema.table_name}")
                except Exception as e:
                    fail_count += 1
                    error_msg = f"创建表失败 {schema.table_name}: {str(e)}"
                    self.logger.error(error_msg, exc_info=True)
                    state['errors'].append(error_msg)
        
        state['created_tables'] = created_tables
        self.logger.info(f"表创建完成: 成功 {success_count} 个，失败 {fail_count} 个（共 {approved_count} 个待创建）")
        
        # 如果所有表创建失败，设置致命错误
        if len(created_tables) == 0 and approved_count > 0:
            error_msg = "所有表创建失败，无法继续插入数据"
            self.logger.error(error_msg)
            state['errors'].append(error_msg)
            state['fatal_error'] = True
        
        return state
    
    def _insert_data(self, state: AgentState) -> AgentState:
        """插入数据"""
        self.logger.info("开始插入数据")
        state['current_step'] = "insert_data"
        
        inserted_rows = {}
        
        # 确保 parse_results 和 table_schemas 数量一致
        if len(state['parse_results']) != len(state['table_schemas']):
            error_msg = f"解析结果数量 ({len(state['parse_results'])}) 与表结构数量 ({len(state['table_schemas'])}) 不匹配"
            self.logger.error(error_msg)
            state['errors'].append(error_msg)
            return state
        
        # 按索引匹配（因为生成 schema 时是按顺序处理的）
        for i, parse_result in enumerate(state['parse_results']):
            schema = state['table_schemas'][i]
            
            if schema.table_name in state['created_tables']:
                try:
                    row_count = self.db_handler.insert_data(
                        schema.table_name,
                        parse_result.data
                    )
                    inserted_rows[schema.table_name] = row_count
                    self.logger.info(f"数据插入成功: {schema.table_name}, {row_count} 行")
                except Exception as e:
                    error_msg = f"插入数据失败 {schema.table_name}: {str(e)}"
                    self.logger.error(error_msg, exc_info=True)
                    state['errors'].append(error_msg)
        
        state['inserted_rows'] = inserted_rows
        return state
    
    def run(self, input_directory: str) -> dict:
        """
        运行 Agent
        
        Args:
            input_directory: Excel 文件目录
            
        Returns:
            执行结果
        """
        initial_state: AgentState = {
            "input_directory": input_directory,
            "excel_files": [],
            "parse_results": [],
            "table_schemas": [],
            "review_status": {},
            "created_tables": [],
            "inserted_rows": {},
            "errors": [],
            "fatal_error": False,
            "current_step": "init"
        }
        
        try:
            final_state = self.app.invoke(initial_state)
            
            return {
                "success": len(final_state['errors']) == 0,
                "created_tables": final_state['created_tables'],
                "inserted_rows": final_state['inserted_rows'],
                "errors": final_state['errors'],
                "review_status": final_state['review_status']
            }
        except Exception as e:
            self.logger.error(f"Agent 执行失败: {str(e)}", exc_info=True)
            return {
                "success": False,
                "errors": [str(e)],
                "created_tables": [],
                "inserted_rows": {},
                "review_status": {}
            }
        finally:
            self.db_handler.close()
    
    def get_schema_preview(self, schema: TableSchema) -> str:
        """获取表结构预览（用于审核）"""
        preview = f"\n表名: {schema.table_name}\n"
        preview += "=" * 50 + "\n"
        preview += "列信息:\n"
        for col in schema.columns:
            preview += f"  - {col['name']}: {col['type']}\n"
        if schema.primary_key:
            preview += f"\n主键: {schema.primary_key}\n"
        preview += "\nSQL:\n"
        preview += schema.to_sql()
        return preview

