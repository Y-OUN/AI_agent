# 导入必须的包
# Import the required packages
from langchain_community.chat_models import ChatZhipuAI
from langchain_community.document_loaders import UnstructuredExcelLoader, Docx2txtLoader, PyPDFLoader, TextLoader, \
    CSVLoader
from langchain_community.embeddings import ZhipuAIEmbeddings
from langchain_text_splitters import CharacterTextSplitter
from langchain_chroma import Chroma

# 导入聊天所需的模块
# Import the required packages for chat
# from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
import os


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
            ("human", "{question}"),
        ]
        self.prompt = ChatPromptTemplate.from_messages(self.template)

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
                chunk_size=500,
                chunk_overlap=100,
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
            persist_directory="./chroma_vector_db"          #向量数据库持久化存储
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
    def chatWithDoc(self, question):
        _content = ""
        context = self.askAndFindFiles(question)
        for i in context:
            _content += i.page_content
        print(f"{_content}", "_content")
        messages = self.prompt.format_messages(context=_content, question=question)
        print("message:", messages)
        llm = ChatZhipuAI(
            model="glm-4.5",
            temperature=0.7,
            api_key=os.getenv("ZHIPU_API_KEY"),
            # base_url=os.getenv("OPENAI_BASE_URL")
        )
        return llm.invoke(messages)

    #新增，清空向量库
    def clearVectorDB(self):
        if os.path.exists(self.chroma_persist_dir):
            import shutil
            shutil.rmtree(self.chroma_persist_dir)
            print("已清空旧向量库")



chat_doc = ChatDoc()
chat_doc.doc = "D:/LangChain_Intelligent_Conversational_Assistant/test.docx"
chat_doc.splitSentences()

from PyQt5.QtWidgets import QApplication, QInputDialog
app = QApplication([])

# 弹出输入框
question, ok = QInputDialog.getText(None, "输入", "请输入内容：")

if ok and question:
    print(f"你输入的是：{question}")
    response = chat_doc.chatWithDoc(f"{question}")
    print(response.content)
else:
    print("你取消了输入")



