# -*- coding: utf-8 -*-
"""
文档问答助手 (Document QA Assistant)
功能：加载多种格式文档，基于文档内容进行带历史记忆的对话交互
"""

# ==============================================
# 1. 基础导入与配置
# ==============================================
from typing import List, Optional, Any
from pydantic import BaseModel as PydanticBaseModel, Field
import os
import shutil

# LangChain 核心组件
from langchain_core.chat_history import BaseChatMessageHistory
from langchain_core.messages import BaseMessage, trim_messages
from langchain_core.messages.utils import count_tokens_approximately
from langchain_core.runnables import RunnableWithMessageHistory, RunnableConfig
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_text_splitters import CharacterTextSplitter
from langchain_chroma import Chroma

# 第三方模型与工具
from langchain_community.chat_models import ChatZhipuAI
from langchain_community.embeddings import ZhipuAIEmbeddings
from langchain_community.document_loaders import (
    UnstructuredExcelLoader,
    Docx2txtLoader,
    PyPDFLoader,
    TextLoader,
    CSVLoader
)


# ==============================================
# 2. 配置常量定义（便于统一修改）
# ==============================================
class Config:
    """项目配置常量类"""
    # 文档处理配置
    CHUNK_SIZE = 300  # 文本分割块大小
    CHUNK_OVERLAP = 50  # 块重叠大小
    VECTOR_DB_DIR = "./chroma_vector_db"  # 向量数据库存储路径

    # 模型配置
    EMBEDDING_MODEL = "embedding-3"  # 嵌入模型
    LLM_MODEL = "glm-4.5"  # 大语言模型
    LLM_TEMPERATURE = 0.7  # 模型温度（0-1，越高越随机）
    LLM_TIMEOUT = 60  # 模型调用超时时间（秒）
    LLM_MAX_RETRIES = 2  # 模型调用重试次数

    # 对话历史配置
    MAX_HISTORY_TOKENS = 500  # 历史消息最大token数（防止过长）


# ==============================================
# 3. 记忆模块封装（独立管理对话历史）
# ==============================================
class InMemoryHistory(BaseChatMessageHistory, PydanticBaseModel):
    """内存中的单会话历史存储"""
    messages: List[BaseMessage] = Field(default_factory=list)  # 消息列表

    def add_messages(self, messages: List[BaseMessage]) -> None:
        """添加消息到历史记录"""
        self.messages.extend(messages)

    def clear(self) -> None:
        """清空历史记录"""
        self.messages = []


class ChatHistoryManager:
    """对话历史管理工具（支持多会话）"""
    def __init__(self):
        self.store = {}  # 存储结构: {session_id: InMemoryHistory实例}

    def get_session_history(self, session_id: str) -> InMemoryHistory:
        """获取指定会话的历史记录（不存在则创建）"""
        if session_id not in self.store:
            self.store[session_id] = InMemoryHistory()
        return self.store[session_id]

    def trim_history(self, session_id: str) -> List[BaseMessage]:
        """修剪会话历史（控制token长度）"""
        history = self.get_session_history(session_id).messages
        return trim_messages(
            messages=history,
            max_tokens=Config.MAX_HISTORY_TOKENS,
            strategy="last",  # 保留最新的消息
            token_counter=count_tokens_approximately,
            include_system=True
        )

    def clear_session(self, session_id: str) -> None:
        """清空指定会话的历史记录"""
        if session_id in self.store:
            self.store[session_id].clear()

    def clear_all(self) -> None:
        """清空所有会话的历史记录"""
        self.store = {}


# ==============================================
# 4. 文档处理工具类（封装文档加载、分割、向量化）
# ==============================================
class DocumentProcessor:
    """文档处理工具：加载、分割、向量化"""
    def __init__(self, doc_path: Optional[str] = None):
        self.doc_path = doc_path  # 文档路径
        self.split_texts = []  # 分割后的文本块
        self.embeddings = self._init_embeddings()  # 嵌入模型实例

    def _init_embeddings(self) -> ZhipuAIEmbeddings:
        """初始化嵌入模型"""
        return ZhipuAIEmbeddings(
            model=Config.EMBEDDING_MODEL,
            api_key=os.getenv("ZHIPU_API_KEY")
        )

    def set_doc_path(self, doc_path: str) -> None:
        """设置文档路径（支持动态更换文档）"""
        self.doc_path = doc_path
        self.split_texts = []  # 重置分割结果

    def load_document(self) -> Optional[List[Any]]:
        """加载文档（支持多种格式）"""
        if not self.doc_path or not os.path.exists(self.doc_path):
            print(f"文档路径不存在: {self.doc_path}")
            return None

        # 文档加载器映射（便于拓展新格式）
        loader_mapping = {
            "docx": Docx2txtLoader,
            "pdf": PyPDFLoader,
            "xlsx": UnstructuredExcelLoader,
            "txt": TextLoader,
            "csv": CSVLoader
        }

        # 获取文件后缀
        file_ext = self.doc_path.split(".")[-1].lower()
        loader_class = loader_mapping.get(file_ext)

        if not loader_class:
            print(f"不支持的文件格式: {file_ext}")
            return None

        # 加载文档
        try:
            loader = loader_class(self.doc_path)
            return loader.load()
        except Exception as e:
            print(f"加载文档失败: {str(e)}")
            return None

    def split_document(self) -> None:
        """分割文档为文本块"""
        full_doc = self.load_document()
        if not full_doc:
            self.split_texts = []
            return

        # 初始化文本分割器
        text_splitter = CharacterTextSplitter(
            chunk_size=Config.CHUNK_SIZE,
            chunk_overlap=Config.CHUNK_OVERLAP,
            separator="\n\n",
            length_function=len,
            is_separator_regex=False
        )

        self.split_texts = text_splitter.split_documents(full_doc)
        print(f"文档分割完成，得到 {len(self.split_texts)} 个文本块")

    def init_vector_db(self) -> Chroma:
        """初始化向量数据库（基于分割后的文本）"""
        if not self.split_texts:
            raise ValueError("请先分割文档（调用split_document方法）")

        return Chroma.from_documents(
            documents=self.split_texts,
            embedding=self.embeddings,
            persist_directory=Config.VECTOR_DB_DIR
        )

    def clear_vector_db(self) -> None:
        """清空向量数据库"""
        if os.path.exists(Config.VECTOR_DB_DIR):
            shutil.rmtree(Config.VECTOR_DB_DIR)
            print(f"已清空向量数据库: {Config.VECTOR_DB_DIR}")


