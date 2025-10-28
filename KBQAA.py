# 导入必须的包
# Import the required packages
from email.policy import default
from typing import Sequence, List

from humanfriendly.terminal import output
from langchain_community.chat_models import ChatZhipuAI
from langchain_community.document_loaders import UnstructuredExcelLoader, Docx2txtLoader, PyPDFLoader, TextLoader, \
    CSVLoader
from langchain_community.embeddings import ZhipuAIEmbeddings
# from langchain_community.vectorstores.pgvector import BaseModel
# 正确导入：用于数据模型定义（无数据库依赖）
from pydantic import BaseModel as PydanticBaseModel  # 起别名，避免与其他BaseModel混淆
from langchain_core.chat_history import BaseChatMessageHistory
from langchain_core.messages import BaseMessage, trim_messages
from langchain_core.messages.utils import count_tokens_approximately
from langchain_core.runnables import RunnableWithMessageHistory, RunnableConfig
from langchain_text_splitters import CharacterTextSplitter
from langchain_chroma import Chroma

# 导入聊天所需的模块
# Import the required packages for chat
# from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
import os

from pydantic import Field
from torch.backends.opt_einsum import strategy


# 定义chatdoc
# Define the ChatDoc class
class ChatDoc():
    def __init__(self):
        self.doc = None
        self.splitText = []  # 分割后的文本 split text
        self.template = [
            ("system",
             "你是一个处理文档的秘书,你会根据下面提供的上下文内容来继续回答问题.\n 上下文内容\n {context} \n"),
            # ("human", "你好！"),
            # ("ai", "您好，我是您的秘书"),
            ("human","北京有哪些建筑"),
            MessagesPlaceholder(variable_name="history"),  #插入记忆功能
            ("human", "{question}"),
        ]
        self.prompt = ChatPromptTemplate.from_messages(self.template)

    #获取文档
    def getFile(self):
        doc = self.doc
        loaders = {
            "docx": Docx2txtLoader,
            "pdf": PyPDFLoader,
            "xlsx": UnstructuredExcelLoader,
            "txt": TextLoader,
            "csv": CSVLoader
        }
        file_extension = doc.split(".")[-1]
        loader_class = loaders.get(file_extension)
        if loader_class:
            try:
                loader = loader_class(doc)
                text = loader.load()
                return text
            except Exception as e:
                print(f"Error loading {file_extension} files:{e}")
        else:
            print(f"Unsupported file extension: {file_extension}")
            return None

    # 处理文档的函数
    def splitSentences(self):
        full_text = self.getFile()  # 获取文档内容 get the content of the document
        if full_text != None:
            # 对文档进行分割
            # Split the document
            text_split = CharacterTextSplitter(
                chunk_size=300, # 从500改为300（更小的文本块）
                chunk_overlap=50,
                separator="\n\n",
                length_function=len,
                is_separator_regex=False
            )
            texts = text_split.split_documents(full_text)
            self.splitText = texts

    # 向量化与向量存储
    def embeddingAndVectorDB(self):
        # embeddings = OpenAIEmbeddings(
        # model="BAAI/bge-m3",
        # api_key=os.getenv("SILICON_API_KEY"),
        # base_url="https://api.siliconflow.cn/v1"
        # )
        embeddings = ZhipuAIEmbeddings(
            model="embedding-3",
            api_key=os.getenv("ZHIPU_API_KEY")
        )
        db = Chroma.from_documents(
            documents=self.splitText,
            embedding=embeddings,
            persist_directory="./chroma_vector_db"  #向量数据库持久化存储
        )
        return db

    # 提问并找到相关的文本块
    def askAndFindFiles(self, question):
        db = self.embeddingAndVectorDB()
        print(db._collection.count())
        # retriever = db.as_retriever(search_type="mmr")
        retriever = db.as_retriever()
        return retriever.invoke(input=question)

    # 用自然语言和文档聊天
    def chatWithDoc(self, question,history=[]):
        _content = ""
        context = self.askAndFindFiles(question)
        for i in context:
            _content += i.page_content
        print(f"{_content}", "_content")
        messages = self.prompt.format_messages(context=_content, question=question,history=history)
        print("message:", messages)
        return self.llm.invoke(messages)

    llm = ChatZhipuAI(
        model="glm-4.5",
        temperature=0.7,
        api_key=os.getenv("ZHIPU_API_KEY"),
        timeout=60,#延长至60秒
        max_retries=2 #可选：添加重试机制，避免偶发网络波动
        # base_url=os.getenv("OPENAI_BASE_URL")
    )

    #新增，清空向量库
    def clearVectorDB(self):
        if os.path.exists(self.chroma_persist_dir):
            import shutil
            shutil.rmtree(self.chroma_persist_dir)
            print("已清空旧向量库")



#实例化
chat_doc = ChatDoc()
chat_doc.doc = "D:/LangChain_Intelligent_Conversational_Assistant/test.docx"
chat_doc.splitSentences()

# #QT可视化界面
# from PyQt5.QtWidgets import QApplication, QInputDialog
# app = QApplication([])
#
# # 弹出输入框
# question, ok = QInputDialog.getText(None, "输入", "请输入内容：")
#
# if ok and question:
#     print(f"你输入的是：{question}")
#
# else:
#     print("你取消了输入")

#内存存储记忆
class InMemoryHistory(BaseChatMessageHistory,PydanticBaseModel):
    messages: List[BaseMessage] = Field(default_factory=list)

    def add_messages(self, messages: List[BaseMessage]) -> None:
        self.messages.extend(messages)

    def clear(self) -> None:
        self.messages = []


store = {}


def get_by_session_id(session_id: str) -> BaseChatMessageHistory:
    if session_id not in store:
        store[session_id] = InMemoryHistory()
    return store[session_id]


chain_with_history = RunnableWithMessageHistory(
    runnable=chat_doc.llm,
    get_session_history=get_by_session_id,
    input_messages_key="question",
    history_message_key="history"
)

config=RunnableConfig(configurable={"session_id":"foo"})



#先获取历史记录
history=get_by_session_id("foo").messages

#修剪消息，使其token总数不超过45
trimmed_history = trim_messages(
    messages=history,
    max_tokens=45,
    strategy="last",
    token_counter=count_tokens_approximately,
    include_system=True,
)

question='这些建筑有什么特点'
response = chat_doc.chatWithDoc(question,trimmed_history)
print(response.content)



