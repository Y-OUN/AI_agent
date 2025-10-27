LangChain 文档对话助手（ChatDoc）
项目简介
本项目是基于 LangChain 框架开发的智能文档对话工具，支持加载 DOCX、PDF、XLSX、TXT、CSV 多种格式的本地文档。通过智谱 AI（ZhipuAI）的嵌入模型将文档内容向量化后，存储到 Chroma 向量数据库中，最终实现「以自然语言提问，基于文档内容生成精准回答」的核心功能，适用于本地文档知识检索与交互场景。
核心功能
多格式文档兼容：无缝加载 DOCX、PDF、XLSX、TXT、CSV 格式文件，无需手动转换文档类型
自动化文档处理：自动将长文档分割为「500 字符 / 块、重叠 100 字符」的优化文本块，提升后续向量化与检索效率
向量存储与持久化：使用 Chroma 向量数据库存储文档向量，数据持久化到本地目录（./chroma_vector_db），下次运行可复用
智能检索与对话：基于用户问题检索向量库中最相关的文档片段，结合智谱 AI glm-4.5 模型生成贴合文档内容的回答
向量库清理：支持一键清空旧向量库，避免更换文档时历史数据干扰检索结果
轻量化交互界面：通过 PyQt5 提供图形化输入弹窗，无需在控制台手动输入问题
技术栈
类别	技术 / 工具	说明
大模型框架	LangChain	串联文档加载、分割、检索、对话全流程
文档加载器	langchain_community.document_loaders	提供 DOCX/PDF/XLSX 等格式的加载能力
文本分割	langchain_text_splitters	实现长文档的合理分割，优化向量生成
向量数据库	Chroma（langchain_chroma）	本地向量存储与相似性检索
嵌入模型	智谱 AI Embedding-3	将文本转换为机器可识别的向量表示
对话模型	智谱 AI glm-4.5	基于检索到的文档上下文生成自然语言回答
图形化交互	PyQt5	提供简单的用户输入弹窗
环境配置	系统环境变量	安全存储智谱 AI API 密钥
前置准备
1. 安装依赖
创建 requirements.txt 文件，复制以下内容后执行 pip install -r requirements.txt 安装所有依赖：
txt
langchain==0.2.0
langchain-community==0.2.0
langchain-core==0.2.0
langchain-text-splitters==0.2.0
langchain-chroma==0.1.2
chromadb==0.5.3
zhipuai==2.0.0
PyQt5==5.15.10
python-docx==1.1.2
pdfplumber==0.11.4
openpyxl==3.1.5
2. 获取智谱 AI API 密钥
访问 智谱 AI 开放平台 注册并登录账号
进入「控制台」→「API 密钥」页面，点击「创建 API 密钥」，复制生成的密钥
3. 配置环境变量（存储 API 密钥）
Windows 系统（打开命令提示符，执行以下命令）：
cmd
setx ZHIPU_API_KEY "你的智谱AI API密钥"

macOS/Linux 系统（打开终端，执行以下命令）：
bash
export ZHIPU_API_KEY="你的智谱AI API密钥"

配置完成后，重启终端 / IDE 使环境变量生效
快速开始
1. 准备文档
将需要进行对话的文档（如 DOCX、PDF 文件）保存到本地，记录文档的完整路径（示例：D:/LangChain_Intelligent_Conversational_Assistant/test.docx）
2. 运行代码
复制下方「完整代码」，保存为 chat_doc.py 文件
打开 chat_doc.py，找到 chat_doc.doc = "..." 这一行，替换为你的文档完整路径
在终端 / 命令提示符中执行以下命令运行程序：
bash
python chat_doc.py

交互流程：
程序运行后会弹出 PyQt5 输入弹窗，在输入框中填写你的问题（示例：“文档中提到的核心功能有哪些？”）
点击「确定」，程序会自动处理文档、检索相关片段并生成回答，最终在控制台输出结果
关键功能说明
方法名	作用
getFile()	根据文档后缀名选择对应加载器，读取文档内容并返回文档对象列表
splitSentences()	将加载的文档按配置分割为短文本块，存储到 self.splitText 中
embeddingAndVectorDB()	调用智谱 AI 嵌入模型生成向量，构建 Chroma 向量库并持久化到本地
retrieveRelevantDocs(question)	基于用户问题检索向量库中 Top3 最相关的文档片段
chatWithDoc(question)	拼接检索到的上下文，调用 glm-4.5 模型生成回答并返回
clearVectorDB()	删除本地向量库目录（./chroma_vector_db），用于更换文档时清理历史数据
常见问题解决
1. 文档加载失败
问题表现：控制台提示 “加载文档失败” 或 “不支持的文档格式”
解决方法：
检查文档路径是否正确（Windows 路径需用 / 或 \\，例：D:/test.docx）
确认文档格式是否在支持列表中（仅 DOCX/PDF/XLSX/TXT/CSV）
若 PDF 加载失败，执行 pip install pdfplumber 安装 PDF 解析依赖
2. API 密钥错误
问题表现：控制台提示 “Invalid API key” 或 “Authentication failed”
解决方法：
检查环境变量 ZHIPU_API_KEY 是否配置正确（重启终端 / IDE 生效）
临时测试：可直接在代码中替换 api_key 参数（不推荐生产环境）：
python
# 示例：直接指定API密钥（测试后删除）
embeddings = ZhipuAIEmbeddings(model="embedding-3", api_key="你的密钥")
llm = ChatZhipuAI(model="glm-4.5", api_key="你的密钥", temperature=0.7)

3. 向量库检索结果为空
问题表现：控制台提示 “未检索到与问题相关的文档内容”
解决方法：
检查文档分割是否成功：添加 print(len(chat_doc.splitText))，若输出为 0 则文档加载失败
检查向量库数量：在 embeddingAndVectorDB() 中添加 print(db._collection.count())，若为 0 则向量化失败
更换问题表述：确保问题与文档内容相关（例：文档是 “Python 教程”，问题别问 “Java 语法”）
4. PyQt5 弹窗不显示
问题表现：运行程序后无弹窗，仅在控制台输出
解决方法：
检查 PyQt5 是否安装：执行 pip install PyQt5
无图形化环境（如服务器）：改用控制台输入，替换弹窗代码：
python
# 替换原PyQt5弹窗代码
question = input("请输入你的问题：").strip()
if question:
    answer = chat_doc.chatWithDoc(question)
    print(f"AI 回答：\n{answer}")
else:
    print("问题为空")

扩展建议
支持更多文档格式：在 getFile() 的 loaders 字典中添加 UnstructuredPPTXLoader（支持 PPTX）、UnstructuredMarkdownLoader（支持 MD）
优化检索策略：将检索器改为 search_type="mmr"（最大边际相关性），平衡相关性与多样性：
python
retriever = db.as_retriever(search_type="mmr", search_kwargs={"k": 3})

构建 Web 界面：用 Streamlit 或 Gradio 替换 PyQt5，支持文件上传、历史对话记录、回答导出
多轮对话功能：在 ChatDoc 类中添加 chat_history 属性，存储历史对话，修改提示模板加入历史上下文：
python
self.template = [
    ("system", "基于上下文和历史对话回答问题：\n{context}\n"),
    ("human", "{chat_history}\n{question}"),
]

自定义向量库配置：增加向量库存储路径、文本块大小等参数的外部配置（如通过 config.json 读取）