# ==============================================
# 5. 主对话类（整合文档处理与记忆模块）
# ==============================================
class DocChatAssistant:
    """文档对话助手：整合文档处理、历史记忆、模型交互"""
    def __init__(self):
        # 初始化组件
        self.doc_processor = DocumentProcessor()  # 文档处理器
        self.history_manager = ChatHistoryManager()  # 历史管理器
        self.llm = self._init_llm()  # 大语言模型
        self.prompt = self._init_prompt()  # 提示词模板
        self.chain_with_history = self._init_chain()  # 带历史的对话链

    def _init_llm(self) -> ChatZhipuAI:
        """初始化大语言模型"""
        return ChatZhipuAI(
            model=Config.LLM_MODEL,
            temperature=Config.LLM_TEMPERATURE,
            api_key=os.getenv("ZHIPU_API_KEY"),
            timeout=Config.LLM_TIMEOUT,
            max_retries=Config.LLM_MAX_RETRIES
        )

    def _init_prompt(self) -> ChatPromptTemplate:
        """初始化提示词模板（包含历史占位符）"""
        template = [
            ("system", "你是一个文档助手，仅基于以下上下文回答问题：\n{context}\n"),
            MessagesPlaceholder(variable_name="history"),  # 历史消息占位符
            ("human", "{question}")  # 当前问题
        ]
        return ChatPromptTemplate.from_messages(template)

    def _init_chain(self) -> RunnableWithMessageHistory:
        """初始化带历史记忆的对话链"""
        return RunnableWithMessageHistory(
            runnable=self.prompt | self.llm,  # prompt -> llm 的流程链
            get_session_history=self.history_manager.get_session_history,  # 获取历史的方法
            input_messages_key="question",  # 输入问题的键名
            history_message_key="history"  # 历史消息的键名（对应prompt中的占位符）
        )

    def load_and_process_doc(self, doc_path: str) -> None:
        """加载并处理文档（设置路径->加载->分割->向量化）"""
        self.doc_processor.set_doc_path(doc_path)
        self.doc_processor.split_document()
        # 向量库会在首次查询时自动初始化，此处不提前创建（节省资源）

    def chat(self, question: str, session_id: str = "default") -> str:
        """与文档对话（带历史记忆）"""
        # 1. 检索相关文档片段
        vector_db = self.doc_processor.init_vector_db()
        retriever = vector_db.as_retriever()
        relevant_docs = retriever.invoke(question)
        context = "\n\n".join([doc.page_content for doc in relevant_docs])  # 拼接上下文

        # 2. 获取修剪后的历史记录
        trimmed_history = self.history_manager.trim_history(session_id)

        # 3. 调用对话链（带历史）
        response = self.chain_with_history.invoke(
            input={
                "question": question,
                "context": context,
                "history": trimmed_history  # 传入修剪后的历史
            },
            config=RunnableConfig(configurable={"session_id": session_id})
        )

        return response.content


# ==============================================
# 6. 示例运行
# ==============================================
if __name__ == "__main__":
    # 初始化助手
    assistant = DocChatAssistant()

    # 加载文档（替换为你的文档路径）
    doc_path = "D:/LangChain_Intelligent_Conversational_Assistant/test.docx"
    assistant.load_and_process_doc(doc_path)

    # 示例对话
    session_id = "user_001"  # 会话ID（可用于区分不同用户）

    # 第一次提问
    question1 = "北京有什么建筑？"
    response1 = assistant.chat(question1, session_id)
    print(f"第一次回答：{response1}\n")

    # 第二次提问（关联历史）
    question2 = "这些建筑有什么特点？"
    response2 = assistant.chat(question2, session_id)
    print(f"第二次回答：{response2}")